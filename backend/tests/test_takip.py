import io
import json

import pandas as pd
import pytest

from borsapusula.ai import yorum
from borsapusula.analiz.hisse import hisse_analizi
from borsapusula.hatalar import PusulaHatasi
from borsapusula.takip import alarmlar, izleme, portfoy, tarayici, zamanlayici
from borsapusula.veri import onbellek

# --- Portföy ---

def test_ortalama_maliyet_ve_gerceklesen():
    islem = [dict(tarih=t, sembol="X.IS", yon=y, adet=a, fiyat=f, komisyon=k, kur=1.0) for t, y, a, f, k in
             (("2026-01-01", "AL", 10, 100, 0), ("2026-01-02", "AL", 10, 200, 20), ("2026-01-03", "SAT", 5, 300, 10))]
    p = portfoy._pozisyonla(islem, {})["X.IS"]
    assert p["adet"] == 15 and p["maliyet"] == pytest.approx(3020 * 0.75)
    assert p["gerceklesen"] == pytest.approx(5 * 300 - 10 - 3020 * 0.25)


def test_bolunme_adedi_duzeltir():
    islem = [dict(tarih="2026-01-01", sembol="X", yon="AL", adet=10, fiyat=100, komisyon=0, kur=1.0),
             dict(tarih="2026-03-01", sembol="X", yon="AL", adet=1, fiyat=50, komisyon=0, kur=1.0)]
    p = portfoy._pozisyonla(islem, {"X": [("2026-02-01", 2.0), ("2025-01-01", 5.0)]})["X"]
    assert p["adet"] == 21 and p["maliyet"] == 1050


def test_try_usd_kurla_toplanir_ve_kur_katkisi():
    portfoy.islem_ekle("2025-01-10", "AAPL", "AL", 2, 150)
    portfoy.islem_ekle("2025-01-10", "THYAO", "AL", 10, 200)
    p = portfoy.portfoy()
    s = {x["kisa"]: x for x in p["satirlar"]}
    assert p["toplam_try"] == pytest.approx(s["AAPL"]["deger"] * p["kur"] + s["THYAO"]["deger"])
    assert p["toplam_usd"] == pytest.approx(p["toplam_try"] / p["kur"])
    from borsapusula.veri.servis import servis
    k0 = servis().kur("2025-01-10")
    assert s["AAPL"]["kur_katkisi_try"] == pytest.approx(300 * (p["kur"] - k0))
    assert s["AAPL"]["kar_zarar_try"] == pytest.approx(s["AAPL"]["kar_zarar"] * p["kur"] + s["AAPL"]["kur_katkisi_try"])
    assert s["THYAO"]["kur_katkisi_try"] == 0
    assert any("yoğunlaşma" in u for u in p["uyarilar"])
    assert set(p["gerceklesen"]) == {"TRY", "USD"}


def test_gecersiz_islemler():
    for a in (("2099-01-01", "THYAO", "AL", 1, 1), ("2025-01-01", "THYAO", "AL", -1, 1), ("2025-01-01", "XU100", "AL", 1, 1),
              ("2025-01-01", "THYAO", "SAT", 5, 10), ("dün", "THYAO", "AL", 1, 1), ("2025-01-01", "THYAO", "AL", float("nan"), 1)):
        with pytest.raises(PusulaHatasi):
            portfoy.islem_ekle(*a)


@pytest.mark.parametrize("m,v", [("1.234,56", 1234.56), ("1,234.56", 1234.56), ("284,50", 284.5), ("2.5", 2.5), ("1.234.567", 1234567),
                                 ("₺ 12,5", 12.5), ("-3", -3)])
def test_sayi_coz(m, v):
    assert portfoy.sayi_coz(m) == v


