from datetime import timedelta

import pandas as pd
import pytest

from borsapusula.bicim import simdi
from borsapusula.haber import duygu, guven, toplayici
from borsapusula.haber.kaynaklar import kaynak_bul, tiklama_tuzagi
from borsapusula.semboller import coz

AN = simdi()


def h(baslik, url, gun=1, **k):
    return {"baslik": baslik, "url": url, "zaman": (AN - timedelta(days=gun)).isoformat(), **k}


@pytest.mark.parametrize("url,ad", [
    ("https://www.kap.org.tr/tr/Bildirim/1", "KAP"), ("https://www.reuters.com/x", "Reuters"), ("https://feeds.bloomberg.com/a", "Bloomberg"),
    ("https://www.fool.com/earnings/call-transcripts/x", "Earnings Call özeti (Motley Fool)")])
def test_beyaz_liste_kabul(url, ad):
    assert kaynak_bul(url).ad == ad


@pytest.mark.parametrize("url", [
    "https://reuters.com.sahte.net/x", "https://sahtereuters.com/x", "https://t.me/hissekanali", "https://x.com/a", "https://www.reddit.com/r/wsb",
    "https://www.fool.com/investing/hot-stock", "javascript:alert(1)", "https://evil.com/?u=reuters.com", "https://reuters.com@evil.com/", ""])
def test_beyaz_liste_ret(url):
    assert kaynak_bul(url) is None


def test_google_haberlerde_yayinci_denetlenir():
    g = "https://news.google.com/rss/articles/abc"
    kabul, elenen = guven.filtrele([h("Apple profit rises again", g, yayinci_url="https://www.reuters.com"),
                                    h("Apple profit rises again", g, yayinci_url="https://pompa.example"),
                                    h("Apple profit rises again", g),
                                    h("Bu hisse uzun başlıklı haber", "https://evil.com/a", yayinci_url="https://www.reuters.com"),
                                    h("3 Stocks that could soar soon", g, yayinci_url="https://www.fool.com"),
                                    h("Apple Q4 2026 Earnings Call Transcript", g, yayinci_url="https://www.fool.com")])
    assert [x["alan"] for x in kabul] == ["reuters.com", "fool.com"] and elenen == 4


def test_tiklama_tuzagi():
    assert tiklama_tuzagi("Bu hisse 10x yapacak, kaçırmayın") and tiklama_tuzagi("Telegram grubumuza gelin")
    assert not tiklama_tuzagi("THY üçüncü çeyrek bilançosunu açıkladı")


def test_capraz_teyit_rozetleri():
    s = [h("Tüpraş yeni rafineri yatırımı için anlaşma imzaladı", "https://www.bloomberght.com/a"),
         h("Tüpraş rafineri yatırımı anlaşması imzaladı", "https://www.aa.com.tr/b"),
         h("Tüpraş genel müdürü değişiyor iddiası", "https://www.dunya.com/c"),
         h("Tüpraş hedef fiyat raporu yayımlandı", "https://www.isyatirim.com.tr/d"),
         h("Özel Durum Açıklaması: yeni sözleşme imzalandı", "https://www.kap.org.tr/e")]
    r = {x["url"][-1]: x for x in guven.teyit_et(guven.filtrele(s)[0])}
    assert {k: v["rozet"] for k, v in r.items()} == {
        "a": "ANA AKIM TEYİTLİ", "b": "ANA AKIM TEYİTLİ", "c": "TEK KAYNAK", "d": "DERİN ARAŞTIRMA", "e": "RESMİ"}
    assert r["c"]["agirlik"] < r["d"]["agirlik"] < r["a"]["agirlik"] < r["e"]["agirlik"]


def test_ayni_grubun_yayinlari_birbirini_teyit_etmez():
    s = [h("Intel plans major foundry layoffs this week", "https://www.wsj.com/a"),
         h("Intel plans major foundry layoffs this week", "https://www.marketwatch.com/b")]
    assert {x["rozet"] for x in guven.teyit_et(guven.filtrele(s)[0])} == {"TEK KAYNAK"}


