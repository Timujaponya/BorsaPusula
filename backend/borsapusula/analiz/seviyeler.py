"""Pivotlar, otomatik destek/direnç ve ATR tabanlı işlem planı."""

import numpy as np
import pandas as pd
from scipy.signal import find_peaks

from .indikatorler import atr

SIRA = ["R3", "R2", "R1", "P", "S1", "S2", "S3"]


def pivotlar(yuksek: float, dusuk: float, kapanis: float) -> dict[str, dict[str, float]]:
    p, f = (yuksek + dusuk + kapanis) / 3, yuksek - dusuk
    klasik = {"P": p, "R1": 2 * p - dusuk, "S1": 2 * p - yuksek, "R2": p + f, "S2": p - f,
              "R3": yuksek + 2 * (p - dusuk), "S3": dusuk - 2 * (yuksek - p)}
    fib = {"P": p}
    cam = {"P": p}
    for n, (fo, co) in enumerate(((0.382, 12), (0.618, 6), (1.0, 4)), 1):
        fib[f"R{n}"], fib[f"S{n}"] = p + fo * f, p - fo * f
        cam[f"R{n}"], cam[f"S{n}"] = kapanis + f * 1.1 / co, kapanis - f * 1.1 / co
    return {ad: {k: d[k] for k in SIRA} for ad, d in (("Klasik", klasik), ("Fibonacci", fib), ("Camarilla", cam))}


def destek_direnc(df: pd.DataFrame, pencere: int = 250, en_cok: int = 3) -> dict:
    """Yerel tepe/dipleri ATR genişliğinde kümeler; çok dokunulan ve yakın seviyeler öne çıkar."""
    d = df.iloc[-pencere:]
    a = atr(df).iloc[-1] if len(df) > 14 else np.nan
    if len(d) < 30 or not np.isfinite(a) or a <= 0:
        return {"destek": [], "direnc": []}
    tepe, _ = find_peaks(d.high.to_numpy(), distance=5, prominence=a)
    dip, _ = find_peaks(-d.low.to_numpy(), distance=5, prominence=a)
    noktalar = sorted([*d.high.to_numpy()[tepe], *d.low.to_numpy()[dip]])
    kumeler: list[list[float]] = []
    for x in noktalar:
        if kumeler and x - kumeler[-1][0] <= a:
            kumeler[-1].append(x)
        else:
            kumeler.append([x])
    fiyat = float(d.close.iloc[-1])
    sv = [{"fiyat": float(np.mean(k)), "dokunma": len(k)} for k in kumeler]
    destek = sorted((s for s in sv if s["fiyat"] < fiyat), key=lambda s: -s["fiyat"])[:en_cok]
    direnc = sorted((s for s in sv if s["fiyat"] > fiyat), key=lambda s: s["fiyat"])[:en_cok]
    return {"destek": destek, "direnc": direnc}


def islem_plani(df: pd.DataFrame, sd: dict) -> dict | None:
    """Alım yönlü plan: giriş bölgesi, stop ve iki hedef. Tutarlar serinin para birimindedir."""
    if len(df) < 20:
        return None
    a, k = float(atr(df).iloc[-1]), float(df.close.iloc[-1])
    if not np.isfinite(a) or a <= 0:
        return None
    destek = sd["destek"][0]["fiyat"] if sd["destek"] else None
    alt = k - 0.5 * a
    if destek is not None and alt < destek < k:
        alt = destek
    giris = (alt + k) / 2
    stop = alt - 1.5 * a
    dayanak = "1,5 ATR"
    if destek is not None and stop < destek - 0.25 * a < alt - 0.75 * a:
        stop, dayanak = destek - 0.25 * a, "en yakın desteğin altı"
    if stop <= 0:
        return None
    ustler = [d["fiyat"] for d in sd["direnc"] if d["fiyat"] >= giris + a]
    h1 = ustler[0] if ustler else giris + 2 * a
    h1_dayanak = "en yakın direnç" if ustler else "2 ATR"
    sonraki = [u for u in ustler if u >= h1 + 0.5 * a]
    h2 = sonraki[0] if sonraki else h1 + 1.5 * a
    risk = giris - stop
    return {"atr": a, "atr_oran": a / k, "giris_alt": alt, "giris_ust": k, "giris": giris, "stop": stop,
            "stop_oran": stop / giris - 1, "stop_dayanak": dayanak, "hedef1": h1, "hedef1_oran": h1 / giris - 1,
            "hedef1_dayanak": h1_dayanak, "hedef2": h2, "hedef2_oran": h2 / giris - 1,
            "ro1": (h1 - giris) / risk, "ro2": (h2 - giris) / risk}
