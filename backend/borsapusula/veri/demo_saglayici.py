"""Çevrimdışı deneme verisi.

Bu fiyatlar GERÇEK DEĞİLDİR. İnternet olmadan geliştirme ve otomatik testler içindir;
arayüzde ve PDF'te her zaman belirgin bir "DEMO VERİ" uyarısıyla gösterilir.
"""

import hashlib
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from ..hatalar import VeriBulunamadi
from ..semboller import EVREN, coz
from .arayuz import SEANS, VeriSaglayici

_BASLANGIC = {"THYAO.IS": 40.0, "AAPL": 95.0, "XU100.IS": 1500.0, "XU030.IS": 1700.0, "SPY": 330.0,
              "QQQ": 270.0, "USDTRY=X": 8.0}


def _tohum(*parca) -> np.random.Generator:
    return np.random.default_rng(int.from_bytes(hashlib.sha256("|".join(map(str, parca)).encode()).digest()[:8], "big"))


class DemoSaglayici(VeriSaglayici):
    ad = "Demo (gerçek olmayan veri)"
    gecikme = "Demo"
    demo = True

    def __init__(self, bitis: datetime | None = None):
        self.bitis = bitis

    def _gunler(self, piyasa: str) -> pd.DatetimeIndex:
        tz, _, kapanis = SEANS[piyasa]
        an = self.bitis or datetime.now(tz)
        an = an.astimezone(tz)
        son = an.date() if an.time() >= kapanis else an.date() - timedelta(days=1)
        return pd.bdate_range("2017-01-02", son, tz="UTC")

    def _gunluk(self, kod: str) -> pd.DataFrame:
        if kod not in EVREN:
            raise VeriBulunamadi(f"{kod.removesuffix('.IS')} demo veri kümesinde yok.")
        s = coz(kod)
        gun = self._gunler(s.piyasa)
        n = len(gun)
        pazar = _tohum("pazar", s.piyasa).normal(0, 1, 6000)[:n]
        r = _tohum(kod)
        if s.tur == "kur":
            getiri = 0.0008 + 0.004 * r.normal(0, 1, 6000)[:n]
        else:
            egim, oynak = (0.0007, 0.016) if s.piyasa == "BIST" else (0.0005, 0.010)
            beta = 1.0 if s.tur != "hisse" else r.uniform(0.6, 1.4)
            ozgul = 0.0005 if s.tur != "hisse" else r.uniform(0.007, 0.014)
            faz = r.uniform(0, 6.28)
            dalga = 0.0012 * np.sin(np.arange(n) / 90 + faz)
            getiri = egim + r.normal(0, 0.0003) + dalga + beta * oynak * pazar + ozgul * r.normal(0, 1, 6000)[:n]
        c = _BASLANGIC.get(kod, float(r.uniform(15, 220))) * np.exp(np.cumsum(getiri))
        r2 = _tohum(kod, "ohlc")
        bos, ust, alt, hac = (r2.normal(0, 1, 6000)[:n] for _ in range(4))
        o = np.r_[c[0], c[:-1]] * (1 + 0.003 * bos)
        h = np.maximum(o, c) * (1 + 0.006 * np.abs(ust))
        low = np.minimum(o, c) * (1 - 0.006 * np.abs(alt))
        v = np.round(np.exp(16 + 0.35 * hac + 18 * np.abs(getiri))) if s.tur != "kur" else np.zeros(n)
        return pd.DataFrame({"open": o, "high": h, "low": low, "close": c, "volume": v, "bolunme": 0.0}, index=gun)

    def mumlar(self, kod: str, aralik: str) -> pd.DataFrame:
        g = self._gunluk(kod)
        if aralik == "1D":
            return g
        s = coz(kod)
        tz, acilis, kapanis = SEANS[s.piyasa]
        dk = 15 if aralik == "15m" else 60
        g = g.iloc[-(40 if dk == 15 else 480):]
        toplam = (kapanis.hour * 60 + kapanis.minute) - (acilis.hour * 60 + acilis.minute)
        adet = -(-toplam // dk)
        parca = []
        for gun, m in g.iterrows():
            r = _tohum(kod, aralik, gun.date())
            yol = np.r_[0, np.cumsum(r.normal(0, 1, adet))]
            yol = yol - np.linspace(0, yol[-1], adet + 1)  # köprü: açılıştan kapanışa
            taban = np.linspace(m.open, m.close, adet + 1)
            fiyat = np.clip(taban + yol * (m.high - m.low) / max(adet, 1) ** 0.5 / 2, m.low, m.high)
            bas = pd.Timestamp(datetime.combine(gun.date(), acilis, tz)).tz_convert("UTC")
            idx = bas + pd.to_timedelta(np.arange(adet) * dk, unit="min")
            o, c = fiyat[:-1], fiyat[1:]
            parca.append(pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c,
                                       "volume": np.round(m.volume / adet), "bolunme": 0.0}, index=idx))
        return pd.concat(parca)

    def temel(self, kod: str) -> dict:
        s = coz(kod)
        if s.tur != "hisse":
            return {"fiyat_pb": s.para_birimi}
        son = float(self._gunluk(kod)["close"].iloc[-1])
        r = _tohum(kod, "temel")
        hisse = float(r.uniform(5e8, 5e9))
        pd_ = son * hisse
        net_kar = pd_ / r.uniform(6, 32)
        ciro = net_kar / r.uniform(0.06, 0.25)
        favok = net_kar * r.uniform(1.4, 2.2)
        ozk = pd_ / r.uniform(0.9, 7)
        borc = favok * r.uniform(0.3, 3.5)
        b = float(r.uniform(-0.05, 0.4))
        banka = s.sektor == "Bankacılık"
        yil = (self.bitis or datetime.now()).year
        return {
            "unvan": s.ad, "fiyat_pb": s.para_birimi, "finansal_pb": s.para_birimi, "piyasa_degeri": pd_,
            "hisse_sayisi": hisse, "net_kar": net_kar, "ciro": ciro, "favok": None if banka else favok,
            "hisse_defter_degeri": ozk / hisse, "toplam_borc": None if banka else borc,
            "nakit": None if banka else borc * r.uniform(0.1, 0.9), "brut_marj": None if banka else r.uniform(0.2, 0.5),
            "favok_marji": None if banka else favok / ciro, "net_marj": net_kar / ciro, "roe": net_kar / ozk,
            "roa": net_kar / (ozk + borc), "cari_oran": None if banka else r.uniform(0.7, 2.2),
            "borc_ozkaynak_yuzde": None if banka else borc / ozk * 100, "ciro_buyume": b,
            "kar_buyume": b + r.uniform(-0.2, 0.2), "peg": None,
            "yillik": [{"donem": f"{yil - k}-12-31", "ciro": ciro * 0.85**k, "net_kar": net_kar * 0.82**k}
                       for k in range(4, 0, -1)],
            "temettuler": [{"tarih": f"{yil - k}-06-15", "tutar": round(son * 0.02 * 0.85**k, 2)} for k in range(4, -1, -1)
                           if datetime(yil - k, 6, 15) < (self.bitis or datetime.now()).replace(tzinfo=None)],
            "bilanco_tarihleri": [(self._gunler(s.piyasa)[-1] + timedelta(days=35)).date().isoformat()],
            "temettu_tarihi": None,
        }
