import math

from borsapusula import bicim as b


def test_turkce_bicimler():
    assert b.para(284.5, "TRY") == "284,50 ₺"
    assert b.para(189.45, "USD") == "$189,45"
    assert b.para(-1234.5, "USD") == "-$1.234,50"
    assert b.yuzde(0.124) == "+%12,40"
    assert b.yuzde(-0.0315) == "-%3,15"
    assert b.carpan(14.23412) == "14,2x"
    assert b.buyuk_para(142.8e9, "TRY") == "142,8 Mr ₺"
    assert b.buyuk_para(2.84e12, "USD") == "$2,84 Tr"
    assert b.tarih_saat("2026-12-24T11:30:00+00:00") == "24.12.2026 14:30 TRT"


def test_eksik_veri_tire_olur():
    for x in (None, math.nan, math.inf):
        assert {b.para(x, "TRY"), b.yuzde(x), b.sayi(x), b.carpan(x), b.buyuk_para(x, "USD")} == {"—"}


def test_sifira_yuvarlanan_deger_isaret_tasimaz():
    assert b.yuzde(-0.00001) == "%0,00"
    assert b.sayi(-0.001) == "0,00"


def test_json_temizligi():
    assert b.temizle({"a": math.nan, "b": [math.inf, 1.0]}) == {"a": None, "b": [None, 1.0]}
