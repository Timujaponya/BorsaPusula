"""Uygulamanın geri kalanının kullandığı tek veri kapısı."""

import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import pandas as pd

from ..ayarlar import ayarlar
from ..bicim import TRT
from ..hatalar import PusulaHatasi
from ..semboller import Sembol, coz
from . import onbellek
from .arayuz import ZAMAN_DILIMLERI, VeriSaglayici, donem_grupla, kapanmis, seans_grupla
from .demo_saglayici import DemoSaglayici
from .yfinance_saglayici import YFinanceSaglayici

# Canlı/ücretli kaynak eklemek: sınıfı burada kaydedin, .env'de VERI_SAGLAYICI'yı değiştirin.
SAGLAYICILAR: dict[str, Callable[[], VeriSaglayici]] = {
    "yfinance": YFinanceSaglayici,
    "demo": DemoSaglayici,
}
_TTL = {"15m": 300, "1h": 900, "1D": 900}


@dataclass
class Seri:
    sembol: Sembol
    dilim: str
    para_birimi: str
    df: pd.DataFrame
    alindi: datetime
    bayat: bool = False


class VeriServisi:
    def __init__(self, saglayici: VeriSaglayici):
        self.saglayici = saglayici
        self._on = type(saglayici).__name__

    def seri(self, sembol: Sembol | str, dilim: str = "1D") -> Seri:
        s = coz(sembol) if isinstance(sembol, str) else sembol
        if dilim not in ZAMAN_DILIMLERI:
            raise PusulaHatasi(f"Geçersiz zaman dilimi. Seçenekler: {', '.join(ZAMAN_DILIMLERI)}.")
        temel = {"4h": "1h", "1W": "1D", "1M": "1D"}.get(dilim, dilim)
        df, an, bayat = onbellek.getir(f"{self._on}:mum:{s.kod}:{temel}", _TTL[temel],
                                       lambda: self.saglayici.mumlar(s.kod, temel))
        if dilim == "4h":
            df = seans_grupla(df, s.piyasa)
        elif dilim in ("1W", "1M"):
            df = donem_grupla(df, dilim)
        return Seri(s, dilim, s.para_birimi, df, datetime.fromtimestamp(an, TRT), bayat)

    def kapanmis_seri(self, sembol: Sembol | str, dilim: str = "1D", simdi: datetime | None = None) -> Seri:
        seri = self.seri(sembol, dilim)
        seri.df = kapanmis(seri.df, dilim, seri.sembol.piyasa, simdi or datetime.now(TRT))
        return seri

    def temel(self, sembol: Sembol) -> dict:
        deger, _, _ = onbellek.getir(f"{self._on}:temel:{sembol.kod}", 12 * 3600,
                                     lambda: self.saglayici.temel(sembol.kod))
        return deger

    def kur_serisi(self) -> pd.Series:
        """Günlük USD/TRY kapanışı."""
        return self.seri("USDTRY=X", "1D").df["close"]

    def kur(self, tarih: str | None = None) -> float | None:
        """1 USD kaç TRY; tarih verilirse o gün veya önceki en yakın iş günü."""
        k = self.kur_serisi()
        if tarih:
            k = k[k.index <= pd.Timestamp(tarih, tz="UTC")]
        return float(k.iloc[-1]) if len(k) else None

    def cevrilmis(self, seri: Seri, hedef: str) -> Seri:
        """OHLC değerlerini günün kuruyla diğer para birimine çevirir."""
        if seri.para_birimi == hedef:
            return seri
        gun = pd.DatetimeIndex(seri.df.index).normalize()
        kur = self.kur_serisi()
        kur = kur[~kur.index.duplicated(keep="last")].reindex(gun.unique().union(kur.index)).ffill().reindex(gun)
        carpim = kur.to_numpy() if hedef == "TRY" else 1 / kur.to_numpy()
        df = seri.df.copy()
        for c in ("open", "high", "low", "close"):
            df[c] = df[c].to_numpy() * carpim
        return Seri(seri.sembol, seri.dilim, hedef, df.dropna(subset=["close"]), seri.alindi, seri.bayat)


_servis: VeriServisi | None = None
_kilit = threading.Lock()


def servis() -> VeriServisi:
    global _servis
    with _kilit:
        if _servis is None:
            ad = ayarlar().veri_saglayici
            if ad not in SAGLAYICILAR:
                raise PusulaHatasi(f"Bilinmeyen veri sağlayıcı: {ad}. Seçenekler: {', '.join(SAGLAYICILAR)}.")
            _servis = VeriServisi(SAGLAYICILAR[ad]())
        return _servis


def servis_ayarla(yeni: VeriServisi | None) -> None:
    """Testlerde sağlayıcıyı değiştirmek için."""
    global _servis
    _servis = yeni
