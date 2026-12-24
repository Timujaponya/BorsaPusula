"""Türkçe finansal biçimlendirme. Eksik değer her zaman `—` olarak yazılır."""

import math
from datetime import date, datetime
from zoneinfo import ZoneInfo

YOK = "—"
TRT = ZoneInfo("Europe/Istanbul")


def gecerli(x) -> bool:
    if x is None or isinstance(x, (str, bool)):
        return False
    try:
        return math.isfinite(x)
    except TypeError:
        return False


def sayi(x, ondalik: int = 2) -> str:
    if not gecerli(x):
        return YOK
    s = f"{x:,.{ondalik}f}"
    if float(s.replace(",", "")) == 0:
        s = s.lstrip("-")
    return s.replace(",", "\0").replace(".", ",").replace("\0", ".")


def _para(govde: str, birim: str) -> str:
    if birim == "USD":
        return "-$" + govde[1:] if govde.startswith("-") else "$" + govde
    if birim == "TRY":
        return govde + " ₺"
    return f"{govde} {birim}"


def para(x, birim: str, ondalik: int = 2) -> str:
    return _para(sayi(x, ondalik), birim) if gecerli(x) else YOK


def buyuk_para(x, birim: str) -> str:
    if not gecerli(x):
        return YOK
    for esik, ek in ((1e12, "Tr"), (1e9, "Mr"), (1e6, "Mn")):
        if abs(x) >= esik:
            basamak = 2 if ek == "Tr" else 1
            govde = f"{sayi(x / esik, basamak)} {ek}"
            return _para(govde, birim)
    return para(x, birim, 0)


def buyuk_sayi(x) -> str:
    if not gecerli(x):
        return YOK
    for esik, ek in ((1e12, "Tr"), (1e9, "Mr"), (1e6, "Mn")):
        if abs(x) >= esik:
            return f"{sayi(x / esik, 1)} {ek}"
    return sayi(x, 0)


def yuzde(x, isaretli: bool = True, ondalik: int = 2) -> str:
    """Ondalık oranı yazar: 0.124 -> +%12,40."""
    if not gecerli(x):
        return YOK
    govde = sayi(abs(x) * 100, ondalik)
    sifir = not any(c in "123456789" for c in govde)
    if sifir:
        return "%" + govde
    if x < 0:
        return "-%" + govde
    return ("+%" if isaretli else "%") + govde


def carpan(x, ondalik: int = 1) -> str:
    return sayi(x, ondalik) + "x" if gecerli(x) else YOK


def _dt(x) -> datetime | None:
    if x is None:
        return None
    if isinstance(x, str):
        try:
            x = datetime.fromisoformat(x)
        except ValueError:
            return None
    if isinstance(x, datetime):
        return x.astimezone(TRT) if x.tzinfo else x
    return datetime(x.year, x.month, x.day) if isinstance(x, date) else None


def tarih(x) -> str:
    # Yalnız tarih içeren ISO metinlerde saat dilimi kayması olmaz.
    d = _dt(x)
    return d.strftime("%d.%m.%Y") if d else YOK


def tarih_saat(x) -> str:
    d = _dt(x)
    return d.strftime("%d.%m.%Y %H:%M") + " TRT" if d else YOK


def simdi() -> datetime:
    return datetime.now(TRT)


def temizle(o):
    """JSON öncesi NaN/sonsuz değerleri None yapar, numpy türlerini sadeleştirir."""
    if isinstance(o, dict):
        return {k: temizle(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [temizle(v) for v in o]
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        o = o.item()
    if isinstance(o, float) and not math.isfinite(o):
        return None
    if isinstance(o, (datetime, date)):
        return o.isoformat()
    return o
