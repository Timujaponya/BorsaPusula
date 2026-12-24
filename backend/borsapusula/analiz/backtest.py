"""Midas maliyetli, geleceğe bakmayan strateji sınaması.

Kural: sinyal i. mumun kapanışında oluşur, işlem (i+1). mumun açılışında gerçekleşir.
Al-Tut kıyası aynı dönem, aynı maliyetlerle hesaplanır.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..ayarlar import ayarlar
from ..hatalar import PusulaHatasi
from . import indikatorler as i


@dataclass(frozen=True)
class Maliyet:
    sabit: float = 0.0  # işlem başına, serinin para biriminde
    oran: float = 0.0
    kayma: float = 0.0
    tam_adet: bool = False  # BIST'te kesirli hisse alınamaz

    @staticmethod
    def midas(piyasa: str) -> "Maliyet":
        a = ayarlar()
        if piyasa == "ABD":
            return Maliyet(sabit=a.abd_sabit_komisyon, kayma=a.abd_kayma)
        return Maliyet(oran=a.bist_komisyon_orani, kayma=a.bist_kayma, tam_adet=True)

    def komisyon(self, tutar: float) -> float:
        return self.sabit + self.oran * tutar


# --- Hazır stratejiler: (df) -> (giriş, çıkış) boole serileri ---

def _yukari(a, b):
    b0 = b.shift() if isinstance(b, pd.Series) else b
    return (a > b) & (a.shift() <= b0)


def _asagi(a, b):
    b0 = b.shift() if isinstance(b, pd.Series) else b
    return (a < b) & (a.shift() >= b0)


def _ema(df):
    h, y = i.ema(df.close, 20), i.ema(df.close, 50)
    return _yukari(h, y), _asagi(h, y)


def _rsi(df):
    r = i.rsi(df.close)
    return _yukari(r, 30), _asagi(r, 70)


def _macd(df):
    m, trend = i.macd(df.close), i.ema(df.close, 200)
    return _yukari(m.macd, m.sinyal) & (df.close > trend), _asagi(m.macd, m.sinyal)


def _super(df):
    y = i.supertrend(df).yon
    return (y == 1) & (y.shift() == -1), (y == -1) & (y.shift() == 1)


def _boll(df):
    b = i.bollinger(df.close)
    return _yukari(df.close, b.alt), df.close >= b.orta


@dataclass(frozen=True)
class Strateji:
    kod: str
    ad: str
    aciklama: str
    fn: Callable


STRATEJILER = {s.kod: s for s in [
    Strateji("ema", "EMA 20/50 Kesişimi", "Kısa ortalama uzun ortalamayı yukarı kesince alır, aşağı kesince satar.", _ema),
    Strateji("rsi", "RSI Aşırı Satım/Alım", "RSI 30'un üstüne dönünce alır, 70'in altına inince satar.", _rsi),
    Strateji("macd", "MACD + Trend Filtresi", "MACD sinyali yukarı keser ve fiyat EMA 200 üstündeyse alır, aşağı kesince satar.", _macd),
    Strateji("supertrend", "Supertrend Takibi", "Supertrend yükselişe dönünce alır, düşüşe dönünce satar.", _super),
    Strateji("bollinger", "Bollinger Ortalama Dönüş", "Fiyat alt bandın üstüne dönünce alır, orta banda ulaşınca satar.", _boll),
]}

# --- Özel strateji kuralları ---

ISLENENLER: dict[str, tuple[str, Callable]] = {
    "kapanis": ("Kapanış fiyatı", lambda d: d.close),
    "rsi": ("RSI (14)", lambda d: i.rsi(d.close)),
    "macd": ("MACD", lambda d: i.macd(d.close).macd),
    "macd_sinyal": ("MACD sinyal çizgisi", lambda d: i.macd(d.close).sinyal),
    "stoch_k": ("Stochastic RSI %K", lambda d: i.stoch_rsi(d.close).k),
    "cci": ("CCI (20)", lambda d: i.cci(d)),
    "williams": ("Williams %R", lambda d: i.williams_r(d)),
    "adx": ("ADX (14)", lambda d: i.adx(d).adx),
    "rvol": ("Göreli hacim (RVOL)", lambda d: i.rvol(d)),
    "supertrend": ("Supertrend çizgisi", lambda d: i.supertrend(d).cizgi),
    "bb_ust": ("Bollinger üst bant", lambda d: i.bollinger(d.close).ust),
    "bb_orta": ("Bollinger orta bant", lambda d: i.bollinger(d.close).orta),
    "bb_alt": ("Bollinger alt bant", lambda d: i.bollinger(d.close).alt),
    **{f"{t}{n}": (f"{t.upper()} {n}", lambda d, t=t, n=n: getattr(i, t)(d.close, n))
       for t in ("sma", "ema") for n in (10, 20, 50, 100, 200)},
}
OPERATORLER = {">": "büyüktür", "<": "küçüktür", "yukari_keser": "yukarı keser", "asagi_keser": "aşağı keser"}


def _kural(df: pd.DataFrame, k: dict) -> pd.Series:
    def al(x):
        if isinstance(x, (int, float)):
            return float(x)
        if x not in ISLENENLER:
            raise PusulaHatasi(f"Bilinmeyen kural öğesi: {x}")
        return ISLENENLER[x][1](df)
    if isinstance(k["sol"], (int, float)):
        raise PusulaHatasi("Kuralın sol tarafı bir gösterge olmalıdır.")
    sol, sag = al(k["sol"]), al(k["sag"])
    match k["op"]:
        case ">":
            return sol > sag
        case "<":
            return sol < sag
        case "yukari_keser":
            return _yukari(sol, sag)
        case "asagi_keser":
            return _asagi(sol, sag)
    raise PusulaHatasi("Bilinmeyen karşılaştırma türü.")


def ozel_sinyal(df: pd.DataFrame, giris: list[dict], cikis: list[dict], baglac_giris="VE", baglac_cikis="VEYA"):
    if not giris or not cikis:
        raise PusulaHatasi("Özel strateji için en az bir giriş ve bir çıkış kuralı gerekir.")

    def birlestir(kurallar, baglac):
        m = pd.concat([_kural(df, k) for k in kurallar], axis=1)
        return m.all(axis=1) if baglac == "VE" else m.any(axis=1)
    return birlestir(giris, baglac_giris), birlestir(cikis, baglac_cikis)


@dataclass
class Sonuc:
    ozet: dict
    islemler: list[dict]
    egri: pd.Series
    al_tut_egri: pd.Series
    acik: dict | None = field(default=None)


def _mdd(e: np.ndarray) -> float:
    zirve = np.maximum.accumulate(e)
    return float((e / zirve - 1).min())


def _yillik(oran: float, gun: int) -> float | None:
    return (1 + oran) ** (365.25 / gun) - 1 if gun >= 180 and oran > -1 else None


def calistir(df: pd.DataFrame, giris: pd.Series, cikis: pd.Series, m: Maliyet, sermaye: float,
             baslangic: pd.Timestamp | None = None) -> Sonuc:
    """`baslangic` öncesi mumlar yalnız indikatör ısınması içindir, işlem açılmaz."""
    if sermaye <= 0:
        raise PusulaHatasi("Başlangıç sermayesi sıfırdan büyük olmalıdır.")
    o, c, idx = df.open.to_numpy(float), df.close.to_numpy(float), df.index
    gir, cik = giris.fillna(False).to_numpy(bool), cikis.fillna(False).to_numpy(bool)
    ilk = int(idx.searchsorted(baslangic)) if baslangic is not None else 0
    n = len(df)
    if n - ilk < 30:
        raise PusulaHatasi("Seçilen dönemde backtest için yeterli veri yok (en az 30 mum gerekir).")

    def al(nakit: float, fiyat: float) -> tuple[float, float, float]:
        p = fiyat * (1 + m.kayma)
        adet = max(0.0, (nakit - m.sabit) / (p * (1 + m.oran)))
        if m.tam_adet:
            adet = float(np.floor(adet + 1e-9))
        return (adet, p, m.komisyon(adet * p)) if adet > 0 else (0.0, p, 0.0)

    nakit, adet, maliyet, acik = float(sermaye), 0.0, 0.0, None
    egri, islemler = np.empty(n - ilk), []
    tasima = 0
    for t in range(ilk, n):
        # 1) Bir önceki kapanışın sinyali bugünkü açılışta uygulanır.
        if t > ilk:
            if adet == 0 and gir[t - 1] and not cik[t - 1]:
                adet, p, kom = al(nakit, o[t])
                if adet:
                    nakit -= adet * p + kom
                    maliyet += kom + adet * (p - o[t])
                    acik = {"giris_tarihi": idx[t].isoformat(), "giris_fiyati": p, "adet": adet, "_kom": kom, "_t": t}
            elif adet > 0 and cik[t - 1]:
                p = o[t] * (1 - m.kayma)
                kom = m.komisyon(adet * p)
                nakit += adet * p - kom
                maliyet += kom + adet * (o[t] - p)
                yatirilan = adet * acik["giris_fiyati"] + acik["_kom"]
                kar = adet * p - kom - yatirilan
                islemler.append({"giris_tarihi": acik["giris_tarihi"], "giris_fiyati": acik["giris_fiyati"], "adet": adet,
                                 "cikis_tarihi": idx[t].isoformat(), "cikis_fiyati": p, "kar": kar,
                                 "getiri": kar / yatirilan, "mum": t - acik["_t"]})
                adet, acik = 0.0, None
        # 2) Gün sonu değeri.
        tasima += adet > 0
        egri[t - ilk] = nakit + adet * c[t]

    # Al-Tut: ilk işlem yapılabilen açılışta (stratejiyle aynı) alınır, elde tutulur.
    bn, be = float(sermaye), np.empty(n - ilk)
    be[0] = bn
    ba, bp, bk = al(bn, o[ilk + 1])
    be[1:] = bn - ba * bp - bk + ba * c[ilk + 1:]

    e, h = pd.Series(egri, idx[ilk:]), pd.Series(be, idx[ilk:])
    kz = np.array([x["kar"] for x in islemler])
    kazanc, kayip = kz[kz > 0], kz[kz <= 0]
    gun = (idx[-1] - idx[ilk]).days
    top, bh = float(egri[-1] / sermaye - 1), float(be[-1] / sermaye - 1)
    g = [x["getiri"] for x in islemler]
    ozet = {
        "baslangic": idx[ilk].isoformat(), "bitis": idx[-1].isoformat(), "sermaye": sermaye, "son_deger": float(egri[-1]),
        "getiri": top, "yillik_getiri": _yillik(top, gun), "al_tut_getiri": bh, "al_tut_yillik": _yillik(bh, gun),
        "al_tut_farki": top - bh, "islem_sayisi": len(islemler),
        "kazanma_orani": len(kazanc) / len(kz) if len(kz) else None,
        "kar_faktoru": float(kazanc.sum() / -kayip.sum()) if len(kayip) and kayip.sum() < 0 and len(kazanc) else None,
        "ort_kazanc": float(np.mean([x for x in g if x > 0])) if len(kazanc) else None,
        "ort_kayip": float(np.mean([x for x in g if x <= 0])) if len(kayip) else None,
        "max_dusus": _mdd(egri), "al_tut_max_dusus": _mdd(be), "toplam_maliyet": maliyet,
        "piyasada_kalma": tasima / (n - ilk),
        "maliyet_modeli": {"sabit": m.sabit, "oran": m.oran, "kayma": m.kayma},
    }
    if acik:
        yatirilan = acik["adet"] * acik["giris_fiyati"] + acik["_kom"]
        acik = {"giris_tarihi": acik["giris_tarihi"], "giris_fiyati": acik["giris_fiyati"], "adet": acik["adet"],
                "getiri": acik["adet"] * c[-1] / yatirilan - 1}
    return Sonuc(ozet, islemler, e, h, acik)


def hazir(df: pd.DataFrame, kod: str, m: Maliyet, sermaye: float, baslangic=None) -> Sonuc:
    if kod not in STRATEJILER:
        raise PusulaHatasi("Bilinmeyen strateji.")
    g, c = STRATEJILER[kod].fn(df)
    return calistir(df, g, c, m, sermaye, baslangic)


def varsayilan_sermaye(para_birimi: str) -> float:
    return 100_000.0 if para_birimi == "TRY" else 10_000.0


def varsayilan_baslangic(df: pd.DataFrame, yil: int = 5) -> pd.Timestamp:
    """Son `yil` yıl; indikatörlerin ısınması için en az 200 mum önce bırakılır."""
    istenen = df.index[-1] - pd.DateOffset(years=yil)
    return max(istenen, df.index[min(200, len(df) - 1)])


def toplu(df: pd.DataFrame, piyasa: str, para_birimi: str) -> list[dict]:
    """Beş hazır stratejinin tümü. En iyisi seçilmez; hepsi birlikte raporlanır."""
    if len(df) < 260:
        return []
    bas, m, s = varsayilan_baslangic(df), Maliyet.midas(piyasa), varsayilan_sermaye(para_birimi)
    return [{"kod": k, "ad": st.ad, "aciklama": st.aciklama, **hazir(df, k, m, s, bas).ozet} for k, st in STRATEJILER.items()]
