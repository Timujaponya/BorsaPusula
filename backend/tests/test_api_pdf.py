import io
import json
import re

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from borsapusula.analiz.hisse import hisse_analizi
from borsapusula.api.ana import app
from borsapusula.ayarlar import YASAL_UYARI
from borsapusula.pdf import uretici
from borsapusula.takip import izleme, portfoy, zamanlayici


@pytest.fixture
def c():
    with TestClient(app, raise_server_exceptions=False) as x:
        yield x


@pytest.mark.parametrize("kod,pb", [("THYAO", "TRY"), ("AAPL", "USD"), ("GARAN", "TRY"), ("SPY", "USD")])
def test_hisse_ucu(c, kod, pb):
    y = c.get(f"/api/hisse/{kod}")
    assert y.status_code == 200
    a = y.json()
    assert a["para_birimi"] == pb and a["karar"]["durum"] in ("POZİTİF", "NÖTR", "NEGATİF") and len(a["karar"]["sutunlar"]) == 4
    assert a["yasal_uyari"] == YASAL_UYARI and a["veri"]["demo"] is True
    assert "NaN" not in y.text and "Infinity" not in y.text
    assert {m["sekme"] for m in a["artilar"] + a["eksiler"]} <= {"grafik", "sinyaller", "performans", "backtest", "temel", "haberler"}


@pytest.mark.parametrize("dilim", ["15m", "1h", "4h", "1D", "1W", "1M"])
def test_grafik_dilimleri(c, dilim):
    g = c.get(f"/api/hisse/AAPL/grafik?dilim={dilim}&para=TRY").json()
    assert g["para_birimi"] == "TRY" and len(g["zaman"]) == len(g["close"]) == len(g["cizgiler"]["ema20"])
    assert g["zaman"] == sorted(set(g["zaman"]))


def test_hatalar_turkce(c):
    for y, k in ((c.get("/api/hisse/YOKYOKX1"), 404), (c.get("/api/hisse/..%2f"), 404), (c.get("/api/hisse/THYAO/grafik?dilim=9z"), 400),
                 (c.post("/api/backtest", json={"sembol": "THYAO", "sermaye": -1}), 422), (c.post("/api/raporlar", json={"tur": "ozet"}), 400)):
        assert y.status_code == k
    assert "bulunamadı" in c.get("/api/hisse/ZZZZ").json()["hata"] or "yok" in c.get("/api/hisse/ZZZZ").json()["hata"]


def test_baska_siteden_yazma_engellenir(c):
    assert c.put("/api/izleme/THYAO", headers={"Origin": "https://kotu.example"}).status_code == 403
    assert c.put("/api/izleme/THYAO", headers={"Origin": "http://localhost:3000"}).status_code == 200


def test_backtest_ucu(c):
    y = c.post("/api/backtest", json={"sembol": "AAPL", "strateji": "supertrend"}).json()
    assert y["ozet"]["maliyet_modeli"]["sabit"] == 1.5 and len(y["egri"]) == len(y["al_tut"]) == len(y["tarihler"])
    o = c.post("/api/backtest", json={"sembol": "THYAO", "strateji": "ozel", "giris": [{"sol": "rsi", "op": "<", "sag": 45}],
                                      "cikis": [{"sol": "rsi", "op": ">", "sag": 60}]})
    assert o.status_code == 200 and o.json()["ozet"]["islem_sayisi"] > 0


def test_diger_uclar(c):
    assert c.get("/api/ara?q=türk hava").json()[0]["kisa"] == "THYAO"
    assert len(c.get("/api/piyasa").json()) == 5
    rozetler = {h["rozet"] for h in c.get("/api/haberler?sembol=THYAO").json()["haberler"]}
    assert rozetler == {"RESMİ", "ANA AKIM TEYİTLİ", "TEK KAYNAK", "DERİN ARAŞTIRMA"}
    assert c.get("/api/haberler?piyasa=ABD").status_code == 200
    assert c.get("/api/hisse/THYAO/rakipler").json()[0]["secili"]
    for u in ("durum", "terimler", "tarayici", "izleme", "portfoy", "raporlar", "alarmlar", "zamanlama", "backtest/secenekler"):
        assert c.get(f"/api/{u}").status_code == 200


def test_terimlerin_hepsinin_aciklamasi_var():
    from borsapusula.terimler import TERIMLER
    a = hisse_analizi("THYAO")
    kullanilan = {x["terim"] for m in a["sinyaller"]["matris"].values() for x in m["osilatorler"] + m["ortalamalar"]}
    kullanilan |= {k["terim"] for k in a["temel"]["karne"]["kalemler"]}
    assert kullanilan <= TERIMLER.keys()


# --- PDF ---

