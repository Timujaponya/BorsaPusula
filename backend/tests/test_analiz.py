from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from borsapusula.analiz import karar, risk, seviyeler, sinyal, temel
from borsapusula.bicim import TRT
from borsapusula.veri.arayuz import donem_grupla, kapanmis, seans_grupla


def seri(degerler, bas="2020-01-01", f="D"):
    return pd.Series(np.array(degerler, float), pd.date_range(bas, periods=len(degerler), freq=f, tz="UTC"))


# --- Risk ---

def test_max_drawdown_ve_toparlanma():
    d = risk.en_buyuk_dusus(seri([100, 120, 90, 60, 80, 120, 130]))
    assert d["oran"] == pytest.approx(-0.5)
    assert (d["zirve"], d["dip"], d["toparlanma"]) == ("2020-01-02", "2020-01-04", "2020-01-06")
    assert (d["dusus_gun"], d["toparlanma_gun"]) == (2, 2)
    assert risk.en_buyuk_dusus(seri([100, 50, 60]))["toparlanma"] is None


def test_donem_getirileri_eksik_gecmiste_none():
    g = risk.donem_getirileri(seri(np.linspace(100, 200, 200)))
    assert g["1Y"] is None and g["5Y"] is None
    assert g["1A"] == pytest.approx(200 / seri(np.linspace(100, 200, 200)).loc["2020-06-18"].item() - 1)


def test_isi_haritasi():
    c = pd.Series([100.0, 110, 99], pd.to_datetime(["2026-01-30", "2026-02-27", "2026-03-31"], utc=True))
    s = risk.aylik_isi_haritasi(c)
    assert len(s) == 5 and s[-1]["yil"] == 2026
    assert s[-1]["aylar"][0] is None and s[-1]["aylar"][1:3] == pytest.approx([0.1, -0.1])
    assert s[-1]["toplam"] == pytest.approx(-0.01) and s[0]["toplam"] is None


def test_beta_ve_sharpe(df):
    c = df.close
    m = risk.metrikler(c, c, 0.0)
    assert m["beta"] == pytest.approx(1)
    iki = (1 + 2 * c.pct_change().fillna(0)).cumprod()
    assert risk.metrikler(iki, c, 0.0)["beta"] == pytest.approx(2)
    assert risk.metrikler(c, c, 0.4)["sharpe"] < m["sharpe"]
    assert risk.metrikler(c.iloc[:50], c, 0.0)["sharpe"] is None


# --- Mumlar ---

def test_dort_saatlik_mum_seansa_hizali():
    idx = pd.date_range("2026-12-21 10:00", periods=8, freq="h", tz="Europe/Istanbul").tz_convert("UTC")
    d = pd.DataFrame({"open": range(8), "high": range(1, 9), "low": range(8), "close": range(1, 9), "volume": 1.0}, idx)
    r = seans_grupla(d, "BIST")
    assert list(r.open) == [0, 4] and list(r.close) == [4, 8] and list(r.volume) == [4, 4]
    assert r.index[0].tz_convert("Europe/Istanbul").hour == 10


def test_kapanmamis_mum_atilir():
    idx = pd.to_datetime(["2026-12-22", "2026-12-23"], utc=True)
    d = pd.DataFrame({c: [1.0, 2.0] for c in ("open", "high", "low", "close", "volume")}, idx)
    assert len(kapanmis(d, "1D", "BIST", datetime(2026, 12, 23, 15, 0, tzinfo=TRT))) == 1
    assert len(kapanmis(d, "1D", "BIST", datetime(2026, 12, 23, 18, 30, tzinfo=TRT))) == 2
    # ABD kapanışı TRT ile gece 00:00'dır.
    assert len(kapanmis(d, "1D", "ABD", datetime(2026, 12, 23, 23, 0, tzinfo=TRT))) == 1
    h = donem_grupla(d, "1W")
    assert len(h) == 1 and len(kapanmis(h, "1W", "BIST", datetime(2026, 12, 24, 12, 0, tzinfo=TRT))) == 0
    assert len(kapanmis(h, "1W", "BIST", datetime(2026, 12, 25, 19, 0, tzinfo=TRT))) == 1


# --- Sinyal ve seviyeler ---

def test_etiket_esikleri():
    assert [sinyal.genel_etiket(x) for x in (80, 50, 10, 0, -10, -49, -50, None)] == \
        ["GÜÇLÜ AL", "GÜÇLÜ AL", "AL", "NÖTR", "SAT", "SAT", "GÜÇLÜ SAT", "VERİ YOK"]


def test_yukselen_trend_ortalamalari_al():
    c = seri(np.linspace(100, 200, 300))
    d = pd.DataFrame({"open": c - 0.1, "high": c + 1, "low": c - 1, "close": c, "volume": 1000.0})
    s = sinyal.dilim_sinyali(d, "1D")
    assert s["ortalama_ozet"]["al"] == 14 or s["ortalama_ozet"]["sat"] == 0
    assert s["puan"] > 10
    kisa = sinyal.dilim_sinyali(d.iloc[:60], "1D")
    assert next(x for x in kisa["ortalamalar"] if x["ad"] == "EMA 200")["etiket"] == "—"


def test_konsensus_eksik_dilimi_dagitir():
    m = {"1D": {"puan": 50}, "1W": {"puan": None}, "4h": {"puan": None}, "1h": {"puan": None}}
    assert sinyal.konsensus(m) == pytest.approx(50)
    assert sinyal.konsensus({"1D": {"puan": None}, "1W": {"puan": 90}}) is None


