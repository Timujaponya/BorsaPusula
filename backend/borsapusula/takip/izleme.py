"""İzleme listesi ve küçük tercih deposu."""

import json

from .. import bicim as b
from ..hatalar import PusulaHatasi
from ..semboller import coz
from ..vt import baglan


def liste() -> list[str]:
    with baglan() as c:
        return [r["sembol"] for r in c.execute("SELECT sembol FROM izleme ORDER BY eklendi, sembol")]


def ekle(sembol: str) -> str:
    s = coz(sembol)
    if s.tur in ("kur", "endeks"):
        raise PusulaHatasi("İzleme listesine yalnız hisse veya ETF eklenebilir.")
    with baglan() as c:
        c.execute("INSERT OR IGNORE INTO izleme VALUES(?,?)", (s.kod, b.simdi().isoformat()))
    return s.kod


def cikar(sembol: str) -> None:
    with baglan() as c:
        c.execute("DELETE FROM izleme WHERE sembol=?", (coz(sembol).kod,))


def tercih(anahtar: str, varsayilan):
    with baglan() as c:
        r = c.execute("SELECT deger FROM tercihler WHERE anahtar=?", (anahtar,)).fetchone()
    return json.loads(r["deger"]) if r else varsayilan


def tercih_yaz(anahtar: str, deger) -> None:
    with baglan() as c:
        c.execute("INSERT OR REPLACE INTO tercihler VALUES(?,?)", (anahtar, json.dumps(deger, ensure_ascii=False)))
