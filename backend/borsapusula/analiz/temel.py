"""Temel oranlar ve 0-100 Finansal Sağlık Karnesi.

Oranlar bileşenlerinden yeniden hesaplanır. Şirket tabloları hisseden farklı para
birimindeyse (ör. dolar raporlayan BIST şirketi) önce güncel kurla çevrilir.
"""

import numpy as np

from .. import bicim as b


def _s(x):
    return float(x) if b.gecerli(x) else None


def _bol(a, c):
    return a / c if a is not None and c not in (None, 0) else None


def oranlar(ham: dict, fiyat: float | None, para_birimi: str, usdtry: float | None) -> dict:
    fpb = ham.get("finansal_pb") or para_birimi
    if fpb == para_birimi:
        k = 1.0
    elif {fpb, para_birimi} == {"USD", "TRY"} and usdtry:
        k = usdtry if fpb == "USD" else 1 / usdtry
    else:
        k = None  # çevrilemeyen para birimi: karışık oran üretmek yerine boş bırakılır

    def c(ad):
        v = _s(ham.get(ad))
        return v * k if v is not None and k is not None else None

    pd_, nk, favok, borc, nakit = _s(ham.get("piyasa_degeri")), c("net_kar"), c("favok"), c("toplam_borc"), c("nakit")
    dd = c("hisse_defter_degeri")
    net_borc = borc - nakit if borc is not None and nakit is not None else None
    ayni = fpb == para_birimi
    fk = _bol(pd_, nk) if nk is not None and nk > 0 else (_s(ham.get("fk_ham")) if nk is None and ayni else None)
    pddd = _bol(fiyat, dd) if dd is not None and dd > 0 else (_s(ham.get("pddd_ham")) if dd is None and ayni else None)
    fd = pd_ + net_borc if pd_ is not None and net_borc is not None else None
    fdf = _bol(fd, favok) if favok is not None and favok > 0 else (_s(ham.get("fd_favok_ham")) if favok is None and ayni else None)
    bo = _s(ham.get("borc_ozkaynak_yuzde"))
    son12 = _temettu_12ay(ham.get("temettuler") or [])
    # Yahoo, veri yokken marjları 0 döndürebilir; favök yoksa favök marjı da yoktur.
    favok_m = _s(ham.get("favok_marji")) if favok is not None else None
    brut = _s(ham.get("brut_marj")) or None
    return {
        "piyasa_degeri": pd_, "zarar_ediyor": nk is not None and nk <= 0,
        "fk": fk, "pddd": pddd, "fd_favok": fdf, "peg": _s(ham.get("peg")),
        "brut_marj": brut, "favok_marji": favok_m, "net_marj": _s(ham.get("net_marj")),
        "roe": _s(ham.get("roe")), "roa": _s(ham.get("roa")),
        "net_borc_favok": _bol(net_borc, favok) if favok is not None and favok > 0 else None,
        "cari_oran": _s(ham.get("cari_oran")), "borc_ozkaynak": bo / 100 if bo is not None else None,
        "ciro_buyume": _s(ham.get("ciro_buyume")), "kar_buyume": _s(ham.get("kar_buyume")),
        "temettu_verimi": _bol(son12, fiyat) if son12 is not None else None,
        "finansal_pb": fpb, "kur_cevrildi": not ayni and k is not None,
    }


def _temettu_12ay(liste: list[dict]) -> float | None:
    bir_yil = (b.simdi().date().replace(day=1)).isoformat()
    sinir = f"{int(bir_yil[:4]) - 1}{bir_yil[4:]}"
    return float(sum(t["tutar"] for t in liste if t["tarih"] >= sinir))


# (anahtar, ad, terim, grup, biçim, eşikler, puanlar)
_X = b.carpan
_Y = lambda v: b.yuzde(v, False)  # noqa: E731
_YI = b.yuzde


