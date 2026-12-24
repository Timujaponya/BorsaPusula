import numpy as np
import pandas as pd
import pytest

from borsapusula.analiz import backtest as bt
from borsapusula.hatalar import PusulaHatasi


def _duz(n=40):
    idx = pd.bdate_range("2025-01-01", periods=n, tz="UTC")
    o = np.arange(100.0, 100 + n)
    return pd.DataFrame({"open": o, "high": o + 2, "low": o - 2, "close": o + 1, "volume": 1000.0}, idx)


def _sinyal(d, giris, cikis):
    g = pd.Series(False, d.index)
    c = g.copy()
    g.iloc[giris], c.iloc[cikis] = True, True
    return g, c


def test_islem_sonraki_acilista_ve_midas_komisyonuyla():
    d = _duz()
    r = bt.calistir(d, *_sinyal(d, 5, 10), bt.Maliyet(sabit=1.5), 1000)
    (i,) = r.islemler
    assert i["giris_tarihi"] == d.index[6].isoformat() and i["giris_fiyati"] == 106
    assert i["cikis_tarihi"] == d.index[11].isoformat() and i["cikis_fiyati"] == 111
    adet = (1000 - 1.5) / 106
    assert i["adet"] == pytest.approx(adet)
    assert r.ozet["son_deger"] == pytest.approx(adet * 111 - 1.5)
    assert r.ozet["toplam_maliyet"] == pytest.approx(3.0)
    # Al-Tut ilk işlem yapılabilir açılışta, aynı maliyetle.
    assert r.ozet["al_tut_getiri"] == pytest.approx((1000 - 1.5) / 101 * d.close.iloc[-1] / 1000 - 1)


def test_kayma_oran_ve_tam_adet():
    d = _duz()
    r = bt.calistir(d, *_sinyal(d, 5, 10), bt.Maliyet(oran=0.002, kayma=0.01, tam_adet=True), 1000)
    (i,) = r.islemler
    assert i["giris_fiyati"] == pytest.approx(106 * 1.01) and i["cikis_fiyati"] == pytest.approx(111 * 0.99)
    assert i["adet"] == 9
    alis, satis = 9 * 106 * 1.01, 9 * 111 * 0.99
    assert r.ozet["son_deger"] == pytest.approx(1000 - alis * 1.002 + satis * 0.998)


def test_son_mumdaki_sinyal_islem_acmaz():
    d = _duz()
    g, c = _sinyal(d, -1, 0)
    r = bt.calistir(d, g, c, bt.Maliyet(), 1000)
    assert r.ozet["islem_sayisi"] == 0 and r.acik is None and r.ozet["getiri"] == 0


@pytest.mark.parametrize("kod", bt.STRATEJILER)
def test_gelecek_degisince_gecmis_islemler_degismez(df, kod):
    m = bt.Maliyet(sabit=1.5)
    bozuk = df.copy()
    bozuk.iloc[300:, :4] *= 3.0
    a, c = (bt.hazir(x, kod, m, 10_000, df.index[60]) for x in (df, bozuk))
    np.testing.assert_allclose(a.egri.iloc[:240], c.egri.iloc[:240])
    sinir = df.index[299].isoformat()
    assert [i for i in a.islemler if i["cikis_tarihi"] <= sinir] == [i for i in c.islemler if i["cikis_tarihi"] <= sinir]


def test_maliyet_getiriyi_azaltir_ve_al_tut_zorunlu(df):
    a, c = (bt.hazir(df, "ema", m, 10_000) for m in (bt.Maliyet(), bt.Maliyet(sabit=1.5, kayma=0.002)))
    assert c.ozet["getiri"] < a.ozet["getiri"]
    assert {"al_tut_getiri", "al_tut_farki", "al_tut_max_dusus"} <= a.ozet.keys()


def test_midas_varsayilanlari():
    assert bt.Maliyet.midas("ABD").sabit == 1.5 and not bt.Maliyet.midas("ABD").tam_adet
    assert bt.Maliyet.midas("BIST").kayma == 0.001 and bt.Maliyet.midas("BIST").tam_adet


def test_ozel_strateji(df):
    g, c = bt.ozel_sinyal(df, [{"sol": "rsi", "op": "<", "sag": 40}, {"sol": "kapanis", "op": ">", "sag": "bb_alt"}],
                          [{"sol": "rsi", "op": "yukari_keser", "sag": 60}])
    from borsapusula.analiz import indikatorler as i
    r = i.rsi(df.close)
    assert (g == ((r < 40) & (df.close > i.bollinger(df.close).alt))).all() and g.any()
    assert (r[c] > 60).all() and (r.shift()[c] <= 60).all()
    with pytest.raises(PusulaHatasi):
        bt.ozel_sinyal(df, [{"sol": "__import__", "op": "<", "sag": 1}], [{"sol": "rsi", "op": ">", "sag": 1}])


def test_yetersiz_nakit_islem_acmaz():
    d = _duz()
    r = bt.calistir(d, *_sinyal(d, 5, 10), bt.Maliyet(tam_adet=True), 50)
    assert r.ozet["islem_sayisi"] == 0 and r.ozet["son_deger"] == 50