CSV = """Müşteri;Örnek
Tarih;İşlem Durumu;Sembol;İşlem Türü;Para Birimi;Gerçekleşen Adet;Ortalama İşlem Fiyatı;İşlem Ücreti
15/01/2026 10:05;Gerçekleşti;THYAO;Alış;TRY;100;284,50;0
15/01/2026 10:05;Gerçekleşti;THYAO;Alış;TRY;100;284,50;0
16/01/2026 18:00;Gerçekleşti;AAPL;Alış;USD;1,5;189,45;1,50
17/01/2026 18:00;İptal Edildi;AAPL;Alış;USD;1;100;0
18/01/2026 18:00;Gerçekleşti;AAPL;Temettü;USD;1;0,25;0
19/01/2026 18:00;Gerçekleşti;AAPL;Satış;TRY;1;200;0
bozuk;Gerçekleşti;MSFT;Alış;USD;1;200;0
"""


def test_csv_aktarimi_yinelemez():
    for icerik in (CSV.encode("utf-8-sig"), CSV.encode("cp1254")):
        o = portfoy.ice_aktar(icerik, "midas.csv", kaydet=False)
        assert len(o["satirlar"]) == 3 and o["atlanan"] == 2 and len(o["hatalar"]) == 2
    assert portfoy.islemler() == []
    assert portfoy.ice_aktar(CSV.encode(), "midas.csv", True)["eklenen"] == 3  # aynı günkü iki eş işlem korunur
    t = portfoy.ice_aktar(CSV.encode(), "midas.csv", True)
    assert t["eklenen"] == 0 and t["yinelenen"] == 3
    assert len(portfoy.islemler()) == 3


def test_excel_ve_hatali_dosya():
    d = pd.DataFrame({"Date": [pd.Timestamp("2026-02-01")], "Symbol": ["MSFT"], "Side": ["Buy"], "Quantity": [3], "Price": [400.5]})
    b = io.BytesIO()
    d.to_excel(b, index=False)
    r = portfoy.ice_aktar(b.getvalue(), "x.xlsx", False)["satirlar"][0]
    assert r == {"tarih": "2026-02-01", "sembol": "MSFT", "yon": "AL", "adet": 3, "fiyat": 400.5, "para_birimi": "USD", "komisyon": 0}
    for ic, ad in ((b"a;b\n1;2", "x.csv"), (b"%PDF", "x.pdf"), (b"bozuk", "x.xlsx")):
        with pytest.raises(PusulaHatasi):
            portfoy.ice_aktar(ic, ad, False)
    assert len(portfoy.ice_aktar(portfoy.SABLON_CSV.encode(), "sablon.csv", False)["satirlar"]) == 2


# --- AI doğrulaması ---

def test_ai_uydurma_sayi_ve_emir_dili_reddedilir():
    k = json.dumps({"fiyat": "284,50 ₺", "rsi": 61.2, "getiri": "+%1.069,28"}, ensure_ascii=False)

    def y(ozet):
        return json.dumps({"ozet": ozet, "boga": ["a"], "ayi": ["b"]}, ensure_ascii=False)
    assert yorum.dogrula("```json\n" + y("Fiyat 284,50 ₺, getiri %1.069,28, RSI 61,2.") + "\n```", k)["boga"] == ["a"]
    for kotu in (y("Hedef 350 ₺"), y("Fiyat 284,5123"), y("Hemen al, fırsat"), "metin", '{"ozet": 5, "boga": [], "ayi": []}'):
        with pytest.raises(ValueError):
            yorum.dogrula(kotu, k)


def test_ai_anahtarsiz_ve_hatali_durumda_calisir(monkeypatch):
    a = hisse_analizi("THYAO")
    assert yorum.yorumla(a)["kaynak"] == "kural"
    monkeypatch.setattr(yorum, "etkin", lambda *_: True)
    monkeypatch.setattr(yorum, "_sor", lambda *_: '{"ozet":"Fiyat 987654 olacak","boga":[],"ayi":[]}')
    y = yorum.yorumla(a)
    assert y["kaynak"] == "kural" and y["uyari"]
    monkeypatch.setattr(yorum, "_sor", lambda *_: '{"ozet":"Görünüm dengeli.","boga":["x"],"ayi":["y"]}')
    assert yorum.yorumla(a)["kaynak"] == "ai"


# --- Önbellek ---

