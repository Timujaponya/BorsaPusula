import numpy as np
import pandas as pd
import pandas_ta as ta
import pytest

from borsapusula.analiz import indikatorler as i


def esit(a, c, atla=0, tol=1e-6):
    a, c = np.asarray(a, float)[atla:], np.asarray(c, float)[atla:]
    m = ~np.isnan(a) & ~np.isnan(c)
    assert m.sum() > 50
    np.testing.assert_allclose(a[m], c[m], rtol=tol, atol=tol)


def test_pandas_ta_ile_ayni(df):
    h, l_, c = df.high, df.low, df.close
    esit(i.sma(c, 20), ta.sma(c, 20, talib=False))
    esit(i.ema(c, 20), ta.ema(c, 20, talib=False))
    esit(i.hull(c, 9), ta.hma(c, 9))
    m = ta.macd(c, talib=False)
    esit(i.macd(c).macd, m.iloc[:, 0])
    esit(i.macd(c)["hist"], m.iloc[:, 1])
    esit(i.williams_r(df), ta.willr(h, l_, c, 14, talib=False))
    bb = ta.bbands(c, 20, 2, talib=False, ddof=0)
    esit(i.bollinger(c).alt, bb.iloc[:, 0])
    esit(i.bollinger(c).ust, bb.iloc[:, 2])
    # Wilder ortalamalarının başlangıç tohumu kütüphaneler arasında farklıdır; ısınma sonrası aynıdır.
    esit(i.rsi(c), ta.rsi(c, 14, talib=False), 250, 1e-4)
    esit(i.atr(df), ta.atr(h, l_, c, 14, talib=False), 250, 1e-4)
    esit(i.adx(df).adx, ta.adx(h, l_, c, 14, talib=False).iloc[:, 0], 320, 1e-3)


def test_supertrend_tradingview_kurallari(df):
    """TradingView, kapanışı güncel bantla karşılaştırır (pandas-ta önceki bantla). Kuralların kendisi sınanır."""
    s = i.supertrend(df).dropna()
    c = df.close[s.index]
    yuk = s.yon == 1
    assert (c[yuk] >= s.cizgi[yuk]).all() and (c[~yuk] <= s.cizgi[~yuk]).all()
    ayni = s.yon == s.yon.shift()
    fark = s.cizgi.diff()
    assert (fark[ayni & yuk] >= -1e-9).all() and (fark[ayni & ~yuk] <= 1e-9).all()  # iz süren çizgi geri gitmez
    assert yuk.any() and (~yuk).any()


def test_cci_tanimina_uyar(df):
    """pandas-ta'nın CCI sapması standart tanımdan farklı olduğu için Lambert formülüyle elle karşılaştırılır."""
    tp = ((df.high + df.low + df.close) / 3).to_numpy()
    son = tp[-20:]
    beklenen = (son[-1] - son.mean()) / (0.015 * np.mean([abs(x - son.mean()) for x in son]))
    assert i.cci(df).iloc[-1] == pytest.approx(beklenen)


def test_obv_yon(df):
    assert np.allclose(i.obv(df).diff().iloc[1:], (np.sign(df.close.diff()) * df.volume).iloc[1:])


def test_rsi_uc_durumlar():
    t = pd.date_range("2025-01-01", periods=40, tz="UTC")
    assert i.rsi(pd.Series(np.arange(1.0, 41), t)).iloc[-1] == 100
    assert i.rsi(pd.Series(np.arange(41.0, 1, -1), t)).iloc[-1] == 0
    assert i.rsi(pd.Series(np.full(40, 5.0), t)).iloc[-1] == 50


TUM = {
    "ema": lambda d: i.ema(d.close, 20), "rsi": lambda d: i.rsi(d.close), "macd": lambda d: i.macd(d.close), "stoch": lambda d: i.stoch_rsi(d.close),
    "cci": i.cci, "will": i.williams_r, "bb": lambda d: i.bollinger(d.close), "atr": i.atr, "adx": i.adx, "obv": i.obv, "rvol": i.rvol,
    "vwap": lambda d: i.vwap(d, False), "super": i.supertrend, "ichi": i.ichimoku, "hull": lambda d: i.hull(d.close)}


@pytest.mark.parametrize("ad", TUM)
def test_gelecege_bakmaz(df, ad):
    """İlk 300 mumla hesaplanan değer, gelecek mumlar eklenince değişmemelidir."""
    kisa, tam = pd.DataFrame(TUM[ad](df.iloc[:300])), pd.DataFrame(TUM[ad](df)).iloc[:300]
    np.testing.assert_allclose(kisa.to_numpy(float), tam.to_numpy(float), rtol=1e-9, equal_nan=True)
