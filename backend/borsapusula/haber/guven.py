"""Beyaz liste, tekilleştirme, çapraz teyit ve haber puanı."""

import re
from datetime import datetime, timedelta

import pandas as pd

from .. import bicim as b
from ..semboller import Sembol, sade
from . import duygu
from .kaynaklar import DERIN, KATMAN_AD, RESMI, kaynak_bul, tiklama_tuzagi

_DUR = {
    "ve", "ile", "icin", "bir", "bu", "da", "de", "den", "dan", "the", "a", "an", "of", "to", "in", "on", "for", "and", "as", "at",
    "is", "by", "from", "its", "with", "after", "over", "says", "hisse", "hisseleri", "sirket", "shares", "stock",
}
AGIRLIK = {"RESMİ": 1.0, "ANA AKIM TEYİTLİ": 0.85, "DERİN ARAŞTIRMA": 0.55, "TEK KAYNAK": 0.3}


def _yayinci_adresi(h: dict, baslik: str) -> str:
    """Google Haberler bağlantısında asıl yayıncının, diğerlerinde haberin kendi adresi denetlenir."""
    url = h.get("url") or ""
    if not url.startswith("https://news.google.com/"):
        return url
    yayinci = (h.get("yayinci_url") or "").rstrip("/")
    # Google asıl sayfanın yolunu vermez; bilanço toplantısı dökümü olduğu başlıktan anlaşılır.
    return yayinci + "/earnings/" if "earnings call" in baslik.lower() else yayinci


def filtrele(ham: list[dict]) -> tuple[list[dict], int]:
    """Beyaz listede olmayanları, tıklama tuzaklarını ve bozuk kayıtları eler. (kalanlar, elenen sayısı)"""
    kalan, gorulen, elenen = [], set(), 0
    for h in ham:
        baslik = " ".join((h.get("baslik") or "").split())
        k = kaynak_bul(_yayinci_adresi(h, baslik))
        if not k or len(baslik) < 8 or tiklama_tuzagi(baslik) or not h.get("zaman") or not str(h.get("url", "")).startswith("https://"):
            elenen += 1
            continue
        anahtar = (k.alan, sade(baslik), h["zaman"][:10] if k.katman == RESMI else "")
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        kalan.append({**h, "baslik": baslik, "kaynak": k.ad, "alan": k.alan, "katman": k.katman, "grup": k.grup})
    return kalan, elenen


def ilgili(h: dict, s: Sembol) -> bool:
    if h.get("sembol"):
        return h["sembol"] == s.kod
    metin = h["baslik"] + " " + (h.get("ozet") or "")
    # Tek harfli/yaygın kodlar (F, V, GE) düz kelimeyle karışır; kod yalnız (F) veya NYSE:F biçiminde aranır.
    uzun_kod = len(s.kisa) >= 5 or s.kisa in ("AAPL", "MSFT", "NVDA", "TSLA")
    if uzun_kod and re.search(rf"\b{re.escape(s.kisa)}\b", metin):
        return True
    if re.search(rf"[(:$]{re.escape(s.kisa)}\b", metin):
        return True
    t = sade(metin)
    return any(re.search(rf"\b{re.escape(sade(ad))}\b", t) for ad in s.takma)


def _kelimeler(baslik: str) -> set[str]:
    return {k[:6] for k in re.findall(r"[a-z0-9]+", sade(baslik)) if len(k) > 2 and k not in _DUR}


def _benzer(a: set, c: set) -> bool:
    ortak = len(a & c)
    return ortak >= 3 and ortak / min(len(a), len(c)) >= 0.5


def teyit_et(haberler: list[dict]) -> list[dict]:
    """Aynı olayı anlatan haberleri eşler, bağımsız kaynak sayısına göre rozet verir."""
    kel = [_kelimeler(h["baslik"]) for h in haberler]
    zaman = [datetime.fromisoformat(h["zaman"]) for h in haberler]
    sonuc = []
    for n, h in enumerate(haberler):
        es = [m for m in range(len(haberler))
              if m == n or (abs(zaman[m] - zaman[n]) <= timedelta(days=3) and _benzer(kel[n], kel[m]))]
        gruplar = {haberler[m]["grup"] for m in es}
        resmi = any(haberler[m]["katman"] == RESMI for m in es)
        if h["katman"] == RESMI:
            rozet = "RESMİ"
        elif resmi or len(gruplar) >= 2:
            rozet = "ANA AKIM TEYİTLİ"
        else:
            rozet = "DERİN ARAŞTIRMA" if h["katman"] == DERIN else "TEK KAYNAK"
        p = h.get("duygu")
        if p is None:
            p = duygu.puanla(h["baslik"], h.get("ozet") or "")
        konu, ufuk = duygu.konu_ufuk(h["baslik"] + " " + (h.get("ozet") or ""))
        rutin = h["katman"] == RESMI and duygu.rutin(h["baslik"])
        if rutin:
            p, konu = 0, duygu.RUTIN_KONU
        yeni = {**h, "rutin": rutin, "rozet": rozet, "teyitli": rozet in ("RESMİ", "ANA AKIM TEYİTLİ"), "kaynak_sayisi": len(gruplar),
                "katman_ad": KATMAN_AD[h["katman"]], "duygu": p, "duygu_etiket": duygu.etiket(p), "konu": konu, "ufuk": ufuk,
                "agirlik": AGIRLIK[rozet]}
        yeni["ozet_tr"] = ozet_tr(yeni)
        sonuc.append(yeni)
    return sorted(sonuc, key=lambda x: x["zaman"], reverse=True)


