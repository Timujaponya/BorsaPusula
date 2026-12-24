import os
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

# Testler .env dosyasından ve internetten bağımsızdır.
os.environ.update(VERI_SAGLAYICI="demo", ZAMANLAYICI_ACIK="false", GEMINI_API_KEY="", OPENAI_API_KEY="", ANTHROPIC_API_KEY="",
                  AI_SAGLAYICI="gemini", AI_MODEL="", TELEGRAM_BOT_TOKEN="", SMTP_SUNUCU="", ABD_SABIT_KOMISYON="1.5",
                  BIST_KOMISYON_ORANI="0", BIST_KAYMA="0.001", ABD_KAYMA="0.0005")

from borsapusula.analiz import hisse
from borsapusula.ayarlar import ayarlar
from borsapusula.bicim import TRT
from borsapusula.veri.demo_saglayici import DemoSaglayici
from borsapusula.veri.servis import VeriServisi, servis_ayarla

BITIS = datetime(2026, 12, 23, 23, 30, tzinfo=TRT)


@pytest.fixture(autouse=True)
def yalitim(tmp_path, monkeypatch):
    monkeypatch.setattr(ayarlar(), "veri_dizini", tmp_path)
    servis_ayarla(VeriServisi(DemoSaglayici(BITIS)))
    hisse.bellek_temizle()
    yield
    servis_ayarla(None)


@pytest.fixture
def df():
    """400 günlük, tekrar üretilebilir OHLCV."""
    r = np.random.default_rng(7)
    c = 100 * np.exp(np.cumsum(r.normal(0.0005, 0.02, 400)))
    o = np.r_[100, c[:-1]] * (1 + r.normal(0, 0.004, 400))
    h, low = np.maximum(o, c) * (1 + abs(r.normal(0, 0.006, 400))), np.minimum(o, c) * (1 - abs(r.normal(0, 0.006, 400)))
    idx = pd.bdate_range("2025-01-01", periods=400, tz="UTC")
    return pd.DataFrame({"open": o, "high": h, "low": low, "close": c, "volume": r.integers(1e5, 1e6, 400).astype(float), "bolunme": 0.0}, idx)