def _oku(yol):
    r = PdfReader(io.BytesIO(yol.read_bytes()))
    return r, [" ".join(p.extract_text().split()) for p in r.pages]


def _ortak_denetim(yol, sayfa, tasma):
    assert tasma == []  # hiçbir sayfada kesilen içerik yok
    r, metin = _oku(yol)
    assert len(r.pages) == sayfa
    for n, (p, m) in enumerate(zip(r.pages, metin, strict=True), 1):
        assert float(p.mediabox.width) == pytest.approx(595.3, abs=1) and float(p.mediabox.height) == pytest.approx(841.9, abs=1)
        assert f"Sayfa {n} / {sayfa}" in m and YASAL_UYARI in m and "DEMO" in m
        assert not re.search(r"\b(NaN|None|null|nan|undefined)\b", m)
    return metin


@pytest.mark.parametrize("kod", ["THYAO", "AAPL", "GARAN"])
def test_kapsamli_pdf(kod):
    r = uretici.hisse_raporu(kod)
    assert re.fullmatch(rf"DEMO_{kod}_Kapsamli_Rapor_\d{{4}}-\d\d-\d\d\.pdf", r["dosya"])
    m = _ortak_denetim(r["yol"], 7, r["tasma"])
    for n, parca in enumerate(["Birleşik Sonuç", "İşlem Planı", "Sinyal Matrisi", "ısı haritası", "Al-Tut", "Finansal Sağlık", "Yasal Uyarı"]):
        assert parca in m[n]


def test_ozet_karsilastirma_ve_portfoy_pdf():
    r = uretici.hisse_raporu("THYAO", "ozet")
    _ortak_denetim(r["yol"], 1, r["tasma"])
    r = uretici.karsilastirma_raporu(["THYAO", "PGSUS", "AAPL", "MSFT", "GARAN"])
    assert "Karsilastirma_THYAO_PGSUS_AAPL_MSFT_GARAN_" in r["dosya"]
    _ortak_denetim(r["yol"], 2, r["tasma"])
    from borsapusula.semboller import EVREN
    for s in [x for x in EVREN.values() if x.tur == "hisse"][:20]:
        portfoy.islem_ekle("2025-03-03", s.kod, "AL", 3, 50)
    r = uretici.portfoy_raporu()
    _ortak_denetim(r["yol"], 2, r["tasma"])
    assert len(uretici.arsiv()) == 3


def test_en_uzun_icerik_sayfaya_sigar(monkeypatch):
    """AI metni izin verilen üst sınırda, maddeler ve haberler en uzun hâldeyken de taşma olmaz."""
    from borsapusula.ai import yorum
    from borsapusula.analiz import hisse
    a = json.loads(json.dumps(hisse_analizi("THYAO")))
    uzun = "Son 3 ayda endeksin gerisinde kaldı ve bu görünüm değişmedi: -%18,48 (SPDR S&P 500 ETF: +%11,37)."
    a["artilar"] = a["eksiler"] = [{"metin": uzun, "sekme": "temel"}] * 5
    a["karar"]["notlar"] = ["Puan yüksek ancak fiyat düşüş trendinde olduğu için karar BEKLE'ye çekildi."] * 2
    a["haber"]["haberler"] = [{**a["haber"]["haberler"][0], "baslik": "Uzun başlık " * 20}] * 30
    a["haber"]["habersiz_hareketler"] = [{"tarih": "2026-12-01", "getiri": 0.1, "rvol": 3.0}] * 6
    monkeypatch.setattr(uretici, "hisse_analizi", lambda *_: a)
    monkeypatch.setattr(hisse, "hisse_analizi", lambda *_: a)
    monkeypatch.setattr(yorum, "yorumla", lambda _: {"kaynak": "ai", "model": "x", "ozet": ("uzun cümle " * 80)[:700],
                                                     "boga": ["olumlu etken " * 12] * 3, "ayi": ["olumsuz etken " * 11] * 3})
    for tur, n in (("kapsamli", 7), ("ozet", 1)):
        r = uretici.hisse_raporu("THYAO", tur)
        _ortak_denetim(r["yol"], n, r["tasma"])


def test_rapor_api_ve_haftalik(c):
    y = c.post("/api/raporlar", json={"tur": "ozet", "semboller": ["AAPL"]}).json()
    d = c.get(f"/api/raporlar/{y['id']}/dosya")
    assert d.content[:5] == b"%PDF-" and y["dosya"] in d.headers["content-disposition"]
    assert c.delete(f"/api/raporlar/{y['id']}").status_code == 200 and c.get("/api/raporlar").json() == []
    izleme.ekle("AAPL")
    assert len(zamanlayici.haftalik_uret()) == 1
    assert zamanlayici.durum()["son"]["uretilen"] == 1
