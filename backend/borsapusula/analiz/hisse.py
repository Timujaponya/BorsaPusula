"""Bir hissenin bütün analizini tek, JSON'a çevrilebilir sözlükte toplar.

Web arayüzü, PDF, tarayıcı, alarmlar ve yapay zeka aynı çıktıyı kullanır;
bu yüzden her yerde aynı sayılar görünür.
"""

import logging
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .. import bicim as b
from ..ayarlar import YASAL_UYARI, ayarlar
from ..haber import toplayici
from ..hatalar import PusulaHatasi, VeriBulunamadi
from ..semboller import EVREN, Sembol, coz, karsilastirma_endeksi, rakipler
from ..veri.servis import servis
from . import backtest, karar, risk, seviyeler, sinyal, temel

log = logging.getLogger(__name__)
_bellek: dict[str, tuple[float, dict]] = {}
_kilit: dict[str, threading.Lock] = defaultdict(threading.Lock)
BELLEK_SN = 300


def bellek_temizle() -> None:
    _bellek.clear()


def hisse_analizi(kod: str | Sembol, taze: bool = False) -> dict:
    s = coz(kod) if isinstance(kod, str) else kod
    if s.tur in ("kur", "endeks"):
        raise PusulaHatasi("Bu ekran hisseler ve ETF'ler içindir; endeks ve kur grafiği ana panelde yer alır.")
    with _kilit[s.kod]:
        kayit = _bellek.get(s.kod)
        if kayit and not taze and time.monotonic() - kayit[0] < BELLEK_SN:
            return kayit[1]
        sonuc = b.temizle(_hesapla(s))
        _bellek[s.kod] = (time.monotonic(), sonuc)
        return sonuc


def _dene(fn, *a):
    """İkincil veri alınamazsa analiz durmaz; eksik alan `—` görünür."""
    try:
        return fn(*a)
    except Exception as e:
        log.warning("İkincil veri alınamadı: %s", e)
        return None