def test_duygu():
    assert duygu.puanla("Şirket rekor net kar açıkladı") > 20
    assert duygu.puanla("Apple shares plunge after earnings miss") < -20
    assert duygu.puanla("Genel kurul toplantı tarihi") == 0
    assert duygu.puanla("Company refines product line") == 0
    assert duygu.puanla("Şirket hakkındaki iflas iddiasını yalanladı") > duygu.puanla("Şirket iflas başvurusu yaptı")


def test_haber_puani_guvene_gore_agirlikli():
    p = lambda url: guven.ozetle(guven.teyit_et(guven.filtrele([h("Şirket rekor net kar artışı açıkladı", url)])[0]), AN)  # noqa: E731
    assert p("https://www.kap.org.tr/1")["puan"] > p("https://www.dunya.com/1")["puan"] > 50
    assert guven.ozetle([], AN)["puan"] is None


def test_kisa_kodlar_duz_kelimeyle_karismaz():
    f = coz("F")
    assert not guven.ilgili({"baslik": "Fed holds rates as F grades rise"}, f)
    assert guven.ilgili({"baslik": "Ford Motor (NYSE:F) recalls trucks"}, f)
    assert guven.ilgili({"baslik": "THY yolcu sayısını açıkladı"}, coz("THYAO"))


def test_kap_ve_sec_donusumu():
    k = toplayici.kap_donustur([{"disclosureIndex": 123, "publishDate": "23.12.2026 18:05:10", "subject": "Finansal Rapor", "summary": "2026/9"},
                                {"disclosureIndex": 1, "publishDate": "bozuk"}], coz("THYAO"))
    assert len(k) == 1 and k[0]["url"].endswith("/Bildirim/123") and k[0]["zaman"].startswith("2026-12-23T15:05:10")
    veri = {"cik": "320193", "filings": {"recent": {
        "form": ["8-K", "4", "S-8", "10-K"], "filingDate": ["2026-12-01", "2026-12-02", "2026-12-02", "2020-01-01"],
        "items": ["1.03,9.01", "", "", ""], "accessionNumber": ["0000320193-26-000001"] * 4, "acceptanceDateTime": ["2026-12-01T21:30:00.000Z"] * 4}}}
    r = toplayici.sec_donustur(veri, coz("AAPL"), "2026-10-01")
    assert [x["baslik"] for x in r] == ["8-K: Önemli gelişme bildirimi (iflas başvurusu)", "Form 4: İçeriden alım-satım bildirimi"]
    assert r[0]["duygu"] == -100 and "000032019326000001" in r[0]["url"]


def test_rss_ayristirma():
    x = b"""<rss><channel><item><title>Apple gains - Reuters</title><link>https://news.google.com/a</link>
    <pubDate>Wed, 23 Dec 2026 10:00:00 GMT</pubDate><source url="https://www.reuters.com">Reuters</source></item>
    <item><title>Tarihsiz</title></item></channel></rss>"""
    (r,) = toplayici.rss_oku(x)
    assert r["baslik"] == "Apple gains" and r["yayinci_url"] == "https://www.reuters.com"


def test_habersiz_hareket(df):
    d = df.copy()
    d.index = pd.bdate_range(end=pd.Timestamp(AN.date(), tz="UTC") - pd.Timedelta(days=1), periods=len(d))
    t = d.index[-10]
    d.loc[t:, ["open", "high", "low", "close"]] *= 1.25
    d.loc[t, "volume"] = 5e6
    bas = d.index[-40].date().isoformat()
    r = guven.habersiz_hareketler(d, [], bas)
    assert [x["tarih"] for x in r] == [t.date().isoformat()]
    assert guven.habersiz_hareketler(d, [{"zaman": t.isoformat()}], bas) == []
    assert guven.habersiz_hareketler(d, [], None) == []  # tarama yapılamadıysa iddia da yok
