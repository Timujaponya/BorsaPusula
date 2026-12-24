"""Yahoo Finance adaptörü (ücretsiz, gecikmeli)."""

import logging

import pandas as pd
import yfinance as yf

from ..hatalar import VeriBulunamadi, VeriKaynagiHatasi
from .arayuz import SUTUNLAR, VeriSaglayici

log = logging.getLogger(__name__)

_DONEM = {"15m": ("15m", "60d"), "1h": ("60m", "730d"), "1D": ("1d", "10y")}

# Yahoo alanı -> iç alan adı
_ALANLAR = {
    "longName": "unvan", "currency": "fiyat_pb", "financialCurrency": "finansal_pb",
    "marketCap": "piyasa_degeri", "sharesOutstanding": "hisse_sayisi",
    "netIncomeToCommon": "net_kar", "totalRevenue": "ciro", "ebitda": "favok",
    "bookValue": "hisse_defter_degeri", "totalDebt": "toplam_borc", "totalCash": "nakit",
    "trailingPE": "fk_ham", "priceToBook": "pddd_ham", "enterpriseToEbitda": "fd_favok_ham",
    "grossMargins": "brut_marj", "ebitdaMargins": "favok_marji", "profitMargins": "net_marj",
    "returnOnEquity": "roe", "returnOnAssets": "roa", "currentRatio": "cari_oran",
    "debtToEquity": "borc_ozkaynak_yuzde", "revenueGrowth": "ciro_buyume", "earningsGrowth": "kar_buyume",
    "trailingPegRatio": "peg",
}


class YFinanceSaglayici(VeriSaglayici):
    ad = "Yahoo Finance"
    gecikme = "15 dk gecikmeli"

    def mumlar(self, kod: str, aralik: str) -> pd.DataFrame:
        interval, period = _DONEM[aralik]
        try:
            ham = yf.Ticker(kod).history(period=period, interval=interval, auto_adjust=True, actions=True, timeout=20)
        except Exception as e:  # yfinance çok farklı hata türleri fırlatır
            log.warning("Yahoo %s %s hatası: %s", kod, aralik, e)
            raise VeriKaynagiHatasi("Fiyat kaynağına şu anda ulaşılamıyor. Lütfen biraz sonra tekrar deneyin.") from e
        if ham is None or ham.empty:
            raise VeriBulunamadi(f"{kod.removesuffix('.IS')} için fiyat verisi bulunamadı.")
        df = ham.rename(columns=str.lower)
        df["bolunme"] = df.get("stock splits", 0.0)
        df = df[[*SUTUNLAR, "bolunme"]].dropna(subset=["open", "high", "low", "close"])
        if aralik == "1D":
            df.index = pd.DatetimeIndex(df.index.tz_localize(None).normalize()).tz_localize("UTC")
        else:
            df.index = df.index.tz_convert("UTC")
        df = df[~df.index.duplicated(keep="last")].sort_index()
        return df.astype(float)

    def temel(self, kod: str) -> dict:
        t = yf.Ticker(kod)
        try:
            info = t.info or {}
        except Exception as e:
            log.warning("Yahoo temel %s hatası: %s", kod, e)
            raise VeriKaynagiHatasi("Finansal tablo kaynağına şu anda ulaşılamıyor.") from e
        sonuc = {ic: info.get(dis) for dis, ic in _ALANLAR.items()}
        if (favok := self._favok(t)) is not None and (ciro := info.get("totalRevenue")) and favok < ciro:
            sonuc |= {"favok": favok, "favok_marji": favok / ciro, "fd_favok_ham": None}
        sonuc["yillik"] = self._yillik(t)
        sonuc["temettuler"] = self._temettuler(t)
        sonuc["bilanco_tarihleri"], sonuc["temettu_tarihi"] = self._takvim(t)
        return sonuc

    @staticmethod
    def _favok(t) -> float | None:
        """Son dört çeyreğin esas faaliyet kârı + amortismanı.

        Yahoo'nun hazır FAVÖK alanı BIST şirketlerinde amortismanın bir bölümünü dışarıda bırakabiliyor.
        Dört ardışık çeyreğin tamamı yoksa None döner ve Yahoo'nun alanı kullanılır.
        """
        try:
            tablo = t.quarterly_income_stmt
            q = tablo.loc[["Operating Income", "Normalized EBITDA", "EBIT"]].T.sort_index().iloc[-4:].astype(float)
            if len(q) < 4 or q.isna().any(axis=None) or not 260 <= (q.index[-1] - q.index[0]).days <= 290:
                return None
            amortisman = q["Normalized EBITDA"] - q["EBIT"]
            return float((q["Operating Income"] + amortisman).sum()) if (amortisman >= 0).all() else None
        except Exception as e:
            log.info("Çeyreklik FAVÖK hesaplanamadı: %s", e)
            return None

    @staticmethod
    def _yillik(t) -> list[dict]:
        try:
            tablo = t.income_stmt
            satirlar = []
            for donem in sorted(tablo.columns):
                def al(*adlar, sutun=donem):
                    for ad in adlar:
                        if ad in tablo.index and pd.notna(tablo.at[ad, sutun]):
                            return float(tablo.at[ad, sutun])
                    return None
                satirlar.append({"donem": pd.Timestamp(donem).date().isoformat(), "ciro": al("Total Revenue"),
                                 "net_kar": al("Net Income Common Stockholders", "Net Income")})
            return [s for s in satirlar if s["ciro"] is not None or s["net_kar"] is not None][-5:]
        except Exception as e:
            log.info("Gelir tablosu alınamadı: %s", e)
            return []

    @staticmethod
    def _temettuler(t) -> list[dict]:
        try:
            return [{"tarih": i.date().isoformat(), "tutar": float(v)} for i, v in t.dividends.items() if v > 0]
        except Exception as e:
            log.info("Temettü alınamadı: %s", e)
            return []

    @staticmethod
    def _takvim(t) -> tuple[list[str], str | None]:
        try:
            tk = t.calendar or {}
            bilanco = [d.isoformat() for d in tk.get("Earnings Date") or []]
            temettu = tk.get("Ex-Dividend Date")
            return bilanco, temettu.isoformat() if temettu else None
        except Exception as e:
            log.info("Takvim alınamadı: %s", e)
            return [], None