def _hesapla(s: Sembol) -> dict:
    v = servis()
    endeks = karsilastirma_endeksi(s)
    # Günlük veri zorunludur; alınamazsa kullanıcıya açık hata döner.
    ham = v.seri(s, "1D")
    if len(ham.df) < 2:
        raise VeriBulunamadi(f"{s.kisa} için yeterli fiyat geçmişi yok.")
    gun = v.kapanmis_seri(s, "1D")
    with ThreadPoolExecutor(6) as h:
        f_1s = h.submit(_dene, v.kapanmis_seri, s, "1h")
        f_end = h.submit(_dene, v.kapanmis_seri, endeks, "1D")
        f_kur = h.submit(_dene, v.kur_serisi)
        f_temel = h.submit(_dene, v.temel, s)
        f_haber = h.submit(_dene, toplayici.hisse_haberleri, s, gun.df)
        saatlik, end, kur, ham_temel, haber = (x.result() for x in (f_1s, f_end, f_kur, f_temel, f_haber))
    haber = haber or {"haberler": [], "puan": None, "skor": None, "etiket": None, "olumsuz_resmi": False, "elenen": 0,
                      "kapsam_basi": None, "habersiz_hareketler": [], "kaynaklar": [], "guncellendi": None}
    dort = _dene(v.kapanmis_seri, s, "4h") if saatlik else None
    hafta = v.kapanmis_seri(s, "1W")

    son = ham.df.iloc[-1]
    fiyat, onceki = float(son.close), float(ham.df.close.iloc[-2])
    kur_son = float(kur.iloc[-1]) if kur is not None and len(kur) else None

    bos = pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    dfler = {"1h": saatlik.df if saatlik else bos, "4h": dort.df if dort else bos, "1D": gun.df, "1W": hafta.df}
    matris = {d: sinyal.dilim_sinyali(df, d) for d, df in dfler.items()}
    kons = sinyal.konsensus(matris)

    sd = seviyeler.destek_direnc(gun.df)
    plan = seviyeler.islem_plani(gun.df, sd)
    piv = {}
    for ad, df in (("Günlük", gun.df), ("Haftalık", hafta.df)):
        if len(df):
            m = df.iloc[-1]
            piv[ad] = seviyeler.pivotlar(float(m.high), float(m.low), float(m.close))

    risksiz = ayarlar().risksiz_try if s.para_birimi == "TRY" else ayarlar().risksiz_usd
    metrik = risk.metrikler(gun.df.close, end.df.close if end else None, risksiz)
    getiriler = risk.donem_getirileri(gun.df.close)
    endeks_getiri = risk.donem_getirileri(end.df.close) if end else {}
    diger_pb = "USD" if s.para_birimi == "TRY" else "TRY"
    diger = _dene(v.cevrilmis, gun, diger_pb) if kur_son else None
    testler = backtest.toplu(gun.df, s.piyasa, s.para_birimi)

    oran = temel.oranlar(ham_temel or {}, fiyat, s.para_birimi, kur_son)
    finansal = s.sektor == "Bankacılık"
    kr = temel.karne(oran, s.piyasa, finansal) if s.tur == "hisse" else {"puan": None, "gruplar": {}, "kalemler": [], "kapsam": 0}

    birlesik = karar.birlesik({"teknik": karar.teknik_puani(matris), "temel": kr["puan"],
                               "risk": karar.risk_puani(metrik, testler), "haber": haber["puan"]}, haber["olumsuz_resmi"])
    maddeler = karar.arti_eksi(matris=matris, gunluk=gun.df, getiriler=getiriler, endeks_getiri=endeks_getiri, risk=metrik,
                               testler=testler, karne=kr, oran=oran, haber=haber, plan=plan, endeks_ad=endeks.ad)
    gt = ham_temel or {}
    ad = s.ad if s.ad != s.kisa else gt.get("unvan") or s.ad
    return {
        "sembol": s.kod, "kisa": s.kisa, "ad": ad, "piyasa": s.piyasa, "sektor": s.sektor, "tur": s.tur, "para_birimi": s.para_birimi,
        "fiyat": fiyat, "degisim": fiyat / onceki - 1, "degisim_tutar": fiyat - onceki,
        "fiyat_diger": {"para_birimi": diger_pb, "fiyat": (fiyat * kur_son if diger_pb == "TRY" else fiyat / kur_son) if kur_son else None},
        "kur": kur_son, "gun": ham.df.index[-1].date().isoformat(), "sinyal_gunu": gun.df.index[-1].date().isoformat(),
        "hacim": float(son.volume),
        "veri": {"kaynak": v.saglayici.ad, "gecikme": v.saglayici.gecikme, "demo": v.saglayici.demo, "bayat": ham.bayat,
                 "alindi": ham.alindi.isoformat()},
        "karar": birlesik, **maddeler,
        "sinyaller": {"matris": matris, "puan": kons, "etiket": sinyal.genel_etiket(kons)},
        "pivotlar": piv, "destek_direnc": sd, "plan": plan,
        "performans": {"getiriler": getiriler, "endeks_ad": endeks.ad, "endeks_getiriler": endeks_getiri,
                       "diger_para_birimi": diger_pb, "diger_getiriler": risk.donem_getirileri(diger.df.close) if diger else {},
                       "isi_haritasi": risk.aylik_isi_haritasi(gun.df.close), "metrikler": metrik},
        "backtestler": testler,
        "temel": {"oranlar": oran, "karne": kr, "yillik": gt.get("yillik") or [], "temettuler": (gt.get("temettuler") or [])[-8:],
                  "bilanco_tarihleri": gt.get("bilanco_tarihleri") or [], "temettu_tarihi": gt.get("temettu_tarihi"),
                  "finansal_mi": finansal},
        "haber": haber, "yasal_uyari": YASAL_UYARI, "hesaplandi": b.simdi().isoformat(),
    }


def rakip_tablosu(kod: str) -> list[dict]:
    """Hisse ve aynı sektördeki en çok beş rakibi: çarpanlar ve getiriler."""
    s = coz(kod)
    v = servis()

    def satir(x: Sembol) -> dict:
        t, seri = _dene(v.temel, x), _dene(v.kapanmis_seri, x, "1D")
        fiyat = float(seri.df.close.iloc[-1]) if seri and len(seri.df) else None
        o = temel.oranlar(t or {}, fiyat, x.para_birimi, _dene(v.kur))
        g = risk.donem_getirileri(seri.df.close) if seri else {}
        k = temel.karne(o, x.piyasa, x.sektor == "Bankacılık")
        return {"kod": x.kod, "kisa": x.kisa, "ad": x.ad, "secili": x.kod == s.kod, "para_birimi": x.para_birimi, "fiyat": fiyat,
                **{a: o[a] for a in ("piyasa_degeri", "fk", "pddd", "fd_favok", "roe", "net_marj", "net_borc_favok")},
                "karne": k["puan"], "getiri_1y": g.get("1Y")}
    with ThreadPoolExecutor(3) as h:
        return b.temizle(list(h.map(satir, [s, *rakipler(s)])))


