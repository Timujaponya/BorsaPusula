"""Analiz sözlüğünden A4 PDF üretir ve arşivler. Hiçbir veri kaynağına doğrudan bağlanmaz."""

import base64
import logging
import os
import re
import tempfile
import threading
from functools import lru_cache
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from .. import bicim as b
from ..ai import yorum
from ..analiz import backtest, risk
from ..analiz import indikatorler as ind
from ..analiz.hisse import hisse_analizi, rakip_tablosu
from ..ayarlar import YASAL_UYARI, ayarlar
from ..hatalar import PdfHatasi, PusulaHatasi
from ..semboller import coz, karsilastirma_endeksi
from ..veri.servis import servis
from ..vt import baglan
from . import grafik as g

log = logging.getLogger(__name__)
_KLASOR = Path(__file__).parent
_kilit = threading.Lock()
_ARALIK = {
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212",
    "latin-ext": "U+0100-0130,U+0132-0151,U+0154-02BA,U+20A0-20AB,U+20AD-20C4",
}


@lru_cache
def _yazi_css() -> str:
    """Yazı tipleri belgeye gömülür; rapor her bilgisayarda aynı görünür."""
    s = []
    for yol in sorted((_KLASOR / "yazitipleri").glob("*.woff2")):
        aile, alt, kalin = re.match(r"(inter|jetbrains-mono)-(latin(?:-ext)?)-(\d+)", yol.name).groups()
        veri = base64.b64encode(yol.read_bytes()).decode()
        s.append(f'@font-face{{font-family:"{ {"inter": "Inter"}.get(aile, "JetBrains Mono")}";font-weight:{kalin};'
                 f'src:url(data:font/woff2;base64,{veri}) format("woff2");unicode-range:{_ARALIK[alt]}}}')
    return "\n".join(s)


def _isi_renk(v):
    if v is None:
        return "#F8FAFC"
    a = min(0.55, 0.08 + abs(v) * 2.4)
    return f"rgba({'4,120,87' if v >= 0 else '185,28,28'},{a:.2f})"


def _one_cikan(haberler: list[dict], n: int = 9) -> list[dict]:
    """Otomatik borsa duyuruları ve her gün yinelenen başlıklar rapora alınmaz; en yeni haberler kalır."""
    tekil = {}
    for h in haberler:
        if not h.get("rutin"):
            tekil.setdefault(h["baslik"], h)
    return list(tekil.values())[:n]


@lru_cache
def _ortam() -> Environment:
    o = Environment(loader=FileSystemLoader(_KLASOR / "sablonlar"), autoescape=select_autoescape(["html"]), trim_blocks=True)
    o.filters.update(
        para=b.para, buyuk_para=b.buyuk_para, sayi=b.sayi, yuzde=b.yuzde, carpan=b.carpan, tarih=b.tarih, tarih_saat=b.tarih_saat,
        isi=lambda v: b.YOK if v is None else f"{'+' if v > 0 else ''}{b.sayi(v * 100, 1)}", isi_renk=_isi_renk,
        isaretli=lambda v: b.YOK if v is None else ("+" if v > 0 else "") + b.sayi(v, 0),
        isaretli_para=lambda v: b.YOK if v is None else ("+" if v > 0 else "") + b.para(v, "TRY", 0),
        one_cikan=_one_cikan, adet=lambda v: b.sayi(v, 0 if abs(v - round(v)) < 1e-9 else 4))
    return o


# --- HTML -> PDF ---

_TASMA = """() => [...document.querySelectorAll('.govde')].map((g, i) => {
  const alt = g.getBoundingClientRect().bottom;
  const son = Math.max(...[...g.children].map(c => c.getBoundingClientRect().bottom));
  const en = Math.max(...[...g.querySelectorAll('table,.kutu,.buyuk')].map(c => c.scrollWidth - c.clientWidth), 0);
  return {sayfa: i + 1, tasma: Math.round(son - alt), en};
}).filter(x => x.tasma > 1 || x.en > 2)"""


