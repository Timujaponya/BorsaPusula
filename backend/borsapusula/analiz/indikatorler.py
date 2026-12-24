"""Teknik indikatörler. Tanımlar TradingView/Wilder ile aynıdır ve pandas-ta'ya karşı test edilir.

Her fonksiyon yalnızca geçmiş ve o anki muma bakar; geleceğe bakan kaydırma yoktur.
"""

import numpy as np
import pandas as pd


def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def _tohumlu(s: pd.Series, n: int, alfa: float) -> pd.Series:
    """İlk değeri N mumluk basit ortalama olan üstel ortalama."""
    x = s.to_numpy(float)
    y = np.full(len(x), np.nan)
    ilk = np.flatnonzero(~np.isnan(x))
    if not len(ilk) or len(x) - ilk[0] < n:
        return pd.Series(y, index=s.index)
    i = ilk[0] + n - 1
    y[i] = np.mean(x[ilk[0]:i + 1])
    for k in range(i + 1, len(x)):
        y[k] = y[k - 1] if np.isnan(x[k]) else alfa * x[k] + (1 - alfa) * y[k - 1]
    return pd.Series(y, index=s.index)


def ema(s: pd.Series, n: int) -> pd.Series:
    return _tohumlu(s, n, 2 / (n + 1))


def rma(s: pd.Series, n: int) -> pd.Series:
    return _tohumlu(s, n, 1 / n)


def wma(s: pd.Series, n: int) -> pd.Series:
    w = np.arange(1, n + 1)
    return s.rolling(n).apply(lambda x: np.dot(x, w) / w.sum(), raw=True)


def hull(s: pd.Series, n: int = 9) -> pd.Series:
    return wma(2 * wma(s, n // 2) - wma(s, n), int(n**0.5))


def rsi(c: pd.Series, n: int = 14) -> pd.Series:
    d = c.diff()
    yuk, dus = rma(d.clip(lower=0).where(d.notna()), n), rma((-d).clip(lower=0).where(d.notna()), n)
    toplam = yuk + dus
    return (100 * yuk / toplam.where(toplam > 0)).where(toplam != 0, 50.0).where(toplam.notna())


def macd(c: pd.Series, hizli=12, yavas=26, sinyal=9) -> pd.DataFrame:
    m = ema(c, hizli) - ema(c, yavas)
    s = ema(m, sinyal)
    return pd.DataFrame({"macd": m, "sinyal": s, "hist": m - s})


def stoch_rsi(c: pd.Series, n=14, k=3, d=3) -> pd.DataFrame:
    r = rsi(c, n)
    alt, ust = r.rolling(n).min(), r.rolling(n).max()
    ham = 100 * (r - alt) / (ust - alt).where(ust > alt)
    kk = ham.rolling(k).mean()
    return pd.DataFrame({"k": kk, "d": kk.rolling(d).mean()})


def cci(df: pd.DataFrame, n=20) -> pd.Series:
    tp = (df.high + df.low + df.close) / 3
    ort = tp.rolling(n).mean()
    sapma = tp.rolling(n).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
    return (tp - ort) / (0.015 * sapma.where(sapma > 0))


def williams_r(df: pd.DataFrame, n=14) -> pd.Series:
    ust, alt = df.high.rolling(n).max(), df.low.rolling(n).min()
    return -100 * (ust - df.close) / (ust - alt).where(ust > alt)


def bollinger(c: pd.Series, n=20, k=2.0) -> pd.DataFrame:
    o, s = c.rolling(n).mean(), c.rolling(n).std(ddof=0)
    return pd.DataFrame({"orta": o, "ust": o + k * s, "alt": o - k * s})


def gercek_aralik(df: pd.DataFrame) -> pd.Series:
    onceki = df.close.shift()
    return pd.concat([df.high - df.low, (df.high - onceki).abs(), (df.low - onceki).abs()], axis=1).max(axis=1)


def atr(df: pd.DataFrame, n=14) -> pd.Series:
    return rma(gercek_aralik(df), n)


def adx(df: pd.DataFrame, n=14) -> pd.DataFrame:
    yuk, dus = df.high.diff(), -df.low.diff()
    arti = yuk.where((yuk > dus) & (yuk > 0), 0.0)
    eksi = dus.where((dus > yuk) & (dus > 0), 0.0)
    arti.iloc[:1] = eksi.iloc[:1] = np.nan
    tr = gercek_aralik(df)
    tr.iloc[:1] = np.nan
    a = rma(tr, n)
    a = a.where(a > 0)
    dip, dim = 100 * rma(arti, n) / a, 100 * rma(eksi, n) / a
    t = dip + dim
    return pd.DataFrame({"adx": rma(100 * (dip - dim).abs() / t.where(t > 0), n), "di_arti": dip, "di_eksi": dim})


def obv(df: pd.DataFrame) -> pd.Series:
    return (np.sign(df.close.diff()).fillna(0) * df.volume).cumsum()


def rvol(df: pd.DataFrame, n=20) -> pd.Series:
    ort = df.volume.shift().rolling(n).mean()
    return df.volume / ort.where(ort > 0)


def vwap(df: pd.DataFrame, gun_ici: bool, n=20) -> pd.Series:
    """Gün içinde seans başından, günlük ve üzerinde son N mumdan hesaplanır."""
    tp = (df.high + df.low + df.close) / 3
    pay, hacim = tp * df.volume, df.volume
    if gun_ici:
        g = df.index.date
        pay, hacim = pay.groupby(g).cumsum(), hacim.groupby(g).cumsum()
    else:
        pay, hacim = pay.rolling(n).sum(), hacim.rolling(n).sum()
    return pay / hacim.where(hacim > 0)


def supertrend(df: pd.DataFrame, n=10, k=3.0) -> pd.DataFrame:
    a = atr(df, n).to_numpy()
    orta = ((df.high + df.low) / 2).to_numpy()
    c = df.close.to_numpy()
    ust, alt = orta + k * a, orta - k * a
    cizgi, yon = np.full(len(c), np.nan), np.full(len(c), np.nan)
    basla = np.flatnonzero(~np.isnan(a))
    if len(basla):
        i0 = basla[0]
        yon[i0] = 1 if c[i0] > orta[i0] else -1
        cizgi[i0] = alt[i0] if yon[i0] == 1 else ust[i0]
        for i in range(i0 + 1, len(c)):
            if not (ust[i] < ust[i - 1] or c[i - 1] > ust[i - 1]):
                ust[i] = ust[i - 1]
            if not (alt[i] > alt[i - 1] or c[i - 1] < alt[i - 1]):
                alt[i] = alt[i - 1]
            if yon[i - 1] == 1:
                yon[i] = -1 if c[i] < alt[i] else 1
            else:
                yon[i] = 1 if c[i] > ust[i] else -1
            cizgi[i] = alt[i] if yon[i] == 1 else ust[i]
    return pd.DataFrame({"cizgi": cizgi, "yon": yon}, index=df.index)


def ichimoku(df: pd.DataFrame, t=9, k=26, b=52) -> pd.DataFrame:
    """Bulut (span A/B) 26 mum önce hesaplanan değerdir; bugünün bulutu geçmişten gelir."""
    def orta(n):
        return (df.high.rolling(n).max() + df.low.rolling(n).min()) / 2
    tenkan, kijun = orta(t), orta(k)
    return pd.DataFrame({"tenkan": tenkan, "kijun": kijun, "span_a": ((tenkan + kijun) / 2).shift(k - 1),
                         "span_b": orta(b).shift(k - 1)})
