"""Üç katmanlı beyaz liste. Bu listede olmayan hiçbir alan adından haber alınmaz."""

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

RESMI, ANA_AKIM, DERIN = "resmi", "ana_akim", "derin"
KATMAN_AD = {RESMI: "Resmi", ANA_AKIM: "Ana Akım", DERIN: "Derin Araştırma"}


@dataclass(frozen=True)
class Kaynak:
    alan: str
    ad: str
    katman: str
    grup: str  # aynı gruptakiler birbirinin bağımsız teyidi sayılmaz
    yol: str = ""  # yalnız bu yol altındaki sayfalar kabul edilir


def _k(katman, *satirlar):
    return [Kaynak(alan, ad, katman, grup or alan, yol) for alan, ad, grup, yol in satirlar]


KAYNAKLAR: list[Kaynak] = [
    *_k(RESMI, ("kap.org.tr", "KAP", "", ""), ("spk.gov.tr", "SPK", "", ""), ("tcmb.gov.tr", "TCMB", "", ""),
        ("sec.gov", "SEC EDGAR", "", ""), ("federalreserve.gov", "FED", "", "")),
    *_k(ANA_AKIM, ("reuters.com", "Reuters", "", ""), ("bloomberg.com", "Bloomberg", "bloomberg", ""),
        ("ft.com", "Financial Times", "", ""), ("wsj.com", "Wall Street Journal", "dowjones", ""),
        ("marketwatch.com", "MarketWatch", "dowjones", ""), ("cnbc.com", "CNBC", "", ""),
        ("bloomberght.com", "Bloomberg HT", "", ""), ("aa.com.tr", "AA Ekonomi", "", ""),
        ("dunya.com", "Dünya", "", ""), ("foreks.com", "Foreks", "", "")),
    *_k(DERIN, ("isyatirim.com.tr", "İş Yatırım", "", ""), ("garantibbvayatirim.com.tr", "Garanti BBVA Yatırım", "", ""),
        ("ykyatirim.com.tr", "Yapı Kredi Yatırım", "", ""), ("akyatirim.com.tr", "Ak Yatırım", "", ""),
        ("fool.com", "Earnings Call özeti (Motley Fool)", "", "/earnings/")),
]
_ALAN = {k.alan: k for k in KAYNAKLAR}

# RSS akışları; ilk değer akışın ait olduğu alan adı (içerik yine beyaz listeden geçer).
AKISLAR = {
    "ABD": [
        ("cnbc.com", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
        ("cnbc.com", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10001147"),
        ("marketwatch.com", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
        ("wsj.com", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain"),
        ("wsj.com", "https://feeds.content.dowjones.io/public/rss/WSJcomUSBusiness"),
        ("ft.com", "https://www.ft.com/markets?format=rss"),
        ("bloomberg.com", "https://feeds.bloomberg.com/markets/news.rss"),
        ("federalreserve.gov", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ],
    "BIST": [
        ("bloomberght.com", "https://www.bloomberght.com/rss"),
        ("aa.com.tr", "https://www.aa.com.tr/tr/rss/default?cat=ekonomi"),
        ("dunya.com", "https://www.dunya.com/rss"),
    ],
}
ARAMA_ALANLARI = {
    "ABD": ["reuters.com", "bloomberg.com", "cnbc.com", "marketwatch.com", "wsj.com", "ft.com", "fool.com"],
    "BIST": ["bloomberght.com", "aa.com.tr", "dunya.com", "foreks.com", "reuters.com",
             "isyatirim.com.tr", "garantibbvayatirim.com.tr", "ykyatirim.com.tr", "akyatirim.com.tr"],
}

_TUZAK = re.compile(
    r"şok (iddia|gelişme)|inanamayacaksınız|kaçırmayın|uçacak hisse|tavan (yapacak|serisi)|köşeyi dön|"
    r"(100|10|50)x|katlayacak|garantili kazanç|telegram|whatsapp grub|"
    r"you won.?t believe|to the moon|guaranteed (profit|return)|get rich|millionaire.maker|stocks? to buy (now|before)",
    re.IGNORECASE)


def kaynak_bul(url: str) -> Kaynak | None:
    """URL beyaz listede mi? Alt alan adları kabul, benzer görünen adlar (reuters.com.x.net) ret."""
    try:
        p = urlsplit(url if "://" in url else "https://" + url)
        host = (p.hostname or "").lower().rstrip(".")
    except ValueError:
        return None
    if p.scheme not in ("http", "https"):
        return None
    parca = host.split(".")
    for n in range(len(parca)):
        k = _ALAN.get(".".join(parca[n:]))
        if k:
            return k if p.path.startswith(k.yol or "") else None
    return None


def tiklama_tuzagi(baslik: str) -> bool:
    return bool(_TUZAK.search(baslik)) or baslik.count("!") >= 2
