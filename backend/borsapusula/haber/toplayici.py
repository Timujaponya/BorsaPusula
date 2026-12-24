"""Beyaz listedeki kaynaklardan haber toplar. Bir kaynağın çökmesi diğerlerini durdurmaz."""

import calendar
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from html import unescape
from urllib.parse import quote_plus

import feedparser
import httpx
import pandas as pd

from ..ayarlar import ayarlar
from ..bicim import TRT, simdi
from ..semboller import EVREN, Sembol, coz, sade
from ..veri import onbellek
from ..veri.servis import servis
from . import guven
from .kaynaklar import AKISLAR, ARAMA_ALANLARI

log = logging.getLogger(__name__)
KAPSAM_GUN = 90
_BASLIK = {"User-Agent": "Mozilla/5.0 (compatible; BorsaPusula/1.0)", "Accept-Language": "tr,en;q=0.8"}


def _istemci(**k) -> httpx.Client:
    return httpx.Client(timeout=15, follow_redirects=True, headers={**_BASLIK, **k})


def _duz(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html or "")).split())[:400]


def rss_oku(icerik: bytes, sembol: str | None = None) -> list[dict]:
    sonuc = []
    for e in feedparser.parse(icerik).entries:
        z = e.get("published_parsed") or e.get("updated_parsed")
        if not z:
            continue
        yayinci = (e.get("source") or {}).get("href")
        baslik = _duz(e.get("title", ""))
        if yayinci:  # Google Haberler başlığın sonuna " - Kaynak" ekler
            baslik = baslik.rsplit(" - ", 1)[0]
        sonuc.append({"baslik": baslik, "url": (e.get("link") or "").replace("http://", "https://", 1), "yayinci_url": yayinci,
                      "ozet": "" if yayinci else _duz(e.get("summary", "")),
                      "zaman": datetime.fromtimestamp(calendar.timegm(z), UTC).isoformat(), "sembol": sembol})
    return sonuc


def _akis(url: str) -> list[dict]:
    def cek():
        with _istemci() as c:
            y = c.get(url)
            y.raise_for_status()
            return rss_oku(y.content)
    return onbellek.getir(f"rss:{url}", 900, cek)[0]


def _google(s: Sembol) -> list[dict]:
    ad = s.takma[0] if s.takma else s.ad
    tr = s.piyasa == "BIST"
    alanlar = " OR ".join(f"site:{a}" for a in ARAMA_ALANLARI[s.piyasa])
    dil = "hl=tr&gl=TR&ceid=TR:tr" if tr else "hl=en-US&gl=US&ceid=US:en"
    url = f"https://news.google.com/rss/search?q={quote_plus(f'\"{ad}\" ({alanlar}) when:30d')}&{dil}"
    # Aramadan gelen başlıklar yine şirket adıyla eşleşmek zorundadır.
    return _akis(url)


# --- KAP ---

def _kap_uyeler() -> dict[str, str]:
    def cek():
        with _istemci() as c:
            y = c.get("https://www.kap.org.tr/tr/api/company/items/IGS/A")
            y.raise_for_status()
            esleme = {}
            for satir in y.json():
                oid = satir.get("mkkMemberOid") or satir.get("memberOid")
                for kod in re.split(r"[,\s]+", satir.get("stockCode") or satir.get("stockCodes") or ""):
                    if kod and oid:
                        esleme[kod.upper()] = oid
            if not esleme:
                raise ValueError("KAP üye listesi boş")
            return esleme
    return onbellek.getir("kap:uyeler", 7 * 86400, cek)[0]