# Beklenenden uzun içerikte sayfa bölünmez; yalnız o sayfanın içeriği okunur sınırda küçültülür.
_SIGDIR = """() => document.querySelectorAll('.govde').forEach(g => {
  const tasar = () => Math.max(...[...g.children].map(c => c.getBoundingClientRect().bottom)) > g.getBoundingClientRect().bottom + 1;
  for (let z = 0.97; tasar() && z >= 0.76; z -= 0.03) for (const c of g.children) if (!c.classList.contains('kapak')) c.style.zoom = z;
})"""


def html_pdf(html: str) -> tuple[bytes, list[dict]]:
    """Chromium ile basar. İkinci değer, içeriği sayfaya sığmayan sayfaların listesidir (boş olmalı)."""
    try:
        from playwright.sync_api import sync_playwright
        with _kilit, tempfile.TemporaryDirectory() as d, sync_playwright() as p:
            yol = Path(d) / "rapor.html"
            # "-%12" ifadesi satır sonunda eksi işaretinden bölünmesin.
            yol.write_text(re.sub(r"([+-])%(?=\d)", "\\1\u2060%", html), encoding="utf-8")
            sec = {"executable_path": ayarlar().chromium_yolu} if ayarlar().chromium_yolu else {}
            t = p.chromium.launch(**sec)
            try:
                s = t.new_page(java_script_enabled=True)
                s.goto(yol.as_uri())
                s.evaluate("document.fonts.ready")
                s.emulate_media(media="print")
                s.evaluate(_SIGDIR)
                tasma = s.evaluate(_TASMA)
                return s.pdf(prefer_css_page_size=True, print_background=True, tagged=True), tasma
            finally:
                t.close()
    except Exception as e:
        log.exception("PDF üretilemedi")
        if "Executable doesn't exist" in str(e):
            raise PdfHatasi("PDF motoru kurulu değil. Terminalde `playwright install chromium` komutunu çalıştırın.") from e
        raise PdfHatasi("PDF oluşturulamadı. Lütfen tekrar deneyin.") from e


def _belge(sayfalar, *, rapor_adi, ust_sag, veri, baslik) -> str:
    return _ortam().get_template("temel.html").render(
        sayfalar=sayfalar, rapor_adi=rapor_adi, ust_sag=ust_sag, veri=veri, baslik=baslik, uretim=b.simdi().isoformat(),
        yasal=YASAL_UYARI, yazi_css=Markup(_yazi_css()))


def _arsivle(pdf: bytes, tasma: list, ad: str, tur: str, semboller: list[str], sayfa: int, demo: bool) -> dict:
    if tasma:
        log.warning("%s raporunda sayfaya sığmayan içerik: %s", ad, tasma)
    if demo:
        ad = "DEMO_" + ad
    yol = ayarlar().rapor_dizini / ad
    gecici = yol.with_suffix(".tmp")
    gecici.write_bytes(pdf)
    os.replace(gecici, yol)
    with baglan() as c:
        c.execute("DELETE FROM raporlar WHERE dosya=?", (ad,))
        no = c.execute("INSERT INTO raporlar(dosya,tur,semboller,sayfa,boyut,demo,olusturuldu) VALUES(?,?,?,?,?,?,?)",
                       (ad, tur, ",".join(semboller), sayfa, len(pdf), int(demo), b.simdi().isoformat())).lastrowid
    return {"id": no, "dosya": ad, "yol": yol, "sayfa": sayfa, "boyut": len(pdf), "tasma": tasma}


def _bugun() -> str:
    return b.simdi().date().isoformat()


# --- Tek hisse ---

def _supertrend_isaretleri(df: pd.DataFrame, n: int) -> list[tuple[str, str]]:
    y = ind.supertrend(df).yon
    d = y[(y != y.shift()) & y.shift().notna()].iloc[-40:]
    son = set(df.index[-n:])
    return [(t.date().isoformat(), "AL" if v == 1 else "SAT") for t, v in d.items() if t in son]