def _tanimlar(piyasa: str, tablo_pb: str = "TRY"):
    tr = piyasa == "BIST"
    fk = [5, 10, 18, 35] if tr else [10, 18, 30, 50]
    fdf = [4, 7, 12, 20] if tr else [8, 13, 20, 32]
    # TL tablolarda enflasyon payı aranır; dolar veya avro raporlayan BIST şirketinde aranmaz.
    buy = [0, 0.25, 0.45, 0.8] if tr and tablo_pb == "TRY" else [-0.05, 0.04, 0.12, 0.25]
    azalan, artan = [100, 75, 45, 10], [10, 45, 75, 100]
    return [
        ("fk", "F/K", "F/K", "Değerleme", _X, fk, azalan),
        ("pddd", "PD/DD", "PD/DD", "Değerleme", _X, [1, 2, 5, 12] if tr else [2, 5, 12, 30], azalan),
        ("fd_favok", "FD/FAVÖK", "FD/FAVÖK", "Değerleme", _X, fdf, azalan),
        ("peg", "PEG", "PEG", "Değerleme", lambda v: b.sayi(v), [0.7, 1.2, 2, 3.5], azalan),
        ("roe", "ROE", "ROE", "Kârlılık", _Y, [0.05, 0.15, 0.3, 0.45] if tr else [0.05, 0.12, 0.2, 0.35], artan),
        ("roa", "ROA", "ROA", "Kârlılık", _Y, [0.01, 0.04, 0.09, 0.16], artan),
        ("brut_marj", "Brüt Kâr Marjı", "Brüt Kâr Marjı", "Kârlılık", _Y, [0.1, 0.22, 0.38, 0.6], artan),
        ("favok_marji", "FAVÖK Marjı", "FAVÖK Marjı", "Kârlılık", _Y, [0.05, 0.12, 0.22, 0.35], artan),
        ("net_marj", "Net Kâr Marjı", "Net Kâr Marjı", "Kârlılık", _Y, [0, 0.06, 0.14, 0.25], artan),
        ("net_borc_favok", "Net Borç/FAVÖK", "Net Borç/FAVÖK", "Borçluluk", _X, [0, 1.5, 3, 5], azalan),
        ("cari_oran", "Cari Oran", "Cari Oran", "Borçluluk", lambda v: b.sayi(v), [0.6, 1, 1.5, 2], artan),
        ("borc_ozkaynak", "Borç/Özkaynak", "Borç/Özkaynak", "Borçluluk", lambda v: b.sayi(v), [0.2, 0.7, 1.5, 3], azalan),
        ("ciro_buyume", "Ciro Büyümesi", "Ciro Büyümesi", "Büyüme", _YI, buy, artan),
        ("kar_buyume", "Net Kâr Büyümesi", "Net Kâr Büyümesi", "Büyüme", _YI, buy, artan),
    ]


GRUP_AGIRLIK = {"Değerleme": 0.30, "Kârlılık": 0.30, "Borçluluk": 0.20, "Büyüme": 0.20}


def karne(o: dict, piyasa: str, finansal: bool) -> dict:
    """Her oran doğrusal ara değerlemeyle 0-100 puanlanır; eksik oran ortalamaya katılmaz."""
    kalemler = []
    for anahtar, ad, terim, grup, bicim, esik, puan in _tanimlar(piyasa, o.get("finansal_pb") or "TRY"):
        v = o.get(anahtar)
        p = float(np.interp(v, esik, puan)) if v is not None else None
        # Bankalarda FAVÖK, net borç ve cari oran anlamlı değildir.
        uygulanmaz = finansal and anahtar in ("fd_favok", "favok_marji", "brut_marj", "net_borc_favok", "cari_oran", "borc_ozkaynak")
        if uygulanmaz:
            v = p = None
        if anahtar == "fk" and o.get("zarar_ediyor"):
            p = 0.0
        metin = "Zarar" if anahtar == "fk" and o.get("zarar_ediyor") else bicim(v) if v is not None else b.YOK
        durum = None if p is None else "olumlu" if p >= 60 else "olumsuz" if p < 40 else "notr"
        kalemler.append({"anahtar": anahtar, "ad": ad, "terim": terim, "grup": grup, "deger": v, "metin": metin,
                         "puan": p, "durum": durum, "uygulanmaz": uygulanmaz})
    gruplar = {}
    for g in GRUP_AGIRLIK:
        ps = [k["puan"] for k in kalemler if k["grup"] == g and k["puan"] is not None]
        gruplar[g] = sum(ps) / len(ps) if ps else None
    dolu = [(GRUP_AGIRLIK[g], p) for g, p in gruplar.items() if p is not None]
    gecerli = [k for k in kalemler if not k["uygulanmaz"]]
    kapsam = sum(k["puan"] is not None for k in gecerli) / len(gecerli)
    # Çok az veriyle karne üretmek yanıltıcı olur.
    puan = sum(a * p for a, p in dolu) / sum(a for a, _ in dolu) if len(dolu) >= 2 and kapsam >= 0.35 else None
    return {"puan": puan, "gruplar": gruplar, "kalemler": kalemler, "kapsam": kapsam}
