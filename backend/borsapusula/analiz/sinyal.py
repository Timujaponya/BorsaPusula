"""İndikatörleri Al/Nötr/Sat kararına ve -100..+100 konsensüs puanına çevirir."""

import math

import pandas as pd

from .. import bicim as b
from . import indikatorler as i

AL, NOTR, SAT = 1, 0, -1
ETIKET = {1: "AL", 0: "NÖTR", -1: "SAT", None: b.YOK}
DILIMLER = {"1h": "1 saat", "4h": "4 saat", "1D": "Günlük", "1W": "Haftalık"}
EN_AZ_MUM = 30


def _son(s: pd.Series, geri: int = 0):
    if len(s) <= geri:
        return None
    v = s.iloc[-1 - geri]
    return float(v) if pd.notna(v) else None


def genel_etiket(puan: float | None) -> str:
    if puan is None:
        return "VERİ YOK"
    if puan >= 50:
        return "GÜÇLÜ AL"
    if puan >= 10:
        return "AL"
    if puan > -10:
        return "NÖTR"
    return "SAT" if puan > -50 else "GÜÇLÜ SAT"


def _satir(ad, terim, deger, karar, bicim=None):
    metin = b.YOK if deger is None else (bicim(deger) if bicim else b.sayi(deger))
    return {"ad": ad, "terim": terim, "deger": deger, "metin": metin,
            "karar": karar if deger is not None else None, "etiket": ETIKET[karar if deger is not None else None]}


def _esik(v, alt, ust):
    """Aşırı satım bölgesi AL, aşırı alım bölgesi SAT."""
    return None if v is None else AL if v < alt else SAT if v > ust else NOTR


def _karsi(v, ref):
    return None if v is None or ref is None else AL if v > ref else SAT if v < ref else NOTR


def osilatorler(df: pd.DataFrame) -> list[dict]:
    c = df.close
    m, sr, bb, ax = i.macd(c), i.stoch_rsi(c), i.bollinger(c), i.adx(df)
    kapanis = _son(c)
    k, d = _son(sr.k), _son(sr.d)
    stoch = None if k is None or d is None else AL if k < 20 and k > d else SAT if k > 80 and k < d else NOTR
    g, dip, dim = _son(ax.adx), _son(ax.di_arti), _son(ax.di_eksi)
    adx_k = None if g is None else NOTR if g < 20 else AL if dip > dim else SAT
    ust, alt = _son(bb.ust), _son(bb.alt)
    yer = (kapanis - alt) / (ust - alt) if ust is not None and ust > alt else None
    mom = None if len(c) < 11 else float(c.iloc[-1] - c.iloc[-11])
    r, cc, w = _son(i.rsi(c)), _son(i.cci(df)), _son(i.williams_r(df))
    return [
        _satir("RSI (14)", "RSI", r, _esik(r, 30, 70)),
        _satir("MACD (12, 26, 9)", "MACD", _son(m.macd) if _son(m.sinyal) is not None else None,
               _karsi(_son(m.macd), _son(m.sinyal))),
        _satir("Stochastic RSI", "Stochastic RSI", k, stoch),
        _satir("CCI (20)", "CCI", cc, _esik(cc, -100, 100)),
        _satir("Williams %R (14)", "Williams %R", w, _esik(w, -80, -20)),
        _satir("Momentum (10)", "Momentum", mom, _karsi(mom, 0)),
        _satir("ADX (14)", "ADX", g, adx_k),
        _satir("Bollinger konumu", "Bollinger", yer, _esik(yer, 0, 1), lambda v: b.yuzde(v, False, 0)),
    ]


def ortalamalar(df: pd.DataFrame, dilim: str) -> list[dict]:
    c = df.close
    k = _son(c)
    satirlar = []
    for ad, fn in (("SMA", i.sma), ("EMA", i.ema)):
        for n in (10, 20, 50, 100, 200):
            v = _son(fn(c, n))
            satirlar.append(_satir(f"{ad} {n}", ad, v, _karsi(k, v)))
    h = i.hull(c)
    hv, ho = _son(h), _son(h, 1)
    satirlar.append(_satir("Hull MA (9)", "Hull MA", hv, _karsi(hv, ho)))
    v = _son(i.vwap(df, dilim in ("15m", "1h", "4h")))
    satirlar.append(_satir("VWAP", "VWAP", v, _karsi(k, v)))
    st = i.supertrend(df)
    y = _son(st.yon)
    satirlar.append(_satir("Supertrend (10, 3)", "Supertrend", _son(st.cizgi), None if y is None else int(y)))
    ic = i.ichimoku(df)
    a, bb = _son(ic.span_a), _son(ic.span_b)
    if a is None or bb is None:
        satirlar.append(_satir("Ichimoku bulutu", "Ichimoku", None, None))
    else:
        satirlar.append(_satir("Ichimoku bulutu", "Ichimoku", (a + bb) / 2,
                               AL if k > max(a, bb) else SAT if k < min(a, bb) else NOTR))
    return satirlar


def _ozet(satirlar: list[dict]) -> dict:
    k = [s["karar"] for s in satirlar if s["karar"] is not None]
    puan = 100 * sum(k) / len(k) if k else None
    return {"al": k.count(1), "notr": k.count(0), "sat": k.count(-1), "puan": puan, "etiket": genel_etiket(puan)}


def dilim_sinyali(df: pd.DataFrame, dilim: str) -> dict:
    """Tek zaman dilimi için konsensüs. `df` yalnız kapanmış mumları içermelidir."""
    if len(df) < EN_AZ_MUM:
        return {"dilim": dilim, "ad": DILIMLER.get(dilim, dilim), "osilatorler": [], "ortalamalar": [],
                "osilator_ozet": _ozet([]), "ortalama_ozet": _ozet([]), "puan": None, "etiket": genel_etiket(None),
                "mum_zamani": None}
    o, m = osilatorler(df), ortalamalar(df, dilim)
    oo, mo = _ozet(o), _ozet(m)
    parca = [x["puan"] for x in (oo, mo) if x["puan"] is not None]
    puan = sum(parca) / len(parca) if parca else None
    return {"dilim": dilim, "ad": DILIMLER.get(dilim, dilim), "osilatorler": o, "ortalamalar": m,
            "osilator_ozet": oo, "ortalama_ozet": mo, "puan": puan, "etiket": genel_etiket(puan),
            "mum_zamani": df.index[-1].isoformat()}


AGIRLIK = {"1D": 0.45, "1W": 0.30, "4h": 0.15, "1h": 0.10}


def konsensus(matris: dict[str, dict]) -> float | None:
    """Zaman dilimlerinin ağırlıklı ortalaması; eksik dilimin ağırlığı diğerlerine dağılır."""
    var = [(AGIRLIK[d], s["puan"]) for d, s in matris.items() if d in AGIRLIK and s["puan"] is not None]
    if not var or matris.get("1D", {}).get("puan") is None:
        return None
    return math.fsum(a * p for a, p in var) / math.fsum(a for a, _ in var)