def test_pivotlar():
    p = seviyeler.pivotlar(110, 90, 100)
    assert p["Klasik"] == {"R3": 130, "R2": 120, "R1": 110, "P": 100, "S1": 90, "S2": 80, "S3": 70}
    assert p["Fibonacci"]["R1"] == pytest.approx(107.64) and p["Camarilla"]["S3"] == pytest.approx(94.5)


def test_islem_plani_tutarli(df):
    for n in range(60, 400, 17):
        d = df.iloc[:n]
        sd = seviyeler.destek_direnc(d)
        p = seviyeler.islem_plani(d, sd)
        assert 0 < p["stop"] < p["giris_alt"] <= p["giris"] <= p["giris_ust"] < p["hedef1"] < p["hedef2"]
        assert p["ro1"] == pytest.approx((p["hedef1"] - p["giris"]) / (p["giris"] - p["stop"]))
        k = d.close.iloc[-1]
        assert all(x["fiyat"] < k for x in sd["destek"]) and all(x["fiyat"] > k for x in sd["direnc"])


# --- Temel ---

def test_farkli_para_biriminde_tablo_kurla_cevrilir():
    ham = {"finansal_pb": "USD", "piyasa_degeri": 4000.0, "net_kar": 10.0, "hisse_defter_degeri": 2.0, "favok": 20.0, "toplam_borc": 30.0,
           "nakit": 10.0, "fk_ham": 400.0}
    o = temel.oranlar(ham, 100.0, "TRY", 40.0)
    assert o["fk"] == pytest.approx(10) and o["pddd"] == pytest.approx(1.25)
    assert o["fd_favok"] == pytest.approx((4000 + 800) / 800) and o["net_borc_favok"] == pytest.approx(1) and o["kur_cevrildi"]
    # Kur yoksa yanlış karışık oran yerine boş değer.
    assert temel.oranlar(ham, 100.0, "TRY", None)["fk"] is None


def test_zarar_eden_sirkette_fk_yok():
    o = temel.oranlar({"piyasa_degeri": 100.0, "net_kar": -5.0, "roe": -0.1, "ciro_buyume": 0.1, "cari_oran": 1.0, "net_marj": -0.1, "roa": -0.05,
                       "hisse_defter_degeri": 1.0, "fk_ham": 12.0}, 2.0, "USD", None)
    assert o["fk"] is None and o["zarar_ediyor"]
    k = temel.karne(o, "ABD", False)
    assert next(x for x in k["kalemler"] if x["anahtar"] == "fk")["metin"] == "Zarar"


def test_karne_eksik_veride_uretilmez_ve_bankada_favok_sayilmaz():
    assert temel.karne(temel.oranlar({}, 1.0, "TRY", None), "BIST", False)["puan"] is None
    o = temel.oranlar({"piyasa_degeri": 100.0, "net_kar": 20.0, "roe": 0.3, "roa": 0.03, "ciro_buyume": 0.5, "kar_buyume": 0.5, "net_marj": 0.3,
                       "hisse_defter_degeri": 1.0, "cari_oran": 0.1}, 1.0, "TRY", None)
    k = temel.karne(o, "BIST", True)
    assert k["puan"] > 60 and next(x for x in k["kalemler"] if x["anahtar"] == "cari_oran")["puan"] is None


# --- Birleşik karar ---

def test_karar_esikleri():
    f = lambda p: karar.birlesik(dict.fromkeys(karar.AGIRLIK, p))  # noqa: E731
    assert [(f(p)["durum"], f(p)["karar"]) for p in (85, 60, 59, 40, 39, 10)] == [
        ("POZİTİF", "GÜÇLÜ AL"), ("POZİTİF", "AL"), ("NÖTR", "BEKLE"), ("NÖTR", "BEKLE"), ("NEGATİF", "SAT"), ("NEGATİF", "GÜÇLÜ SAT")]
    assert abs(sum(karar.AGIRLIK.values()) - 1) < 1e-9


def test_eksik_sutun_ve_yetersiz_veri():
    k = karar.birlesik({"teknik": 80.0, "temel": 60.0, "risk": None, "haber": None})
    assert k["puan"] == round((0.35 * 80 + 0.3 * 60) / 0.65) and any("Haber" in n for n in k["notlar"])
    assert karar.birlesik({"teknik": 95.0, "temel": None, "risk": None, "haber": None})["karar"] == "BEKLE"
    assert karar.birlesik(dict.fromkeys(karar.AGIRLIK))["puan"] is None


def test_emniyet_kurallari():
    assert karar.birlesik({"teknik": 35.0, "temel": 95.0, "risk": 90.0, "haber": 90.0})["karar"] == "BEKLE"
    assert karar.birlesik(dict.fromkeys(karar.AGIRLIK, 70.0), olumsuz_resmi_haber=True)["karar"] == "BEKLE"


def test_dolar_raporlayan_bist_sirketinde_enflasyon_esigi_uygulanmaz():
    from borsapusula.analiz import temel
    def puan(pb):
        k = temel.karne({"ciro_buyume": 0.193, "finansal_pb": pb}, "BIST", False)["kalemler"]
        return next(x["puan"] for x in k if x["anahtar"] == "ciro_buyume")
    assert puan("TRY") < 45 < 75 < puan("USD")