def kap_donustur(satirlar: list[dict], s: Sembol) -> list[dict]:
    sonuc = []
    for r in satirlar:
        r = r.get("disclosureBasic") or r
        ham, no = str(r.get("publishDate") or ""), r.get("disclosureIndex")
        zaman = None
        for bicim in ("%d.%m.%Y %H:%M:%S", "%d.%m.%y %H:%M", "%d.%m.%Y %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
            try:
                zaman = datetime.strptime(ham.split(".000")[0], bicim).replace(tzinfo=TRT)
                break
            except ValueError:
                pass
        if not zaman or not no:
            continue
        konu, ozet = (r.get("subject") or r.get("title") or "KAP bildirimi").strip(), (r.get("summary") or "").strip()
        sonuc.append({"baslik": f"{konu}: {ozet}" if ozet and sade(ozet) != sade(konu) else f"{konu} ({s.kisa})", "ozet": "",
                      "url": f"https://www.kap.org.tr/tr/Bildirim/{no}", "zaman": zaman.astimezone(UTC).isoformat(), "sembol": s.kod})
    return sonuc


def _kap(s: Sembol) -> list[dict]:
    def cek():
        oid = _kap_uyeler().get(s.kisa)
        if not oid:
            return []
        bugun = simdi().date()
        govde = {"fromDate": (bugun - timedelta(days=KAPSAM_GUN)).isoformat(), "toDate": bugun.isoformat(), "memberType": "IGS",
                 "mkkMemberOidList": [oid], "inactiveMkkMemberOidList": [], "disclosureClass": "", "subjectList": [], "isLate": "",
                 "mainSector": "", "sector": "", "subSector": "", "marketOid": "", "index": "", "bdkReview": "", "bdkMemberOidList": [],
                 "year": "", "term": "", "ruleType": "", "period": "", "fromSrc": False, "srcCategory": "", "disclosureIndexList": []}
        with _istemci() as c:
            y = c.post("https://www.kap.org.tr/tr/api/disclosure/members/byCriteria", json=govde)
            y.raise_for_status()
            return kap_donustur(y.json(), s)
    return onbellek.getir(f"kap:{s.kod}", 1800, cek)[0]


# --- SEC EDGAR ---

_SEC_FORM = {
    "8-K": "8-K: Önemli gelişme bildirimi", "10-Q": "10-Q: Çeyreklik finansal rapor", "10-K": "10-K: Yıllık finansal rapor",
    "4": "Form 4: İçeriden alım-satım bildirimi",
}
_SEC_MADDE = {
    "1.01": "önemli sözleşme", "1.02": "sözleşme feshi", "1.03": "iflas başvurusu", "2.01": "satın alma veya elden çıkarma",
    "2.02": "finansal sonuçlar", "2.05": "yeniden yapılanma", "2.06": "varlık değer düşüklüğü", "3.01": "borsa kotasyon uyarısı",
    "4.02": "geçmiş finansal tablolara güvenilmemesi", "5.02": "üst yönetim değişikliği", "5.07": "genel kurul sonuçları",
    "7.01": "kamuya açıklama", "8.01": "diğer önemli gelişme",
}
_SEC_DUYGU = {"1.02": -30, "1.03": -100, "2.06": -50, "3.01": -70, "4.02": -90}


def sec_donustur(veri: dict, s: Sembol, sinir: str) -> list[dict]:
    r = veri["filings"]["recent"]
    cik, sonuc = int(veri["cik"]), []
    for n, form in enumerate(r["form"]):
        temel = form.removesuffix("/A")
        if temel not in _SEC_FORM or r["filingDate"][n] < sinir:
            continue
        maddeler = [m for m in (r.get("items") or [""] * len(r["form"]))[n].split(",") if m in _SEC_MADDE] if temel == "8-K" else []
        ek = f" ({', '.join(_SEC_MADDE[m] for m in maddeler)})" if maddeler else ""
        no = r["accessionNumber"][n]
        zaman = r["acceptanceDateTime"][n].replace("Z", "+00:00")
        sonuc.append({"baslik": _SEC_FORM[temel] + ek + (" [düzeltme]" if form.endswith("/A") else ""), "ozet": "",
                      "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{no.replace('-', '')}/{no}-index.htm",
                      "zaman": datetime.fromisoformat(zaman).isoformat(), "sembol": s.kod,
                      "duygu": min((_SEC_DUYGU.get(m, 0) for m in maddeler), default=0)})
    return sonuc


def _sec(s: Sembol) -> list[dict]:
    ua = {"User-Agent": ayarlar().sec_user_agent}

    def cikler():
        with _istemci(**ua) as c:
            y = c.get("https://www.sec.gov/files/company_tickers.json")
            y.raise_for_status()
            return {v["ticker"]: v["cik_str"] for v in y.json().values()}

    def cek():
        cik = onbellek.getir("sec:cik", 7 * 86400, cikler)[0].get(s.kisa)
        if not cik:
            return []
        with _istemci(**ua) as c:
            y = c.get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
            y.raise_for_status()
            return sec_donustur(y.json(), s, (simdi().date() - timedelta(days=KAPSAM_GUN)).isoformat())
    return onbellek.getir(f"sec:{s.kod}", 1800, cek)[0]


# --- Demo ---

def _demo(s: Sembol) -> list[dict]:
    """Yalnız demo modunda: rozetleri ve ekranları göstermek için uydurma, açıkça işaretli kayıtlar."""
    an = simdi().astimezone(UTC)
    tr = s.piyasa == "BIST"
    ad = s.takma[0] if s.takma else s.ad
    resmi = "https://www.kap.org.tr/tr/" if tr else "https://www.sec.gov/"
    m1, m2 = ("https://www.bloomberght.com/", "https://www.aa.com.tr/") if tr else ("https://www.reuters.com/", "https://www.cnbc.com/")
    derin = "https://www.isyatirim.com.tr/" if tr else "https://www.fool.com/earnings/"
    kayit = [
        (3, resmi, f"[DEMO] {ad} finansal rapor: net kar artışı açıkladı"),
        (3, m1, f"[DEMO] {ad} net kar artışı açıkladı, rekor ciro"),
        (4, m2, f"[DEMO] {ad} net kar artışı ve rekor ciro bildirdi"),
        (9, m2, f"[DEMO] {ad} için yeni tesis iddiası"),
        (15, derin, f"[DEMO] {ad} bilanço değerlendirmesi: güçlü büyüme"),
        (28, resmi, f"[DEMO] {ad} hakkında dava bildirimi"),
    ]
    return [{"baslik": x, "url": u, "ozet": "", "zaman": (an - timedelta(days=g)).isoformat(), "sembol": s.kod} for g, u, x in kayit]


_BEKLEME_SN = 600
_engelli: dict[str, float] = {}


def _guvenli(ad: str, fn, *a) -> tuple[str, list[dict], bool]:
    """Kaynak isteği reddederse (403/429) bir süre yeniden denenmez; toplu tarama siteyi zorlamaz."""
    anahtar = a[0] if a and isinstance(a[0], str) else ad
    if time.monotonic() < _engelli.get(anahtar, 0):
        return ad, [], False
    try:
        return ad, fn(*a), True
    except Exception as e:
        if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (403, 429):
            _engelli[anahtar] = time.monotonic() + _BEKLEME_SN
        log.warning("Haber kaynağı %s alınamadı: %s", ad, e)
        return ad, [], False


def hisse_haberleri(s: Sembol, df: pd.DataFrame | None = None) -> dict:
    """Bir hissenin teyitli haberleri, haber puanı ve kaynak durumu."""
    an = simdi()
    if servis().saglayici.demo:
        sonuclar = [("Demo", _demo(s), True)]
        resmi_ad = "Demo"
    else:
        resmi_ad = "KAP" if s.piyasa == "BIST" else "SEC EDGAR"
        isler = [(alan, _akis, url) for alan, url in AKISLAR[s.piyasa]]
        if s.tur == "hisse":
            isler.append((resmi_ad, _kap if s.piyasa == "BIST" else _sec, s))
        if ayarlar().haber_google_arama:
            isler.append(("Google Haberler (beyaz liste)", _google, s))
        with ThreadPoolExecutor(6) as h:
            sonuclar = list(h.map(lambda i: _guvenli(*i), isler))
    ham = [x for _, liste, _ in sonuclar for x in liste]
    temiz, elenen = guven.filtrele(ham)
    # Arama akışları yıllar öncesinin haberini de döndürebilir.
    sinir = (an - timedelta(days=KAPSAM_GUN)).astimezone(UTC).isoformat()
    haberler = guven.teyit_et([h for h in temiz if h["zaman"] >= sinir and guven.ilgili(h, s)])
    resmi_tamam = any(ad == resmi_ad and ok for ad, _, ok in sonuclar)
    kapsam = (an.date() - timedelta(days=KAPSAM_GUN)).isoformat() if resmi_tamam else None
    return {
        "haberler": haberler, **guven.ozetle(haberler, an), "elenen": elenen, "kapsam_basi": kapsam,
        "habersiz_hareketler": guven.habersiz_hareketler(df, haberler, kapsam) if df is not None else [],
        "kaynaklar": _kaynak_durumu(sonuclar), "guncellendi": an.isoformat(),
    }


def _kaynak_durumu(sonuclar) -> list[dict]:
    d: dict[str, bool] = {}
    for ad, _, ok in sonuclar:
        d[ad] = d.get(ad, False) or ok
    return [{"ad": a, "calisiyor": ok} for a, ok in d.items()]


def piyasa_haberleri(piyasa: str) -> dict:
    """Genel akış: beyaz listedeki yayınların son haberleri, bilinen hisselerle etiketli."""
    if servis().saglayici.demo:
        kodlar = ["THYAO", "GARAN"] if piyasa == "BIST" else ["AAPL", "NVDA"]
        sonuclar = [("Demo", [x for k in kodlar for x in _demo(coz(k))], True)]
    else:
        with ThreadPoolExecutor(6) as h:
            sonuclar = list(h.map(lambda i: _guvenli(*i), [(alan, _akis, url) for alan, url in AKISLAR[piyasa]]))
    temiz, elenen = guven.filtrele([x for _, liste, _ in sonuclar for x in liste])
    adaylar = [s for s in EVREN.values() if s.piyasa == piyasa and s.tur == "hisse"]
    haberler = guven.teyit_et(temiz)[:120]
    for h in haberler:
        h["semboller"] = [s.kisa for s in adaylar if guven.ilgili(h, s)][:4]
    return {"haberler": haberler, "elenen": elenen, "kaynaklar": _kaynak_durumu(sonuclar), "guncellendi": simdi().isoformat()}