def _mum(a: dict, df: pd.DataFrame, mum: int, yuk: float, tam: bool) -> Markup:
    c = df.close
    bb = ind.bollinger(c)
    sv = [(x["fiyat"], "Destek", g.YESIL) for x in a["destek_direnc"]["destek"][:2]] \
        + [(x["fiyat"], "Direnç", g.KIRMIZI) for x in a["destek_direnc"]["direnc"][:2]] if tam else []
    haber = {b._dt(h["zaman"]).date().isoformat() for h in a["haber"]["haberler"] if not h.get("rutin")} if tam else set()
    return Markup(g.mum_grafigi(df, {g.EMA20: ind.ema(c, 20), g.EMA50: ind.ema(c, 50), g.EMA200: ind.ema(c, 200)},
                                (bb.ust, bb.alt) if tam else None, sv, _supertrend_isaretleri(df, mum) if tam else [],
                                a["para_birimi"], haber, mum, yuk=yuk))


def _yuz(c: pd.Series) -> pd.Series:
    return c / c.iloc[0] * 100


def hisse_html(kod: str, tur: str = "kapsamli", strateji: str = "ema") -> tuple[str, dict, int]:
    if tur not in ("ozet", "kapsamli"):
        raise PusulaHatasi("Rapor türü geçersiz.")
    if strateji not in backtest.STRATEJILER:
        raise PusulaHatasi("Bilinmeyen strateji.")
    a = hisse_analizi(kod)
    s, v = coz(kod), servis()
    y = yorum.yorumla(a)
    df = v.kapanmis_seri(s, "1D").df
    m = _ortam().get_template("hisse.html").module
    if tur == "ozet":
        sayfalar = [m.ozet_kart(a, y, {"kisa_mum": _mum(a, df, 120, 165, False)})]
        rapor_adi = "Tek Sayfa Özet Kart"
    else:
        cevir = yorum.basliklari_cevir([h["baslik"] for h in _one_cikan(a["haber"]["haberler"])]) if a["piyasa"] == "ABD" else {}
        a = {**a, "haber": {**a["haber"], "haberler": [{**h, "baslik_tr": cevir.get(h["baslik"])} for h in a["haber"]["haberler"]]}}
        bes = df.close[df.index >= df.index[-1] - pd.DateOffset(years=5)]
        try:
            e = v.kapanmis_seri(karsilastirma_endeksi(s), "1D").df.close
            e = e[e.index >= bes.index[0]]
        except Exception:
            e = pd.Series(dtype=float)
        bt = bt_svg = None
        if len(df) >= 260:
            r = backtest.hazir(df, strateji, backtest.Maliyet.midas(s.piyasa), backtest.varsayilan_sermaye(s.para_birimi),
                               backtest.varsayilan_baslangic(df))
            sirali = sorted(r.islemler, key=lambda x: -x["getiri"])
            st = backtest.STRATEJILER[strateji]
            bt = {"kod": strateji, "ad": st.ad, "aciklama": st.aciklama, "ozet": r.ozet, "acik": r.acik, "en_iyi": sirali[:3],
                  "en_kotu": sirali[::-1][:3]}
            bt_svg = Markup(g.cizgi_grafigi([("Al-Tut", r.al_tut_egri, g.ENDEKS, True), ("Strateji", r.egri, g.MARKA, False)],
                                            lambda x: b.buyuk_para(x, s.para_birimi), yuk=170))
        yil = a["temel"]["yillik"]
        fpb = a["temel"]["oranlar"]["finansal_pb"]
        ad = [x["donem"][:4] for x in yil]
        cizim = {
            "kisa_mum": _mum(a, df, 126, 150, False), "mum": _mum(a, df, 130, 330, True),
            "kiyas": Markup(g.cizgi_grafigi([(a["performans"]["endeks_ad"], _yuz(e) if len(e) else e, g.ENDEKS, True),
                                             (s.kisa, _yuz(bes), g.MARKA, False)], lambda x: b.sayi(x, 0), yuk=165)),
            "dusus": Markup(g.cizgi_grafigi([("Düşüş", risk.dusus_serisi(bes), g.KIRMIZI, False)], lambda x: b.yuzde(x, True, 0),
                                            yuk=105, taban=0, dolgu=True)),
            "bakiye": bt_svg,
            "ciro": Markup(g.sutun_grafigi(ad, [x["ciro"] for x in yil], fpb)),
            "kar": Markup(g.sutun_grafigi(ad, [x["net_kar"] for x in yil], fpb, "#0F766E")),
        }
        m = _ortam().get_template("hisse.html").make_module({"aylar": g.AYLAR})
        rakip = rakip_tablosu(kod) if s.tur == "hisse" else []
        sayfalar = [m.s1(a, y, cizim), m.s2(a, cizim), m.s3(a), m.s4(a, cizim), m.s5(a, bt, cizim), m.s6(a, rakip, cizim), m.s7(a)]
        rapor_adi = "Kapsamlı Araştırma Raporu"
    html = _belge(sayfalar, rapor_adi=rapor_adi, ust_sag=f"{a['kisa']} · {a['ad']}", veri=a["veri"], baslik=f"{a['kisa']} {rapor_adi}")
    return html, a, len(sayfalar)


