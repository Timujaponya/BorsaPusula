"""Midas portföyü: işlemler, CSV/Excel aktarımı, TL ve USD değerleme.

TRY ve USD tutarlar yalnızca kurla çevrildikten sonra toplanır.
"""

import csv
import hashlib
import io
import logging
import math
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import pandas as pd

from .. import bicim as b
from ..analiz import risk
from ..hatalar import PusulaHatasi
from ..semboller import EVREN, coz, sade
from ..veri.servis import servis
from ..vt import baglan

log = logging.getLogger(__name__)
ESIK_KONSANTRASYON = 0.25
EPS = 1e-9


# --- Kayıt ---

def islem_ekle(tarih: str, sembol: str, yon: str, adet: float, fiyat: float, para_birimi: str | None = None, komisyon: float = 0,
               kaynak: str = "manuel", parmak: str | None = None, baglanti=None) -> bool:
    s = coz(sembol)
    if s.tur in ("kur", "endeks"):
        raise PusulaHatasi("Endeks veya kur için işlem girilemez.")
    try:
        gun = date.fromisoformat(tarih)
    except ValueError as e:
        raise PusulaHatasi("Tarih geçersiz.") from e
    if gun > b.simdi().date():
        raise PusulaHatasi("İşlem tarihi gelecekte olamaz.")
    pb = para_birimi or s.para_birimi
    if pb != s.para_birimi:
        raise PusulaHatasi(f"{s.kisa} işlemi {s.para_birimi} cinsinden girilmelidir.")
    if yon not in ("AL", "SAT") or not (math.isfinite(adet) and adet > 0) or not (math.isfinite(fiyat) and fiyat > 0) \
            or not (math.isfinite(komisyon) and komisyon >= 0):
        raise PusulaHatasi("Adet ve fiyat sıfırdan büyük, komisyon sıfır veya üzeri olmalıdır.")

    def yaz(c):
        return c.execute("INSERT OR IGNORE INTO islemler(tarih,sembol,yon,adet,fiyat,para_birimi,komisyon,kaynak,parmak_izi)"
                         " VALUES(?,?,?,?,?,?,?,?,?)", (tarih, s.kod, yon, adet, fiyat, pb, komisyon, kaynak, parmak)).rowcount > 0
    if baglanti is not None:
        return yaz(baglanti)
    if yon == "SAT":
        _satis_denetle(s.kod, tarih, adet)
    with baglan() as c:
        return yaz(c)


def _satis_denetle(kod: str, tarih: str, adet: float) -> None:
    elde = _pozisyonla([i for i in islemler() if i["sembol"] == kod and i["tarih"] <= tarih], _bolunmeler([kod]), tarih)
    var = elde.get(kod, {}).get("adet", 0)
    if adet > var + 1e-6:
        raise PusulaHatasi(f"Bu tarihte elinizde {b.sayi(var, 4)} adet {coz(kod).kisa} görünüyor; daha fazlası satılamaz.")


def islemler() -> list[dict]:
    with baglan() as c:
        return [dict(r) for r in c.execute("SELECT id,tarih,sembol,yon,adet,fiyat,para_birimi,komisyon,kaynak FROM islemler"
                                           " ORDER BY tarih, CASE yon WHEN 'AL' THEN 0 ELSE 1 END, id")]


def islem_sil(no: int) -> None:
    with baglan() as c:
        if not c.execute("DELETE FROM islemler WHERE id=?", (no,)).rowcount:
            raise PusulaHatasi("İşlem bulunamadı.")


# --- CSV / Excel aktarımı ---

