"""PDF için vektörel SVG grafikler. Renkler web arayüzündeki göstergelerle aynıdır."""

import math
from html import escape

import pandas as pd

from .. import bicim as b

YESIL, KIRMIZI, KEHRIBAR = "#047857", "#B91C1C", "#B45309"
MUM_YUK, MUM_DUS = "#10B981", "#EF4444"
EMA20, EMA50, EMA200, BANT, ENDEKS = "#38BDF8", "#F59E0B", "#A855F7", "#64748B", "#94A3B8"
CIZGI, IKINCIL, MARKA = "#E2E8F0", "#475569", "#1E3A8A"
AYLAR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
_F = 'font-family="JetBrains Mono" font-size="8"'


def _n(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def guzel_adimlar(alt: float, ust: float, adet: int = 5) -> list[float]:
    if not ust > alt:
        return [alt]
    ham = (ust - alt) / adet
    us = 10 ** math.floor(math.log10(ham))
    adim = next(k * us for k in (1, 2, 2.5, 5, 10) if k * us >= ham)
    ilk = math.ceil(alt / adim) * adim
    return [ilk + i * adim for i in range(int((ust - ilk) / adim + 1e-9) + 1)]


def _yol(xs, ys) -> str:
    """NaN noktalarda çizgi kopar."""
    parca, yeni = [], True
    for x, y in zip(xs, ys, strict=True):
        if y is None or y != y:
            yeni = True
            continue
        parca.append(f"{'M' if yeni else 'L'}{_n(x)} {_n(y)}")
        yeni = False
    return "".join(parca)


def _svg(g: float, y: float, govde: list[str], etiket: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {g} {y}" width="100%" role="img" aria-label="{escape(etiket)}">'
            + "".join(govde) + "</svg>")


def _tarih_ekseni(idx: pd.DatetimeIndex, x, y: float, adet: int = 7) -> list[str]:
    s, n = [], len(idx)
    uzun = (idx[-1] - idx[0]).days > 500
    for k in range(adet):
        i = round(k * (n - 1) / (adet - 1))
        t = idx[i]
        ad = f"{AYLAR[t.month - 1]} {t.year}" if uzun else f"{t.day:02d}.{t.month:02d}.{t.year % 100:02d}"
        yer = "start" if k == 0 else "end" if k == adet - 1 else "middle"
        s.append(f'<text x="{_n(x(i))}" y="{y}" {_F} fill="{IKINCIL}" text-anchor="{yer}">{ad}</text>')
    return s


def mum_grafigi(df: pd.DataFrame, cizgiler: dict[str, pd.Series], bant: tuple | None, seviyeler: list[tuple], isaretler: list[tuple],
                birim: str, haber_gunleri: set[str], mum: int = 130, g: float = 690, yuk: float = 330) -> str:
    """seviyeler: (fiyat, ad, renk); isaretler: (tarih, 'AL'|'SAT')."""
    d = df.iloc[-mum:]
    if len(d) < 2:
        return ""
    sag, ust, alt, hac = 62, 8, 18, 44
    pg, py = g - sag, yuk - alt - hac - 10
    parcalar = [d.low, d.high] + ([s.reindex(d.index) for s in bant] if bant else [])
    enaz, encok = min(p.min() for p in parcalar), max(p.max() for p in parcalar)
    pay = (encok - enaz) * 0.05 or 1
    enaz, encok = enaz - pay, encok + pay
    adim = pg / len(d)

    def x(i):
        return (i + 0.5) * adim

    def y(v):
        return ust + (encok - v) / (encok - enaz) * (py - ust)
    s = []
    for v in guzel_adimlar(enaz, encok):
        s.append(f'<line x1="0" x2="{pg}" y1="{_n(y(v))}" y2="{_n(y(v))}" stroke="{CIZGI}" stroke-width=".6"/>'
                 f'<text x="{pg + 4}" y="{_n(y(v) + 3)}" {_F} fill="{IKINCIL}">{b.sayi(v)}</text>')
    xs = [x(i) for i in range(len(d))]
    if bant:
        u, a = (k.reindex(d.index) for k in bant)
        var = [i for i in range(len(d)) if pd.notna(u.iloc[i]) and pd.notna(a.iloc[i])]
        if var:
            nokta = [f"{_n(xs[i])},{_n(y(u.iloc[i]))}" for i in var] + [f"{_n(xs[i])},{_n(y(a.iloc[i]))}" for i in reversed(var)]
            s.append(f'<polygon points="{" ".join(nokta)}" fill="{BANT}" fill-opacity=".08"/>')
        for k in (u, a):
            s.append(f'<path d="{_yol(xs, [y(v) if v == v else None for v in k])}" fill="none" '
                     f'stroke="{BANT}" stroke-width=".8" stroke-dasharray="3 2"/>')
    hmax = d.volume.max() or 1
    taban = yuk - alt
    for i, (_, m) in enumerate(d.iterrows()):
        r = MUM_YUK if m.close >= m.open else MUM_DUS
        w = max(1.0, adim * 0.66)
        yo, yc = y(m.open), y(m.close)
        s.append(f'<path d="M{_n(xs[i])} {_n(y(m.high))}V{_n(y(m.low))}" stroke="{r}" stroke-width=".8"/>'
                 f'<rect x="{_n(xs[i] - w / 2)}" y="{_n(min(yo, yc))}" width="{_n(w)}" height="{_n(max(.7, abs(yo - yc)))}" fill="{r}"/>')
        hh = m.volume / hmax * hac
        s.append(f'<rect x="{_n(xs[i] - w / 2)}" y="{_n(taban - hh)}" width="{_n(w)}" height="{_n(hh)}" fill="{r}" fill-opacity=".45"/>')
    s.append(f'<text x="2" y="{_n(taban - hac + 6)}" {_F} fill="{IKINCIL}">Hacim</text>')
    for renk, seri in cizgiler.items():
        v = seri.reindex(d.index)
        s.append(f'<path d="{_yol(xs, [y(k) if k == k and enaz <= k <= encok else None for k in v])}" fill="none" stroke="{renk}" '
                 f'stroke-width="{1.8 if renk == EMA200 else 1.3}"/>')
    dolu: list[float] = []
    for fiyat, ad, renk in seviyeler:
        if not enaz <= fiyat <= encok:
            continue
        yy = y(fiyat)
        s.append(f'<line x1="0" x2="{pg}" y1="{_n(yy)}" y2="{_n(yy)}" stroke="{renk}" stroke-width="1" stroke-dasharray="5 3"/>')
        if all(abs(yy - k) > 9 for k in dolu):
            dolu.append(yy)
            s.append(f'<text x="3" y="{_n(yy - 2.5)}" {_F} font-weight="700" fill="{renk}" stroke="#fff" stroke-width="2.5" '
                     f'paint-order="stroke">{escape(ad)} {b.para(fiyat, birim)}</text>')
    yer = {t.date().isoformat(): i for i, t in enumerate(d.index)}
    for t, tur in isaretler:
        i = yer.get(t)
        if i is None:
            continue
        al, m = tur == "AL", d.iloc[i]
        yy = y(m.low) + 6 if al else y(m.high) - 6
        k = 1 if al else -1
        s.append(f'<path d="M{_n(xs[i])} {_n(yy)}l-4 {7 * k}h8z" fill="{YESIL if al else KIRMIZI}"/>'
                 f'<text x="{_n(xs[i])}" y="{_n(yy + (15 if al else -9))}" {_F} font-size="7" font-weight="700" text-anchor="middle" '
                 f'fill="{YESIL if al else KIRMIZI}">{tur}</text>')
    for t in haber_gunleri:
        if t in yer:
            s.append(f'<circle cx="{_n(xs[yer[t]])}" cy="{_n(taban - hac - 4)}" r="2.6" fill="{MARKA}"/>')
    son = d.close.iloc[-1]
    s.append(f'<rect x="{pg + 1}" y="{_n(y(son) - 6)}" width="{sag - 2}" height="12" rx="2" fill="#0F172A"/>'
             f'<text x="{pg + 4}" y="{_n(y(son) + 3)}" {_F} font-weight="700" fill="#fff">{b.sayi(son)}</text>')
    s += _tarih_ekseni(d.index, x, yuk - 5)
    return _svg(g, yuk, s, "Mum grafiği")


def cizgi_grafigi(seriler: list[tuple[str, pd.Series, str, bool]], bicim, g: float = 690, yuk: float = 190, taban: float | None = None,
                  dolgu: bool = False) -> str:
    """seriler: (ad, seri, renk, kesikli). Uçtaki değer çizginin yanında yazılır."""
    seriler = [(a, s.dropna(), r, k) for a, s, r, k in seriler if s is not None and len(s.dropna()) > 1]
    if not seriler:
        return ""
    # Çok uzun seriler ekranda fark yaratmadan seyreltilir; son nokta korunur.
    seriler = [(a, s if len(s) <= 700 else s.iloc[sorted({*range(0, len(s), len(s) // 600), len(s) - 1})], r, k) for a, s, r, k in seriler]
    t0, t1 = min(s.index[0] for _, s, _, _ in seriler), max(s.index[-1] for _, s, _, _ in seriler)
    sure = (t1 - t0).total_seconds() or 1
    enaz, encok = min(s.min() for _, s, _, _ in seriler), max(s.max() for _, s, _, _ in seriler)
    if taban is not None:
        enaz, encok = min(enaz, taban), max(encok, taban)
    pay = (encok - enaz) * 0.05 or 1
    enaz, encok = enaz - pay, encok + (0 if dolgu else pay)
    sag, ust, alt = 66, 8, 18
    pg, py = g - sag, yuk - alt

    def y(v):
        return ust + (encok - v) / (encok - enaz) * (py - ust)
    s = []
    for v in guzel_adimlar(enaz, encok, 4):
        s.append(f'<line x1="0" x2="{pg}" y1="{_n(y(v))}" y2="{_n(y(v))}" stroke="{CIZGI}" stroke-width=".6"/>'
                 f'<text x="{pg + 4}" y="{_n(y(v) + 3)}" {_F} fill="{IKINCIL}">{bicim(v)}</text>')
    if taban is not None:
        s.append(f'<line x1="0" x2="{pg}" y1="{_n(y(taban))}" y2="{_n(y(taban))}" stroke="{IKINCIL}" stroke-width=".8"/>')
    for _, seri, renk, kesik in seriler:
        xs = [(t - t0).total_seconds() / sure * pg for t in seri.index]
        yol = _yol(xs, [y(v) for v in seri])
        if dolgu:
            s.append(f'<path d="{yol}L{_n(xs[-1])} {_n(y(taban or 0))}L{_n(xs[0])} {_n(y(taban or 0))}Z" fill="{renk}" fill-opacity=".15"/>')
        s.append(f'<path d="{yol}" fill="none" stroke="{renk}" stroke-width="1.5" stroke-linejoin="round"'
                 + (' stroke-dasharray="4 3"' if kesik else "") + "/>")
    idx = pd.date_range(t0, t1, periods=7)
    s += _tarih_ekseni(idx, lambda i: i / 6 * pg, yuk - 5)
    return _svg(g, yuk, s, " ve ".join(a for a, *_ in seriler) + " grafiği")


def sutun_grafigi(etiketler: list[str], degerler: list[float | None], birim: str, renk: str = MARKA, g: float = 330, yuk: float = 110) -> str:
    v = [k for k in degerler if k is not None]
    if not v:
        return ""
    ust, alt = max(*v, 0), min(*v, 0)
    aralik = (ust - alt) or 1
    ic, adim = yuk - 32, g / len(degerler)

    def y(k):
        return 14 + (ust - k) / aralik * ic
    s = [f'<line x1="0" x2="{g}" y1="{_n(y(0))}" y2="{_n(y(0))}" stroke="{IKINCIL}" stroke-width=".8"/>']
    for i, (e, k) in enumerate(zip(etiketler, degerler, strict=True)):
        x = i * adim + adim * 0.2
        if k is not None:
            s.append(f'<rect x="{_n(x)}" y="{_n(min(y(k), y(0)))}" width="{_n(adim * .6)}" height="{_n(abs(y(k) - y(0)))}" rx="1.5" '
                     f'fill="{renk if k >= 0 else KIRMIZI}"/>')
        s.append(f'<text x="{_n(x + adim * .3)}" y="{_n((min(y(k), y(0)) if k is not None else y(0)) - 3)}" {_F} text-anchor="middle" '
                 f'fill="#0F172A">{b.buyuk_para(k, birim)}</text>'
                 f'<text x="{_n(x + adim * .3)}" y="{yuk - 3}" {_F} text-anchor="middle" fill="{IKINCIL}">{escape(e)}</text>')
    return _svg(g, yuk, s, "Yıllık sütun grafiği")


DAGILIM_RENK = ["#1E3A8A", "#0284C7", "#0F766E", "#B45309", "#7C3AED", "#BE185D", "#475569", "#65A30D"]


def dagilim_seridi(parcalar: list[tuple[str, float]], g: float = 690) -> str:
    """Tek yatay şerit; %6'dan küçük dilimlerin adı yalnız alttaki listede geçer."""
    s, x = [], 0.0
    for i, (ad, oran) in enumerate(parcalar):
        w = oran * g
        s.append(f'<rect x="{_n(x)}" y="0" width="{_n(max(0, w - 1.5))}" height="24" rx="2" fill="{DAGILIM_RENK[i % len(DAGILIM_RENK)]}"/>')
        if oran > 0.1:
            s.append(f'<text x="{_n(x + 6)}" y="15" font-family="Inter" font-size="9" font-weight="600" fill="#fff">'
                     f'{escape(ad[:int(w / 7)])}</text>')
        x += w
    return _svg(g, 24, s, "Dağılım")