def hisse_raporu(kod: str, tur: str = "kapsamli", strateji: str = "ema") -> dict:
    html, a, n = hisse_html(kod, tur, strateji)
    pdf, tasma = html_pdf(html)
    ad = f"{_dosya_kodu(a['kisa'])}_{'Kapsamli_Rapor' if tur == 'kapsamli' else 'Ozet_Kart'}_{_bugun()}.pdf"
    return _arsivle(pdf, tasma, ad, tur, [a["sembol"]], n, a["veri"]["demo"])


def _dosya_kodu(k: str) -> str:
    return re.sub(r"[^A-Z0-9]", "-", k)


# --- Karşılaştırma ---

_RENKLER = ["#1E3A8A", "#B45309", "#0F766E", "#7C3AED", "#BE185D"]


def _kiyas_ozeti(analizler: list[dict]) -> list[str]:
    s = []
    puanli = [a for a in analizler if a["karar"]["puan"] is not None]
    if puanli:
        iyi = max(puanli, key=lambda a: a["karar"]["puan"])
        s.append(f"En yüksek bileşik puan: {iyi['kisa']} ({iyi['karar']['puan']}/100, {iyi['karar']['karar']}).")
    g1 = [(a["kisa"], a["performans"]["getiriler"]["1Y"]) for a in analizler if a["performans"]["getiriler"]["1Y"] is not None]
    if g1 and len({a["para_birimi"] for a in analizler}) == 1:
        ad, v = max(g1, key=lambda x: x[1])
        s.append(f"Son 1 yılda en çok kazandıran: {ad} ({b.yuzde(v)}).")
    vol = [(a["kisa"], a["performans"]["metrikler"]["volatilite"]) for a in analizler if a["performans"]["metrikler"]["volatilite"] is not None]
    if vol:
        ad, v = min(vol, key=lambda x: x[1])
        s.append(f"Fiyatı en sakin olan: {ad} (yıllık dalgalanma {b.yuzde(v, False, 1)}).")
    kr = [(a["kisa"], a["temel"]["karne"]["puan"]) for a in analizler if a["temel"]["karne"]["puan"] is not None]
    if kr:
        ad, v = max(kr, key=lambda x: x[1])
        s.append(f"Finansal sağlığı en güçlü görünen: {ad} (karne {b.sayi(v, 0)}/100).")
    return s


def karsilastirma_raporu(kodlar: list[str]) -> dict:
    ss = list(dict.fromkeys(coz(k) for k in kodlar))
    if not 2 <= len(ss) <= 5:
        raise PusulaHatasi("Karşılaştırma için 2 ile 5 arasında farklı hisse seçin.")
    analizler, v = [hisse_analizi(s) for s in ss], servis()
    karisik = len({s.para_birimi for s in ss}) > 1
    seriler = []
    for s, renk in zip(ss, _RENKLER, strict=False):
        seri = v.kapanmis_seri(s, "1D")
        c = (v.cevrilmis(seri, "TRY") if karisik else seri).df.close
        seriler.append((s.kisa, _yuz(c[c.index >= c.index[-1] - pd.DateOffset(years=1)]), renk, False))
    cizim = {"kiyas": Markup(g.cizgi_grafigi(seriler, lambda x: b.sayi(x, 0), yuk=200)), "karisik": karisik,
             "birim": "TL" if karisik or ss[0].para_birimi == "TRY" else "dolar", "lejant": [(a, r, "solid") for a, _, r, _ in seriler]}
    tanim = next((a["temel"]["karne"]["kalemler"] for a in analizler if a["temel"]["karne"]["kalemler"]), [])
    m = _ortam().get_template("karsilastirma.html").make_module({"tanim": tanim})
    adlar = [s.kisa for s in ss]
    html = _belge([m.k1(analizler, cizim, _kiyas_ozeti(analizler)), m.k2(analizler)], rapor_adi="Karşılaştırmalı Rapor", ust_sag=" · ".join(adlar),
                  veri=analizler[0]["veri"], baslik="Karşılaştırmalı Rapor")
    pdf, tasma = html_pdf(html)
    return _arsivle(pdf, tasma, f"Karsilastirma_{'_'.join(map(_dosya_kodu, adlar))}_{_bugun()}.pdf", "karsilastirma", [s.kod for s in ss], 2,
                    analizler[0]["veri"]["demo"])