def grafik_verisi(kod: str, dilim: str, para: str | None = None, sinir: int = 1500) -> dict:
    """Mumlar ve üst üste çizilecek göstergeler. Zaman, Lightweight Charts için UNIX saniyesidir."""
    from . import indikatorler as i
    s = coz(kod)
    v = servis()
    seri = v.seri(s, dilim)
    if para and para != seri.para_birimi:
        if para not in ("TRY", "USD"):
            raise PusulaHatasi("Para birimi TRY veya USD olmalıdır.")
        seri = v.cevrilmis(seri, para)
    df = seri.df
    st, bb, m, ic = i.supertrend(df), i.bollinger(df.close), i.macd(df.close), i.ichimoku(df)
    sr, ax = i.stoch_rsi(df.close), i.adx(df)
    cizgiler = {**{f"ema{n}": i.ema(df.close, n) for n in (10, 20, 50, 100, 200)},
                **{f"sma{n}": i.sma(df.close, n) for n in (10, 20, 50, 100, 200)},
                "hull": i.hull(df.close), "vwap": i.vwap(df, dilim in ("15m", "1h", "4h")),
                "bb_ust": bb.ust, "bb_orta": bb.orta, "bb_alt": bb.alt, "supertrend": st.cizgi, "supertrend_yon": st.yon,
                "tenkan": ic.tenkan, "kijun": ic.kijun, "span_a": ic.span_a, "span_b": ic.span_b,
                "rsi": i.rsi(df.close), "macd": m.macd, "macd_sinyal": m.sinyal, "macd_hist": m["hist"],
                "stoch_k": sr.k, "stoch_d": sr.d, "adx": ax.adx, "cci": i.cci(df), "williams": i.williams_r(df),
                "atr": i.atr(df), "obv": i.obv(df)}
    d = df.iloc[-sinir:]
    kaydir = 0
    if dilim in ("15m", "1h", "4h"):
        # Kütüphane UTC çizer; eksende borsanın yerel saati görünsün diye kaydırılır.
        from ..veri.arayuz import SEANS
        kaydir = d.index.tz_convert(SEANS[s.piyasa][0]).map(lambda t: int(t.utcoffset().total_seconds())).to_numpy()
    zaman = (d.index.tz_localize(None).astype("datetime64[s]").astype("int64").to_numpy() + kaydir).tolist()
    yuv = 6
    return b.temizle({
        "sembol": s.kod, "dilim": dilim, "para_birimi": seri.para_birimi, "bayat": seri.bayat, "zaman": zaman,
        **{c: [round(x, yuv) for x in d[c].tolist()] for c in ("open", "high", "low", "close", "volume")},
        "cizgiler": {k: [round(x, yuv) if x == x else None for x in c.iloc[-sinir:].tolist()] for k, c in cizgiler.items()},
    })


def piyasa_seridi() -> list[dict]:
    v = servis()

    def satir(kod):
        s = EVREN[kod]
        try:
            seri = v.seri(s, "1D")
            c = seri.df.close
            return {"kod": kod, "kisa": s.kisa, "ad": s.ad, "deger": float(c.iloc[-1]), "degisim": float(c.iloc[-1] / c.iloc[-2] - 1),
                    "gun": c.index[-1].date().isoformat(), "bayat": seri.bayat, "mini": [float(x) for x in c.iloc[-30:]], "tur": s.tur}
        except Exception as e:
            log.warning("Şerit verisi alınamadı (%s): %s", kod, e)
            return {"kod": kod, "kisa": s.kisa, "ad": s.ad, "deger": None, "degisim": None, "gun": None, "bayat": True, "mini": [],
                    "tur": s.tur}
    with ThreadPoolExecutor(5) as h:
        return b.temizle(list(h.map(satir, ["XU100.IS", "XU030.IS", "SPY", "QQQ", "USDTRY=X"])))
