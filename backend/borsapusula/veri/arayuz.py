"""Veri sözleşmesi: bütün piyasa verisi bu arayüzden geçer."""

from abc import ABC, abstractmethod
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

SUTUNLAR = ["open", "high", "low", "close", "volume"]
ZAMAN_DILIMLERI = ("15m", "1h", "4h", "1D", "1W", "1M")

# piyasa -> (saat dilimi, açılış, kapanış)
SEANS = {
    "BIST": (ZoneInfo("Europe/Istanbul"), time(10, 0), time(18, 0)),
    "ABD": (ZoneInfo("America/New_York"), time(9, 30), time(16, 0)),
}


class VeriSaglayici(ABC):
    """Yeni bir kaynak eklemek için bu sınıfı uygulayıp `servis.SAGLAYICILAR`a kaydedin."""

    ad: str = ""
    gecikme: str = ""
    demo: bool = False

    @abstractmethod
    def mumlar(self, kod: str, aralik: str) -> pd.DataFrame:
        """`15m`, `1h` veya `1D` mumları döndürür.

        Dizin UTC zaman damgası (mum başlangıcı), sütunlar SUTUNLAR + `bolunme`.
        Fiyatlar temettü ve bölünmeye göre düzeltilmiş olmalıdır.
        """

    @abstractmethod
    def temel(self, kod: str) -> dict:
        """Ham finansal alanları döndürür; bilinmeyen alan sözlükte bulunmaz veya None olur."""


def seans_grupla(df: pd.DataFrame, piyasa: str, saat: int = 4) -> pd.DataFrame:
    """Saatlik mumları seans açılışına hizalı 4 saatlik mumlara çevirir."""
    if df.empty:
        return df
    tz, acilis, _ = SEANS[piyasa]
    yerel = df.index.tz_convert(tz)
    dakika = yerel.hour * 60 + yerel.minute - (acilis.hour * 60 + acilis.minute)
    dilim = (dakika // (saat * 60)).where(dakika >= 0, 0)
    anahtar = [yerel.strftime("%Y%m%d"), dilim]
    g = df.assign(_t=df.index).groupby(anahtar, sort=False)
    sonuc = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                  close=("close", "last"), volume=("volume", "sum"), _t=("_t", "first"))
    return sonuc.set_index("_t").rename_axis(None)


def donem_grupla(df: pd.DataFrame, dilim: str) -> pd.DataFrame:
    """Günlük mumları haftalık/aylık mumlara çevirir; dizin dönemin ilk işlem günüdür."""
    if df.empty:
        return df
    donem = df.index.tz_localize(None).to_period("W-SUN" if dilim == "1W" else "M")
    g = df.assign(_t=df.index).groupby(donem)
    sonuc = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                  close=("close", "last"), volume=("volume", "sum"), _t=("_t", "first"))
    return sonuc.set_index("_t").rename_axis(None)


def mum_kapanisi(baslangic: pd.Timestamp, dilim: str, piyasa: str) -> datetime:
    tz, _, kapanis = SEANS[piyasa]
    if dilim in ("1D", "1W", "1M"):
        # Günlük mumlar takvim gününü UTC gece yarısı olarak taşır.
        gun = baslangic.date()
        if dilim == "1W":
            gun += timedelta(days=4 - gun.weekday() if gun.weekday() < 5 else 0)
        elif dilim == "1M":
            son = (baslangic.tz_localize(None).to_period("M").end_time).date()
            while son.weekday() > 4:
                son -= timedelta(days=1)
            gun = son
        return datetime.combine(gun, kapanis, tz)
    yerel = baslangic.tz_convert(tz)
    sure = {"15m": 15, "1h": 60, "4h": 240}[dilim]
    seans_sonu = datetime.combine(yerel.date(), kapanis, tz)
    bitis = yerel.to_pydatetime() + timedelta(minutes=sure)
    return min(bitis, seans_sonu) if yerel < seans_sonu else bitis


def kapanmis(df: pd.DataFrame, dilim: str, piyasa: str, simdi: datetime) -> pd.DataFrame:
    """Henüz kapanmamış son mumu atar. Sinyaller yalnız kapanmış mumdan üretilir.

    Kaynak 15 dakika gecikmeli olduğu için kapanıştan sonra 20 dakika beklenir.
    """
    if df.empty:
        return df
    if simdi < mum_kapanisi(df.index[-1], dilim, piyasa) + timedelta(minutes=20):
        return df.iloc[:-1]
    return df
