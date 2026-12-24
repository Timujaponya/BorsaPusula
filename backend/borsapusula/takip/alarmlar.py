"""Fiyat, gösterge, karar ve kritik resmi haber alarmları.

Alarm yalnızca koşul "sağlanmıyor"dan "sağlanıyor"a geçtiğinde çalar; aynı durum için tekrar etmez.
"""

import json
import logging

from .. import bicim as b
from ..analiz.hisse import hisse_analizi
from ..haber.duygu import RUTIN_KONU
from ..hatalar import PusulaHatasi
from ..semboller import coz
from ..vt import baglan
from .bildirim import gonder

log = logging.getLogger(__name__)

TURLER = {
    "fiyat_ust": ("Fiyat şu değerin üstüne çıkınca", True), "fiyat_alt": ("Fiyat şu değerin altına inince", True),
    "rsi_ust": ("RSI şu değerin üstüne çıkınca", True), "rsi_alt": ("RSI şu değerin altına inince", True),
    "karar_degisimi": ("AL/BEKLE/SAT kararı değişince", False), "resmi_haber": ("Yeni kritik resmi bildirim (KAP/SEC) gelince", False),
}


def ekle(sembol: str, tur: str, esik: float | None) -> int:
    s = coz(sembol)
    if tur not in TURLER:
        raise PusulaHatasi("Bilinmeyen alarm türü.")
    if TURLER[tur][1]:
        if not b.gecerli(esik) or esik <= 0:
            raise PusulaHatasi("Bu alarm için sıfırdan büyük bir eşik girin.")
        if tur.startswith("rsi") and esik >= 100:
            raise PusulaHatasi("RSI eşiği 0 ile 100 arasında olmalıdır.")
    else:
        esik = None
    with baglan() as c:
        return c.execute("INSERT INTO alarmlar(sembol,tur,esik,olusturuldu) VALUES(?,?,?,?)",
                         (s.kod, tur, esik, b.simdi().isoformat())).lastrowid


def listele() -> dict:
    with baglan() as c:
        al = [dict(r) for r in c.execute("SELECT id,sembol,tur,esik,aktif,olusturuldu FROM alarmlar ORDER BY id DESC")]
        ol = [dict(r) for r in c.execute("SELECT * FROM alarm_olaylari ORDER BY id DESC LIMIT 100")]
    for x in al:
        s = coz(x["sembol"])
        x |= {"kisa": s.kisa, "tur_ad": TURLER[x["tur"]][0], "para_birimi": s.para_birimi, "aktif": bool(x["aktif"])}
    return {"alarmlar": al, "olaylar": ol, "turler": [{"kod": k, "ad": a, "esikli": e} for k, (a, e) in TURLER.items()]}


def sil(no: int) -> None:
    with baglan() as c:
        c.execute("DELETE FROM alarmlar WHERE id=?", (no,))


def ac_kapat(no: int, aktif: bool) -> None:
    with baglan() as c:
        c.execute("UPDATE alarmlar SET aktif=?, durum=NULL WHERE id=?", (int(aktif), no))


def okundu() -> None:
    with baglan() as c:
        c.execute("UPDATE alarm_olaylari SET okundu=1")


def degerlendir(alarm: dict, a: dict) -> tuple[str | None, str | None]:
    """(yeni durum, ileti). İleti None ise alarm çalmaz. İlk ölçüm 'karar' ve 'haber' için yalnız başlangıç noktasıdır."""
    onceki = json.loads(alarm["durum"]) if alarm["durum"] else None
    kisa, pb, esik = a["kisa"], a["para_birimi"], alarm["esik"]
    if alarm["tur"] in ("fiyat_ust", "fiyat_alt", "rsi_ust", "rsi_alt"):
        if alarm["tur"].startswith("fiyat"):
            deger, ad, yaz = a["fiyat"], "fiyatı", lambda v: b.para(v, pb)
        else:
            deger = next((x["deger"] for x in a["sinyaller"]["matris"]["1D"]["osilatorler"] if x["ad"] == "RSI (14)"), None)
            ad, yaz = "RSI değeri", lambda v: b.sayi(v, 1)
        if deger is None:
            return alarm["durum"], None
        ust = alarm["tur"].endswith("ust")
        saglandi = deger >= esik if ust else deger <= esik
        ileti = f"{kisa} {ad} {yaz(deger)} oldu; {yaz(esik)} eşiğinin {'üstüne çıktı' if ust else 'altına indi'}." \
            if saglandi and onceki is not True else None
        return json.dumps(saglandi), ileti
    if alarm["tur"] == "karar_degisimi":
        yeni = a["karar"]["sade_karar"]
        ileti = f"{kisa} birleşik kararı {onceki} iken {yeni} oldu (puan {a['karar']['puan'] or b.YOK})." if onceki and onceki != yeni else None
        return json.dumps(yeni), ileti
    # Resmi haber: rutin (nötr ve genel) bildirimler alarm üretmez.
    onemsiz = ("Genel", "Makro", "Borçlanma", RUTIN_KONU)
    kritik = [h for h in a["haber"]["haberler"] if h["rozet"] == "RESMİ" and (abs(h["duygu"]) >= 20 or h["konu"] not in onemsiz)]
    son = max((h["zaman"] for h in kritik), default="")
    if onceki is None:
        return json.dumps(son), None
    yeniler = [h for h in kritik if h["zaman"] > onceki]
    ileti = f"{kisa} için yeni resmi bildirim: {yeniler[0]['baslik']}" + (f" (+{len(yeniler) - 1} bildirim)" if len(yeniler) > 1 else "") \
        if yeniler else None
    return json.dumps(max(son, onceki)), ileti


def denetle() -> int:
    """Etkin alarmları denetler, çalan alarm sayısını döndürür."""
    with baglan() as c:
        aktif = [dict(r) for r in c.execute("SELECT * FROM alarmlar WHERE aktif=1")]
    calan = 0
    for al in aktif:
        try:
            durum, ileti = degerlendir(al, hisse_analizi(al["sembol"]))
        except Exception as e:
            log.warning("Alarm %s denetlenemedi: %s", al["id"], e)
            continue
        with baglan() as c:
            c.execute("UPDATE alarmlar SET durum=? WHERE id=?", (durum, al["id"]))
            if ileti:
                c.execute("INSERT INTO alarm_olaylari(alarm_id,sembol,ileti,zaman) VALUES(?,?,?,?)",
                          (al["id"], al["sembol"], ileti, b.simdi().isoformat()))
        if ileti:
            calan += 1
            gonder("Alarm", ileti)
    return calan