def ozet_tr(h: dict) -> str:
    """Yapay zeka olmadan da çalışan, başlıktan fazlasını iddia etmeyen Türkçe özet."""
    ton = {"Pozitif": "olumlu", "Negatif": "olumsuz", "Nötr": "nötr"}[h["duygu_etiket"]]
    konu = "genel bir konuda" if h["konu"] == "Genel" else f"“{h['konu']}” konusunda"
    teyit = {"RESMİ": "Resmi kaynaktır.", "ANA AKIM TEYİTLİ": f"{h['kaynak_sayisi']} bağımsız kaynakta yer aldı.",
             "DERİN ARAŞTIRMA": "Araştırma kaynağıdır, yorum içerebilir.",
             "TEK KAYNAK": "Tek kaynaktan geldi; teyit edilene kadar temkinli olun."}[h["rozet"]]
    return f"{h['kaynak']}, {b.tarih(h['zaman'])} tarihinde {konu} {ton} tonlu bir gelişme aktardı. {teyit}"


def ozetle(haberler: list[dict], simdi: datetime) -> dict:
    """Güven ve tazelik ağırlıklı duygu ortalaması. Yarılanma süresi 10 gündür."""
    pay = payda = 0.0
    olumsuz_resmi = False
    tekil = {}  # her gün aynı başlıkla gelen bildirim (ör. günlük geri alım) bir kez, en yenisiyle sayılır
    for h in sorted(haberler, key=lambda x: x["zaman"]):
        tekil[(h.get("kaynak"), sade(h.get("baslik") or ""))] = h
    for h in tekil.values():
        yas = max(0.0, (simdi - datetime.fromisoformat(h["zaman"])).total_seconds() / 86400)
        if yas > 45 or h.get("rutin"):
            continue
        # Nötr resmi bildirimler (rutin formlar) ortalamayı ezmesin diye düşük ağırlıkla girer.
        a = h["agirlik"] * 0.5 ** (yas / 10) * (0.35 if abs(h["duygu"]) < 20 else 1)
        pay, payda = pay + a * h["duygu"], payda + a
        olumsuz_resmi |= h["rozet"] == "RESMİ" and h["duygu"] <= -60 and yas <= 7
    if payda < 0.1:
        return {"puan": None, "skor": None, "etiket": None, "olumsuz_resmi": False}
    # Az haber varsa puan nötre yaklaştırılır.
    skor = pay / payda * min(1.0, payda / 0.8)
    return {"puan": (skor + 100) / 2, "skor": skor, "etiket": duygu.etiket(skor), "olumsuz_resmi": olumsuz_resmi}


def habersiz_hareketler(df: pd.DataFrame, haberler: list[dict], kapsam_basi: str | None) -> list[dict]:
    """Haber taramasının kapsadığı dönemde, çevresinde haber olmayan olağandışı fiyat+hacim günleri."""
    if kapsam_basi is None or len(df) < 70:
        return []
    g = df.close.pct_change()
    # Eşik yalnız o günden önceki 60 günün oynaklığından gelir.
    sapma, hacim = g.shift().rolling(60).std(), df.volume.shift().rolling(20).mean()
    gunler = {datetime.fromisoformat(h["zaman"]).astimezone(b.TRT).date() for h in haberler if not h.get("rutin")}
    sonuc = []
    for t in df.index[df.index >= pd.Timestamp(kapsam_basi, tz="UTC")]:
        if not (abs(g[t]) > 2.5 * sapma[t] and hacim[t] > 0 and df.volume[t] > 1.8 * hacim[t]):
            continue
        d = t.date()
        if not any(abs((d - x).days) <= 1 for x in gunler):
            sonuc.append({"tarih": d.isoformat(), "getiri": float(g[t]), "rvol": float(df.volume[t] / hacim[t])})
    return sonuc