_SUTUN = {
    "tarih": ("islem tarihi", "gerceklesme tarihi", "emir tarihi", "tarih", "date", "trade date"),
    "sembol": ("sembol", "hisse kodu", "hisse", "varlik", "menkul kiymet", "symbol", "ticker", "kod"),
    "yon": ("islem yonu", "islem turu", "islem tipi", "alis/satis", "yon", "tur", "side", "type", "islem"),
    "adet": ("gerceklesen adet", "adet", "miktar", "lot", "quantity", "shares", "pay adedi"),
    "fiyat": ("gerceklesen fiyat", "ortalama islem fiyati", "ortalama fiyat", "islem fiyati", "birim fiyat", "fiyat", "price"),
    "para_birimi": ("para birimi", "doviz", "currency"),
    "komisyon": ("komisyon", "islem ucreti", "ucret", "commission", "fee"),
    "durum": ("islem durumu", "emir durumu", "durum", "status"),
}
_AL, _SAT = ("al", "alis", "alim", "buy", "a", "b"), ("sat", "satis", "satim", "sell", "s")


def sayi_coz(x) -> float:
    """Türkçe (1.234,56) ve İngilizce (1,234.56) yazımı ayırt eder. Belirsiz '1.234' Türkçe binlik kabul edilmez."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    t = re.sub(r"[^\d,.\-]", "", str(x))
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", "") if t.count(",") > 1 else t.replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    return float(t)


def _tarih_coz(x) -> str:
    if isinstance(x, (datetime, pd.Timestamp)):
        return x.date().isoformat()
    t = str(x).strip()
    for boy, bicim in ((10, "%Y-%m-%d"), (10, "%d.%m.%Y"), (10, "%d/%m/%Y"), (10, "%d-%m-%Y"), (8, "%d.%m.%y"), (8, "%d/%m/%y")):
        try:
            return datetime.strptime(t[:boy], bicim).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"tarih okunamadı: {t}")


def _satirlar(icerik: bytes, ad: str) -> list[list]:
    if ad.lower().endswith((".xlsx", ".xlsm")):
        try:
            return pd.read_excel(io.BytesIO(icerik), header=None, engine="openpyxl").astype(object).values.tolist()
        except Exception as e:
            raise PusulaHatasi("Excel dosyası okunamadı. Dosya bozuk veya parola korumalı olabilir.") from e
    if not ad.lower().endswith((".csv", ".txt")):
        raise PusulaHatasi("Yalnız CSV veya XLSX dosyası yükleyebilirsiniz.")
    for kod in ("utf-8-sig", "cp1254"):
        try:
            metin = icerik.decode(kod)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise PusulaHatasi("Dosyanın karakter kodlaması okunamadı.")
    bas = "\n".join(metin.splitlines()[:15])
    ayrac = max(";\t,", key=bas.count)
    return list(csv.reader(io.StringIO(metin), delimiter=ayrac))


def _basliklar(satirlar: list[list]) -> tuple[int, dict[str, int]]:
    """Başlık satırını (üstte müşteri bilgisi olsa bile) ve sütun eşlemesini bulur."""
    for n, satir in enumerate(satirlar[:30]):
        ad = [re.sub(r"\s*\(.*?\)", "", " ".join(sade(str(h)).split())) for h in satir]
        esleme = {}
        for alan, adaylar in _SUTUN.items():
            for a in adaylar:
                if a in ad and ad.index(a) not in esleme.values():
                    esleme[alan] = ad.index(a)
                    break
        if {"tarih", "sembol", "yon", "adet", "fiyat"} <= esleme.keys():
            return n, esleme
    raise PusulaHatasi("Dosyada Tarih, Sembol, İşlem (Al/Sat), Adet ve Fiyat sütunları bulunamadı. "
                       "Örnek şablonu indirip sütun başlıklarını karşılaştırabilirsiniz.")


def ice_aktar(icerik: bytes, ad: str, kaydet: bool) -> dict:
    """`kaydet=False` ön izleme yapar. Aynı dosya ikinci kez yüklenirse satırlar yinelenmez."""
    satirlar = _satirlar(icerik, ad)
    bas, sut = _basliklar(satirlar)
    gecerli, hatalar, atlanan = [], [], 0
    tekrar: dict[tuple, int] = defaultdict(int)
    for no, satir in enumerate(satirlar[bas + 1:], bas + 2):
        def al(alan, satir=satir):
            i = sut.get(alan)
            v = satir[i] if i is not None and i < len(satir) else None
            return None if v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() in ("", "-") else v
        if all(al(a) is None for a in ("sembol", "adet", "fiyat")):
            continue
        if al("durum") and re.search(r"iptal|red|bekle|cancel|reject|pending", sade(str(al("durum")))):
            atlanan += 1
            continue
        try:
            if any(al(a) is None for a in ("tarih", "sembol", "yon", "adet", "fiyat")):
                raise ValueError("eksik alan")
            y = sade(str(al("yon"))).split()[0]
            yon = "AL" if y in _AL else "SAT" if y in _SAT else None
            if not yon:
                atlanan += 1  # temettü, para yatırma gibi işlem dışı satırlar
                continue
            s = coz(str(al("sembol")).split()[0].removesuffix(".E"))
            pb = {"TL": "TRY", "TRY": "TRY", "₺": "TRY", "USD": "USD", "$": "USD"}.get(str(al("para_birimi") or s.para_birimi).strip().upper())
            # Para birimi sembol tahmininden güvenilirdir (ör. beş harfli ABD kodları).
            if pb == "USD" and s.piyasa == "BIST" and s.kod not in EVREN:
                raise ValueError(f"{s.kisa} için piyasa belirlenemedi")
            if pb != s.para_birimi:
                raise ValueError(f"{s.kisa} için para birimi uyuşmuyor")
            kayit = {"tarih": _tarih_coz(al("tarih")), "sembol": s.kod, "yon": yon, "adet": abs(sayi_coz(al("adet"))),
                     "fiyat": sayi_coz(al("fiyat")), "para_birimi": pb, "komisyon": abs(sayi_coz(al("komisyon") or 0))}
            if kayit["adet"] <= 0 or kayit["fiyat"] <= 0 or kayit["tarih"] > b.simdi().date().isoformat():
                raise ValueError("adet, fiyat veya tarih geçersiz")
        except (ValueError, PusulaHatasi) as e:
            hatalar.append({"satir": no, "neden": str(e)})
            continue
        # Aynı gün aynı fiyattan iki gerçek işlem olabilir; dosya içindeki sırası da izin parçasıdır.
        anahtar = tuple(kayit.values())
        tekrar[anahtar] += 1
        kayit["parmak"] = hashlib.sha256(repr((anahtar, tekrar[anahtar])).encode()).hexdigest()
        gecerli.append(kayit)
    eklenen = 0
    if kaydet:
        with baglan() as c:
            for k in gecerli:
                eklenen += islem_ekle(**k, kaynak="dosya", baglanti=c)
    return {"satirlar": [{k: v for k, v in g.items() if k != "parmak"} for g in gecerli], "hatalar": hatalar, "atlanan": atlanan,
            "eklenen": eklenen, "yinelenen": len(gecerli) - eklenen if kaydet else 0}


# --- Değerleme ---

def _bolunmeler(kodlar) -> dict[str, list[tuple[str, float]]]:
    sonuc = {}
    for k in kodlar:
        try:
            s = servis().seri(k, "1D").df["bolunme"]
            sonuc[k] = [(t.date().isoformat(), float(v)) for t, v in s[s > 0].items()]
        except Exception:
            sonuc[k] = []
    return sonuc


def _pozisyonla(liste: list[dict], bolunme: dict, bugun: str | None = None) -> dict[str, dict]:
    """Ortalama maliyet yöntemi. Bölünme/bedelsiz, işlem tarihinden sonraki adede uygulanır."""
    poz: dict[str, dict] = {}
    for kod in {i["sembol"] for i in liste}:
        olay = [(i["tarih"], 1, i) for i in liste if i["sembol"] == kod]
        olay += [(t, 0, o) for t, o in bolunme.get(kod, []) if bugun is None or t <= bugun]
        p = {"adet": 0.0, "maliyet": 0.0, "maliyet_try": 0.0, "gerceklesen": 0.0, "eksik": False, "kur_eksik": False}
        for _, tur, x in sorted(olay, key=lambda o: (o[0], o[1])):
            if tur == 0:
                p["adet"] *= x
                continue
            if x["yon"] == "AL":
                tutar = x["adet"] * x["fiyat"] + x["komisyon"]
                p["adet"] += x["adet"]
                p["maliyet"] += tutar
                kur = x.get("kur")
                if kur:
                    p["maliyet_try"] += tutar * kur
                else:
                    p["kur_eksik"] = True
            else:
                adet = min(x["adet"], p["adet"])
                if x["adet"] > p["adet"] + 1e-6:
                    p["eksik"] = True  # alışı olmayan satış: dosyada geçmiş işlemler eksik
                if adet > EPS:
                    oran = adet / p["adet"]
                    p["gerceklesen"] += adet * x["fiyat"] - x["komisyon"] - p["maliyet"] * oran
                    p["maliyet"] *= 1 - oran
                    p["maliyet_try"] *= 1 - oran
                    p["adet"] -= adet
                if p["adet"] < 1e-6:
                    p.update(adet=0.0, maliyet=0.0, maliyet_try=0.0, kur_eksik=False)
        poz[kod] = p
    return poz


def portfoy() -> dict:
    liste = islemler()
    v = servis()
    try:
        kur = v.kur()
    except Exception:
        kur = None
    for i in liste:
        i["kur"] = 1.0 if i["para_birimi"] == "TRY" else (v.kur(i["tarih"]) if kur else None)
    kodlar = sorted({i["sembol"] for i in liste})
    poz = _pozisyonla(liste, _bolunmeler(kodlar))
    acik = [k for k in kodlar if poz[k]["adet"] > 0]

    def fiyat_al(k):
        try:
            c = v.seri(k, "1D").df.close
            return float(c.iloc[-1]), float(c.iloc[-1] / c.iloc[-2] - 1)
        except Exception:
            return None, None
    with ThreadPoolExecutor(4) as h:
        fiyatlar = dict(zip(acik, h.map(fiyat_al, acik), strict=True))

    satirlar, uyarilar = [], []
    for k in acik:
        s, p = coz(k), poz[k]
        fiyat, degisim = fiyatlar[k]
        k_kur = 1.0 if s.para_birimi == "TRY" else kur
        deger = p["adet"] * fiyat if fiyat is not None else None
        deger_try = deger * k_kur if deger is not None and k_kur else None
        kz = deger - p["maliyet"] if deger is not None else None
        # USD hissede TL kârı: hisse katkısı bugünkü kurla, kalan fark kur katkısıdır.
        kur_katki = kz_try = None
        if deger_try is not None and not p["kur_eksik"]:
            kz_try = deger_try - p["maliyet_try"]
            kur_katki = p["maliyet"] * k_kur - p["maliyet_try"] if s.para_birimi == "USD" else 0.0
        satirlar.append({
            "sembol": k, "kisa": s.kisa, "ad": s.ad, "sektor": s.sektor, "piyasa": s.piyasa, "para_birimi": s.para_birimi,
            "adet": p["adet"], "ort_maliyet": p["maliyet"] / p["adet"], "maliyet": p["maliyet"], "fiyat": fiyat, "gunluk": degisim,
            "deger": deger, "deger_try": deger_try, "deger_usd": deger_try / kur if deger_try is not None and kur else None,
            "kar_zarar": kz, "kar_zarar_oran": kz / p["maliyet"] if kz is not None and p["maliyet"] > 0 else None,
            "kar_zarar_try": kz_try, "kur_katkisi_try": kur_katki, "eksik_gecmis": p["eksik"]})
    tam = [x for x in satirlar if x["deger_try"] is not None]
    top = sum(x["deger_try"] for x in tam)
    for x in satirlar:
        x["agirlik"] = x["deger_try"] / top if x["deger_try"] is not None and top > 0 else None
        if x["agirlik"] is not None and x["agirlik"] > ESIK_KONSANTRASYON:
            uyarilar.append(f"Portföyün {b.yuzde(x['agirlik'], False, 0)} kadarı {x['kisa']} hissesinde; %25 üzeri yoğunlaşma riski artırır.")
        if x["eksik_gecmis"]:
            uyarilar.append(f"{x['kisa']} için alışı görünmeyen bir satış var; geçmiş işlemlerin tamamını aktardığınızdan emin olun.")
    if len(tam) < len(satirlar):
        uyarilar.append("Bazı hisselerin güncel değeri hesaplanamadı; toplamlar bu hisseleri içermez.")
    satirlar.sort(key=lambda x: -(x["deger_try"] or 0))

    def dagilim(alan):
        d = defaultdict(float)
        for x in tam:
            d[x[alan]] += x["deger_try"]
        return [{"ad": a, "deger_try": t, "oran": t / top} for a, t in sorted(d.items(), key=lambda z: -z[1])] if top > 0 else []
    gerceklesen = {"TRY": 0.0, "USD": 0.0}
    for k in kodlar:
        gerceklesen[coz(k).para_birimi] += poz[k]["gerceklesen"]
    kzt = [x["kar_zarar_try"] for x in tam]
    return b.temizle({
        "satirlar": satirlar, "kur": kur, "toplam_try": top if tam or not satirlar else None,
        "toplam_usd": top / kur if kur and (tam or not satirlar) else None,
        "kar_zarar_try": sum(kzt) if kzt and all(z is not None for z in kzt) else None,
        "kur_katkisi_try": sum(x["kur_katkisi_try"] for x in tam) if kzt and all(z is not None for z in kzt) else None,
        "gerceklesen": gerceklesen, "sektorler": dagilim("sektor"), "para_birimleri": dagilim("para_birimi"),
        "risk": _portfoy_riski(tam, top), "uyarilar": uyarilar, "islem_sayisi": len(liste),
        "veri": {"kaynak": v.saglayici.ad, "gecikme": v.saglayici.gecikme, "demo": v.saglayici.demo}, "hesaplandi": b.simdi().isoformat()})


def _portfoy_riski(tam: list[dict], top: float) -> dict:
    """Bugünkü ağırlıkların son 1 yılda sabit tutulduğu varsayımıyla TL bazlı risk."""
    bos = {"beta": None, "volatilite": None, "max_dusus": None}
    if not tam or top <= 0:
        return bos
    try:
        v = servis()
        seriler = pd.concat({x["sembol"]: v.cevrilmis(v.kapanmis_seri(x["sembol"], "1D"), "TRY").df.close for x in tam}, axis=1)
        g = seriler.sort_index().ffill().pct_change().iloc[-252:].dropna()
        if len(g) < 120:
            return bos
        a = pd.Series({x["sembol"]: x["deger_try"] / top for x in tam})
        pg = (g * a).sum(axis=1)
        e = v.kapanmis_seri("XU100.IS", "1D").df.close.reindex(g.index).ffill().pct_change()
        cift = pd.concat([pg, e], axis=1).dropna()
        beta = float(cift.cov().iloc[0, 1] / cift.iloc[:, 1].var()) if len(cift) > 100 else None
        return {"beta": beta, "volatilite": float(pg.std() * 252**0.5), "max_dusus": risk.en_buyuk_dusus((1 + pg).cumprod())["oran"]}
    except Exception as e:
        log.warning("Portföy riski hesaplanamadı: %s", e)
        return bos


SABLON_CSV = ("Tarih;Sembol;İşlem;Adet;Fiyat;Para Birimi;Komisyon\n"
              "15.01.2026;THYAO;Alış;100;284,50;TRY;0\n20.02.2026;AAPL;Alış;2,5;189,45;USD;1,50\n")
