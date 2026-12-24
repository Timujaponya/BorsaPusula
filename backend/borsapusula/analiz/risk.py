"""Geçmiş performans ve risk ölçüleri (günlük, düzeltilmiş kapanışlarla)."""

import numpy as np
import pandas as pd

YIL = 252
DONEMLER = [("1H", pd.DateOffset(weeks=1)), ("1A", pd.DateOffset(months=1)), ("3A", pd.DateOffset(months=3)),
            ("6A", pd.DateOffset(months=6)), ("YB", None), ("1Y", pd.DateOffset(years=1)),
            ("3Y", pd.DateOffset(years=3)), ("5Y", pd.DateOffset(years=5))]


def donem_getirileri(c: pd.Series) -> dict[str, float | None]:
    """Dönem başı, o tarihteki veya öncesindeki son kapanıştır. Geçmiş yetmezse None."""
    sonuc = {}
    if c.empty:
        return {ad: None for ad, _ in DONEMLER}
    son = c.index[-1]
    for ad, fark in DONEMLER:
        bas = pd.Timestamp(year=son.year, month=1, day=1, tz=son.tz) - pd.Timedelta(days=1) if fark is None else son - fark
        once = c[c.index <= bas]
        sonuc[ad] = float(c.iloc[-1] / once.iloc[-1] - 1) if len(once) else None
    return sonuc


def aylik_isi_haritasi(c: pd.Series, yil: int = 5) -> list[dict]:
    if c.empty:
        return []
    ay = c.groupby(c.index.tz_localize(None).to_period("M")).last()
    g = ay.pct_change()
    son = ay.index[-1].year
    satirlar = []
    for y in range(son - yil + 1, son + 1):
        aylar = [float(g[p]) if (p := pd.Period(year=y, month=m, freq="M")) in g.index and pd.notna(g[p]) else None
                 for m in range(1, 13)]
        dolu = [a for a in aylar if a is not None]
        satirlar.append({"yil": y, "aylar": aylar, "toplam": float(np.prod([1 + a for a in dolu]) - 1) if dolu else None})
    return satirlar


def dusus_serisi(c: pd.Series) -> pd.Series:
    return c / c.cummax() - 1


def en_buyuk_dusus(c: pd.Series) -> dict | None:
    if len(c) < 2:
        return None
    d = dusus_serisi(c)
    dip = d.idxmin()
    if d[dip] == 0:
        return {"oran": 0.0, "zirve": None, "dip": None, "toparlanma": None, "dusus_gun": 0, "toparlanma_gun": 0}
    zirve = c[:dip].idxmax()
    sonra = c[dip:]
    ustu = sonra[sonra >= c[zirve]]
    donus = ustu.index[0] if len(ustu) else None
    return {"oran": float(d[dip]), "zirve": zirve.date().isoformat(), "dip": dip.date().isoformat(),
            "toparlanma": donus.date().isoformat() if donus is not None else None,
            "dusus_gun": (dip - zirve).days, "toparlanma_gun": (donus - dip).days if donus is not None else None}


def metrikler(c: pd.Series, endeks: pd.Series | None, risksiz: float) -> dict:
    """Volatilite/Sharpe/Sortino/Beta son 1 yıl, Max Drawdown son 5 yıl üzerinden."""
    bos = {"volatilite": None, "beta": None, "sharpe": None, "sortino": None, "yillik_getiri": None,
           "risksiz": risksiz, "max_dusus": None}
    bes = c[c.index >= c.index[-1] - pd.DateOffset(years=5)] if len(c) else c
    bos["max_dusus"] = en_buyuk_dusus(bes)
    g = c.pct_change().dropna().iloc[-YIL:]
    if len(g) < 120:
        return bos
    gunluk_rf = (1 + risksiz) ** (1 / YIL) - 1
    fazla = g - gunluk_rf
    vol = float(g.std() * YIL**0.5)
    asagi = float(np.sqrt((fazla.clip(upper=0) ** 2).mean()) * YIL**0.5)
    yillik = float(fazla.mean() * YIL)
    beta = None
    if endeks is not None:
        cift = pd.concat([g, endeks.pct_change()], axis=1, join="inner").dropna()
        if len(cift) >= 120 and cift.iloc[:, 1].var() > 0:
            beta = float(cift.cov().iloc[0, 1] / cift.iloc[:, 1].var())
    return {**bos, "volatilite": vol, "beta": beta, "sharpe": yillik / vol if vol > 0 else None,
            "sortino": yillik / asagi if asagi > 0 else None, "yillik_getiri": float((1 + g).prod() - 1)}
