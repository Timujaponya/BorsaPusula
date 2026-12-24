"""Hisse tarayıcı: evreni arka planda tarar, sonuçlar üzerinde basit ve ileri filtre uygular."""

import json
import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from .. import bicim as b
from ..analiz.hisse import hisse_analizi
from ..hatalar import PusulaHatasi
from ..semboller import EVREN
from ..vt import baglan

log = logging.getLogger(__name__)
_durum = {"calisiyor": False, "biten": 0, "toplam": 0, "hatali": 0}
_kilit = threading.Lock()

ALANLAR = {
    "puan": "Bileşik Puan", "teknik": "Teknik puan", "temel": "Temel karne puanı", "risk": "Risk puanı", "haber": "Haber puanı",
    "rsi": "RSI (14)", "adx": "ADX (14)", "rvol": "Göreli hacim (RVOL)", "ema50_fark": "EMA 50'ye uzaklık (%)",
    "ema200_fark": "EMA 200'e uzaklık (%)", "getiri_1a": "1 aylık getiri (%)", "getiri_3a": "3 aylık getiri (%)",
    "getiri_1y": "1 yıllık getiri (%)", "volatilite": "Volatilite (%)", "fk": "F/K", "pddd": "PD/DD", "fd_favok": "FD/FAVÖK",
    "roe": "ROE (%)", "net_marj": "Net kâr marjı (%)", "net_borc_favok": "Net Borç/FAVÖK", "ciro_buyume": "Ciro büyümesi (%)",
    "kar_buyume": "Net kâr büyümesi (%)", "temettu_verimi": "Temettü verimi (%)",
}


def satir(a: dict) -> dict:
    from ..analiz import indikatorler as i
    from ..veri.servis import servis
    gun = a["sinyaller"]["matris"]["1D"]
    g = {x["ad"]: x["deger"] for x in [*gun["osilatorler"], *gun["ortalamalar"]]}
    df = servis().kapanmis_seri(a["sembol"], "1D").df
    kapanis, rv = float(df.close.iloc[-1]), i.rvol(df).iloc[-1]
    st = {s["anahtar"]: s["puan"] for s in a["karar"]["sutunlar"]}
    p, o = a["performans"], a["temel"]["oranlar"]

    def yuz(x):
        return x * 100 if x is not None else None

    def fark(ad):
        return 100 * (kapanis / g[ad] - 1) if g.get(ad) else None
    return b.temizle({
        "sembol": a["sembol"], "kisa": a["kisa"], "ad": a["ad"], "piyasa": a["piyasa"], "sektor": a["sektor"],
        "para_birimi": a["para_birimi"], "fiyat": a["fiyat"], "degisim": a["degisim"], "durum": a["karar"]["durum"],
        "karar": a["karar"]["karar"], "sade_karar": a["karar"]["sade_karar"], "puan": a["karar"]["puan"], **st,
        "rsi": g.get("RSI (14)"), "adx": g.get("ADX (14)"), "rvol": rv, "ema50_fark": fark("EMA 50"), "ema200_fark": fark("EMA 200"),
        "getiri_1a": yuz(p["getiriler"]["1A"]), "getiri_3a": yuz(p["getiriler"]["3A"]), "getiri_1y": yuz(p["getiriler"]["1Y"]),
        "volatilite": yuz(p["metrikler"]["volatilite"]), "fk": o["fk"], "pddd": o["pddd"], "fd_favok": o["fd_favok"], "roe": yuz(o["roe"]),
        "net_marj": yuz(o["net_marj"]), "net_borc_favok": o["net_borc_favok"], "ciro_buyume": yuz(o["ciro_buyume"]),
        "kar_buyume": yuz(o["kar_buyume"]), "temettu_verimi": yuz(o["temettu_verimi"])})


def _tara(kodlar: list[str]) -> None:
    def bir(kod):
        try:
            s = satir(hisse_analizi(kod))
            with baglan() as c:
                c.execute("INSERT OR REPLACE INTO tarama VALUES(?,?,?)", (kod, json.dumps(s, ensure_ascii=False), b.simdi().isoformat()))
        except Exception as e:
            log.warning("Tarama %s atlandı: %s", kod, e)
            with _kilit:
                _durum["hatali"] += 1
        with _kilit:
            _durum["biten"] += 1
    try:
        # Ücretsiz kaynağın hız sınırına takılmamak için az sayıda eşzamanlı istek.
        with ThreadPoolExecutor(3) as h:
            list(h.map(bir, kodlar))
    finally:
        _durum["calisiyor"] = False


def baslat(piyasa: str | None = None, bekle: bool = False) -> dict:
    if piyasa not in (None, "BIST", "ABD"):
        raise PusulaHatasi("Piyasa BIST veya ABD olmalıdır.")
    kodlar = [s.kod for s in EVREN.values() if s.tur == "hisse" and piyasa in (None, s.piyasa)]
    with _kilit:
        if _durum["calisiyor"]:
            return dict(_durum)
        _durum.update(calisiyor=True, biten=0, toplam=len(kodlar), hatali=0)
    if bekle:
        _tara(kodlar)
    else:
        threading.Thread(target=_tara, args=(kodlar,), daemon=True).start()
    return dict(_durum)


def sonuclar() -> dict:
    with baglan() as c:
        r = c.execute("SELECT satir, zaman FROM tarama").fetchall()
    satirlar = sorted((json.loads(x["satir"]) | {"tarandi": x["zaman"]} for x in r), key=lambda x: -(x["puan"] or 0))
    return {"satirlar": satirlar, "durum": dict(_durum), "alanlar": ALANLAR}


def filtrele(satirlar: list[dict], kurallar: list[dict], piyasa: str | None = None, karar: str | None = None) -> list[dict]:
    """Bütün kurallar VE ile bağlanır. Verisi eksik hisse o kuralı sağlamış sayılmaz."""
    sonuc = []
    for k in kurallar:
        if k["alan"] not in ALANLAR or k["op"] not in ("<", ">"):
            raise PusulaHatasi("Geçersiz tarama kuralı.")
    for s in satirlar:
        if piyasa and s["piyasa"] != piyasa or karar and s["sade_karar"] != karar:
            continue
        if all(s.get(k["alan"]) is not None and (s[k["alan"]] < k["deger"] if k["op"] == "<" else s[k["alan"]] > k["deger"])
               for k in kurallar):
            sonuc.append(s)
    return sonuc