# --- Portföy ---

def portfoy_raporu() -> dict:
    from ..takip.portfoy import portfoy
    p = portfoy()
    if not p["satirlar"]:
        raise PusulaHatasi("Portföyde açık pozisyon yok. Önce işlem ekleyin veya Midas dosyanızı içe aktarın.")
    for s in p["satirlar"]:
        try:
            a = hisse_analizi(s["sembol"])
            s["karar"], s["puan"] = a["karar"]["karar"], a["karar"]["puan"]
        except Exception as e:
            log.warning("Portföy sinyali alınamadı (%s): %s", s["sembol"], e)

    def serit(ad, parcalar):
        if len(parcalar) > 8:
            parcalar = parcalar[:7] + [("Diğer", sum(o for _, o in parcalar[7:]))]
        return ad, Markup(g.dagilim_seridi(parcalar)), [(a, o, g.DAGILIM_RENK[i]) for i, (a, o) in enumerate(parcalar)]
    cizim = {"dagilimlar": [
        serit("Hisse dağılımı", [(s["kisa"], s["agirlik"]) for s in p["satirlar"] if s["agirlik"]]),
        serit("Sektör dağılımı", [(d["ad"], d["oran"]) for d in p["sektorler"]]),
        serit("Para birimi dağılımı", [({"TRY": "TL varlıklar", "USD": "Dolar varlıklar"}[d["ad"]], d["oran"]) for d in p["para_birimleri"]]),
    ] if p["toplam_try"] else []}
    m = _ortam().get_template("portfoy.html").module
    ilk, kalan = p["satirlar"][:14], p["satirlar"][14:]
    parcalar = [m.p1(p, cizim, ilk)] + [m.p2(kalan[i:i + 40]) for i in range(0, len(kalan), 40)]
    parcalar[-1] = parcalar[-1] + m.son()
    html = _belge(parcalar, rapor_adi="Midas Portföy Raporu", ust_sag="Portföy", veri=p["veri"], baslik="Midas Portföy Raporu")
    pdf, tasma = html_pdf(html)
    return _arsivle(pdf, tasma, f"Midas_Portfoy_Raporu_{_bugun()}.pdf", "portfoy", [s["sembol"] for s in p["satirlar"]], len(parcalar),
                    p["veri"]["demo"])


# --- Arşiv ---

def arsiv() -> list[dict]:
    with baglan() as c:
        r = [dict(x) for x in c.execute("SELECT * FROM raporlar ORDER BY olusturuldu DESC")]
    return [x | {"demo": bool(x["demo"])} for x in r if (ayarlar().rapor_dizini / x["dosya"]).exists()]


def dosya(no: int) -> Path:
    with baglan() as c:
        r = c.execute("SELECT dosya FROM raporlar WHERE id=?", (no,)).fetchone()
    yol = ayarlar().rapor_dizini / r["dosya"] if r else None
    if not yol or not yol.exists():
        raise PusulaHatasi("Rapor bulunamadı.")
    return yol


def sil(no: int) -> None:
    dosya(no).unlink()
    with baglan() as c:
        c.execute("DELETE FROM raporlar WHERE id=?", (no,))