def test_onbellek_ttl_ve_bayat_donus():
    say = []

    def uret():
        say.append(1)
        if len(say) > 1:
            raise RuntimeError("kaynak kapalı")
        return {"x": 1}
    assert onbellek.getir("k", 60, uret)[0] == {"x": 1}
    assert onbellek.getir("k", 60, uret)[2] is False and len(say) == 1
    assert onbellek.getir("k", 0, uret)[::2] == ({"x": 1}, True)


def test_onbellek_df_gidis_donus(df):
    onbellek.getir("d", 60, lambda: df)
    pd.testing.assert_frame_equal(onbellek.getir("d", 60, lambda: None)[0], df, check_freq=False, check_index_type=False, check_dtype=False)


# --- Alarm, tarayıcı, zamanlama ---

def test_alarm_yalniz_geciste_calar():
    a = hisse_analizi("THYAO")
    al = {"tur": "fiyat_ust", "esik": a["fiyat"] - 1, "durum": None}
    al["durum"], ileti = alarmlar.degerlendir(al, a)
    assert "üstüne çıktı" in ileti
    al["durum"], ileti = alarmlar.degerlendir(al, a)
    assert ileti is None
    al["durum"], ileti = alarmlar.degerlendir(al, {**a, "fiyat": a["fiyat"] - 5})
    assert ileti is None
    assert alarmlar.degerlendir(al, a)[1]


def test_karar_ve_resmi_haber_alarmi():
    a = hisse_analizi("THYAO")
    al = {"tur": "karar_degisimi", "esik": None, "durum": None}
    al["durum"], ileti = alarmlar.degerlendir(al, a)
    assert ileti is None
    yeni = {**a, "karar": {**a["karar"], "sade_karar": "SAT" if a["karar"]["sade_karar"] != "SAT" else "AL"}}
    assert "iken" in alarmlar.degerlendir(al, yeni)[1]
    al = {"tur": "resmi_haber", "esik": None, "durum": json.dumps("2000-01-01")}
    assert "resmi bildirim" in alarmlar.degerlendir(al, a)[1]


def test_alarm_uctan_uca():
    alarmlar.ekle("THYAO", "fiyat_ust", 1)
    assert alarmlar.denetle() == 1 and alarmlar.denetle() == 0
    assert len(alarmlar.listele()["olaylar"]) == 1
    for a in (("THYAO", "yok", 1), ("THYAO", "fiyat_ust", None), ("THYAO", "rsi_ust", 150)):
        with pytest.raises(PusulaHatasi):
            alarmlar.ekle(*a)


def test_tarayici_detay_ekraniyla_ayni_karari_verir(monkeypatch):
    from borsapusula.semboller import EVREN
    monkeypatch.setattr(tarayici, "EVREN", {k: EVREN[k] for k in ("THYAO.IS", "GARAN.IS", "AAPL")})
    tarayici.baslat(bekle=True)
    r = tarayici.sonuclar()["satirlar"]
    assert len(r) == 3
    for s in r:
        a = hisse_analizi(s["sembol"])
        assert (s["karar"], s["puan"]) == (a["karar"]["karar"], a["karar"]["puan"])
    assert {s["sembol"] for s in tarayici.filtrele(r, [], "BIST")} == {"THYAO.IS", "GARAN.IS"}
    r[0]["fk"] = None
    assert r[0] not in tarayici.filtrele(r, [{"alan": "fk", "op": "<", "deger": 1e9}])
    with pytest.raises(PusulaHatasi):
        tarayici.filtrele(r, [{"alan": "x", "op": "<", "deger": 1}])


def test_zamanlama_ayari():
    assert zamanlayici.ayar()["acik"] is False
    assert zamanlayici.ayar_yaz({"gun": "fri", "saat": 19})["gun"] == "fri"
    with pytest.raises(PusulaHatasi):
        zamanlayici.ayar_yaz({"gun": "xyz"})


def test_izleme():
    izleme.ekle("thyao")
    izleme.ekle("THYAO")
    assert izleme.liste() == ["THYAO.IS"]
