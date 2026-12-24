"""SQLite üzerinde TTL önbellek. Kaynak çökerse süresi dolmuş kayıt 'bayat' olarak döner."""

import gzip
import json
import logging
import threading
import time
from collections import defaultdict
from collections.abc import Callable
from io import StringIO

import pandas as pd

from ..bicim import temizle
from ..hatalar import VeriBulunamadi
from ..vt import baglan

log = logging.getLogger(__name__)
_kilitler: dict[str, threading.Lock] = defaultdict(threading.Lock)


def _paketle(deger) -> bytes:
    if isinstance(deger, pd.DataFrame):
        ham = {"t": "df", "v": deger.to_json(orient="split", date_unit="ms", double_precision=10)}
    else:
        ham = {"t": "json", "v": temizle(deger)}
    return gzip.compress(json.dumps(ham).encode())


def _ac(blob: bytes):
    ham = json.loads(gzip.decompress(blob))
    if ham["t"] == "df":
        df = pd.read_json(StringIO(ham["v"]), orient="split", convert_dates=False, dtype=False)
        df.index = pd.to_datetime(df.index, unit="ms", utc=True)
        return df.astype(float)
    return ham["v"]


def getir(anahtar: str, ttl: float, uret: Callable[[], object]) -> tuple[object, float, bool]:
    """(değer, yazılma zamanı, bayat mı) döndürür. Aynı anahtar için tek istek yapılır."""
    with _kilitler[anahtar]:
        with baglan() as b:
            satir = b.execute("SELECT deger, yazildi FROM onbellek WHERE anahtar=?", (anahtar,)).fetchone()
        if satir and time.time() - satir["yazildi"] < ttl:
            return _ac(satir["deger"]), satir["yazildi"], False
        try:
            deger = uret()
        except VeriBulunamadi:
            raise
        except Exception as e:
            if satir:
                log.warning("%s yenilenemedi, eski kayıt kullanılıyor: %s", anahtar, e)
                return _ac(satir["deger"]), satir["yazildi"], True
            raise
        an = time.time()
        with baglan() as b:
            b.execute("INSERT OR REPLACE INTO onbellek VALUES(?,?,?)", (anahtar, _paketle(deger), an))
        return deger, an, False


def temizlik(gun: int = 30) -> int:
    with baglan() as b:
        return b.execute("DELETE FROM onbellek WHERE yazildi < ?", (time.time() - gun * 86400,)).rowcount
