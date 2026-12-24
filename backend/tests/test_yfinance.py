"""Yahoo adaptörünün ağ gerektirmeyen dönüşümleri."""

from types import SimpleNamespace

import pandas as pd
import pytest

from borsapusula.veri.yfinance_saglayici import YFinanceSaglayici


def _tablo(donemler, faaliyet, favok, fvok):
    return SimpleNamespace(quarterly_income_stmt=pd.DataFrame(
        [faaliyet, favok, fvok], index=["Operating Income", "Normalized EBITDA", "EBIT"], columns=pd.to_datetime(donemler)))


D = ["2026-09-30", "2026-06-30", "2026-03-31", "2025-12-31", "2025-09-30"]


def test_favok_son_dort_ceyrek_faaliyet_kari_arti_amortisman():
    t = _tablo(D, [882, -88, -123, 741, 1027], [2285, 959, 921, 1666, 2097], [1573, 388, 274, 1199, 1752])
    assert YFinanceSaglayici._favok(t) == pytest.approx(882 - 88 - 123 + 741 + 712 + 571 + 647 + 467)


@pytest.mark.parametrize("t", [
    _tablo(D[:3], [1, 1, 1], [2, 2, 2], [1, 1, 1]),
    _tablo(["2026-09-30", "2026-06-30", "2025-12-31", "2025-09-30"], [1] * 4, [2] * 4, [1] * 4),
    _tablo(D[:4], [1, None, 1, 1], [2] * 4, [1] * 4),
    SimpleNamespace(quarterly_income_stmt=pd.DataFrame()),
])
def test_eksik_ceyrekte_tahmin_yapilmaz(t):
    assert YFinanceSaglayici._favok(t) is None
