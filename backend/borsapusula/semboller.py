"""Sembol evreni: BIST ve ABD hisseleri, sektörleri ve haber eşleştirme adları.

Listede olmayan hisseler de analiz edilebilir; liste yalnızca arama, rakip bulma
ve tarayıcı için kullanılır.
"""

import re
from dataclasses import dataclass

from .hatalar import PusulaHatasi


@dataclass(frozen=True)
class Sembol:
    kod: str  # sağlayıcı kodu: THYAO.IS, AAPL
    ad: str
    piyasa: str  # BIST | ABD
    sektor: str
    takma: tuple[str, ...] = ()  # haber başlıklarında aranan adlar
    tur: str = "hisse"  # hisse | etf | endeks | kur

    @property
    def kisa(self) -> str:
        return self.kod.removesuffix(".IS").lstrip("^")

    @property
    def para_birimi(self) -> str:
        return "TRY" if self.piyasa == "BIST" else "USD"


_BIST = """
THYAO|Türk Hava Yolları|Havacılık|Türk Hava Yolları,THY,Turkish Airlines
PGSUS|Pegasus Hava Taşımacılığı|Havacılık|Pegasus
TAVHL|TAV Havalimanları|Havacılık|TAV Havalimanları,TAV Airports
CLEBI|Çelebi Hava Servisi|Havacılık|Çelebi Hava
AKBNK|Akbank|Bankacılık|Akbank
GARAN|Garanti BBVA|Bankacılık|Garanti BBVA,Garanti Bankası
ISCTR|Türkiye İş Bankası (C)|Bankacılık|İş Bankası,Isbank
YKBNK|Yapı ve Kredi Bankası|Bankacılık|Yapı Kredi
HALKB|Halkbank|Bankacılık|Halkbank,Halk Bankası
VAKBN|VakıfBank|Bankacılık|VakıfBank,Vakıflar Bankası
EREGL|Ereğli Demir Çelik|Demir Çelik|Ereğli Demir,Erdemir,OYAK Maden
KRDMD|Kardemir (D)|Demir Çelik|Kardemir
ISDMR|İskenderun Demir Çelik|Demir Çelik|İskenderun Demir,İsdemir
TUPRS|Tüpraş|Enerji ve Petrokimya|Tüpraş,Tupras
PETKM|Petkim|Enerji ve Petrokimya|Petkim
AYGAZ|Aygaz|Enerji ve Petrokimya|Aygaz
ENJSA|Enerjisa Enerji|Elektrik|Enerjisa
AKSEN|Aksa Enerji|Elektrik|Aksa Enerji
ZOREN|Zorlu Enerji|Elektrik|Zorlu Enerji
ODAS|Odaş Elektrik|Elektrik|Odaş
KCHOL|Koç Holding|Holding|Koç Holding,Koc Holding
SAHOL|Sabancı Holding|Holding|Sabancı Holding,Sabanci Holding
ALARK|Alarko Holding|Holding|Alarko Holding
DOHOL|Doğan Holding|Holding|Doğan Holding
ENKAI|Enka İnşaat|Holding|Enka İnşaat
SISE|Şişecam|Holding|Şişecam,Sisecam
FROTO|Ford Otosan|Otomotiv|Ford Otosan
TOASO|Tofaş|Otomotiv|Tofaş,Tofas
DOAS|Doğuş Otomotiv|Otomotiv|Doğuş Otomotiv
OTKAR|Otokar|Otomotiv|Otokar
TTRAK|Türk Traktör|Otomotiv|Türk Traktör
BIMAS|BİM Mağazalar|Perakende|BİM Birleşik,BİM Mağazalar
MGROS|Migros|Perakende|Migros
SOKM|Şok Marketler|Perakende|Şok Marketler
MAVI|Mavi Giyim|Perakende|Mavi Giyim
TCELL|Turkcell|Telekom|Turkcell
TTKOM|Türk Telekom|Telekom|Türk Telekom,Turk Telekom
ASELS|Aselsan|Savunma ve Teknoloji|Aselsan
LOGO|Logo Yazılım|Savunma ve Teknoloji|Logo Yazılım
KONTR|Kontrolmatik|Savunma ve Teknoloji|Kontrolmatik
ARCLK|Arçelik|Dayanıklı Tüketim|Arçelik,Arcelik,Beko
VESTL|Vestel|Dayanıklı Tüketim|Vestel
VESBE|Vestel Beyaz Eşya|Dayanıklı Tüketim|Vestel Beyaz Eşya
AEFES|Anadolu Efes|Gıda ve İçecek|Anadolu Efes
CCOLA|Coca-Cola İçecek|Gıda ve İçecek|Coca-Cola İçecek
ULKER|Ülker Bisküvi|Gıda ve İçecek|Ülker
EKGYO|Emlak Konut GYO|Gayrimenkul|Emlak Konut
ISGYO|İş GYO|Gayrimenkul|İş GYO
TRGYO|Torunlar GYO|Gayrimenkul|Torunlar GYO
"""

_ABD = """
AAPL|Apple|Büyük Teknoloji|Apple
MSFT|Microsoft|Büyük Teknoloji|Microsoft
GOOGL|Alphabet (A)|Büyük Teknoloji|Alphabet,Google
META|Meta Platforms|Büyük Teknoloji|Meta Platforms,Facebook
AMZN|Amazon|Büyük Teknoloji|Amazon
NVDA|NVIDIA|Yarı İletken|Nvidia
AMD|Advanced Micro Devices|Yarı İletken|Advanced Micro Devices,AMD
INTC|Intel|Yarı İletken|Intel
AVGO|Broadcom|Yarı İletken|Broadcom
QCOM|Qualcomm|Yarı İletken|Qualcomm
MU|Micron Technology|Yarı İletken|Micron
TSLA|Tesla|Otomotiv|Tesla
F|Ford Motor|Otomotiv|Ford Motor
GM|General Motors|Otomotiv|General Motors
RIVN|Rivian|Otomotiv|Rivian
ORCL|Oracle|Yazılım|Oracle
CRM|Salesforce|Yazılım|Salesforce
ADBE|Adobe|Yazılım|Adobe
NOW|ServiceNow|Yazılım|ServiceNow
PLTR|Palantir|Yazılım|Palantir
NFLX|Netflix|Medya|Netflix
DIS|Walt Disney|Medya|Disney
WBD|Warner Bros. Discovery|Medya|Warner Bros
JPM|JPMorgan Chase|Bankacılık|JPMorgan,JP Morgan
BAC|Bank of America|Bankacılık|Bank of America
WFC|Wells Fargo|Bankacılık|Wells Fargo
GS|Goldman Sachs|Bankacılık|Goldman Sachs
V|Visa|Ödeme Sistemleri|Visa Inc
MA|Mastercard|Ödeme Sistemleri|Mastercard
PYPL|PayPal|Ödeme Sistemleri|PayPal
WMT|Walmart|Perakende|Walmart
COST|Costco|Perakende|Costco
TGT|Target|Perakende|Target Corp
HD|Home Depot|Perakende|Home Depot
KO|Coca-Cola|Gıda ve İçecek|Coca-Cola
PEP|PepsiCo|Gıda ve İçecek|PepsiCo
MCD|McDonald's|Gıda ve İçecek|McDonald's
SBUX|Starbucks|Gıda ve İçecek|Starbucks
JNJ|Johnson & Johnson|Sağlık|Johnson & Johnson
PFE|Pfizer|Sağlık|Pfizer
LLY|Eli Lilly|Sağlık|Eli Lilly
UNH|UnitedHealth|Sağlık|UnitedHealth
XOM|Exxon Mobil|Enerji|Exxon
CVX|Chevron|Enerji|Chevron
COP|ConocoPhillips|Enerji|ConocoPhillips
BA|Boeing|Sanayi|Boeing
CAT|Caterpillar|Sanayi|Caterpillar
GE|GE Aerospace|Sanayi|GE Aerospace,General Electric
"""

_DIGER = [
    Sembol("SPY", "SPDR S&P 500 ETF", "ABD", "ETF", ("S&P 500",), "etf"),
    Sembol("QQQ", "Invesco QQQ (NASDAQ 100)", "ABD", "ETF", ("Nasdaq 100",), "etf"),
    Sembol("XU100.IS", "BIST 100", "BIST", "Endeks", ("BIST 100",), "endeks"),
    Sembol("XU030.IS", "BIST 30", "BIST", "Endeks", ("BIST 30",), "endeks"),
    Sembol("USDTRY=X", "Dolar/TL", "BIST", "Kur", ("dolar/TL",), "kur"),
]


def _oku(metin: str, piyasa: str) -> list[Sembol]:
    sonuc = []
    for satir in metin.strip().splitlines():
        kod, ad, sektor, takma = satir.split("|")
        sonuc.append(Sembol(kod + (".IS" if piyasa == "BIST" else ""), ad, piyasa, sektor, tuple(takma.split(","))))
    return sonuc


EVREN: dict[str, Sembol] = {s.kod: s for s in _oku(_BIST, "BIST") + _oku(_ABD, "ABD") + _DIGER}
_ESLEME = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iisSgGuUoOcC")


def sade(metin: str) -> str:
    """Türkçe karakterleri sadeleştirip küçük harfe çevirir."""
    return metin.translate(_ESLEME).lower()


def coz(girdi: str) -> Sembol:
    """Kullanıcı girdisini sembole çevirir: thyao -> THYAO.IS, aapl -> AAPL."""
    kod = girdi.strip().replace("ı", "I").replace("i", "I").replace("İ", "I").upper()
    if not re.fullmatch(r"\^?[A-Z0-9][A-Z0-9.=\-]{0,14}", kod):
        raise PusulaHatasi("Geçersiz hisse kodu. Örnek: THYAO veya AAPL.")
    if kod in EVREN:
        return EVREN[kod]
    if kod + ".IS" in EVREN:
        return EVREN[kod + ".IS"]
    if kod.endswith(".IS"):
        return Sembol(kod, kod[:-3], "BIST", "Diğer", (kod[:-3],))
    # Beş harfli kodlar BIST'te, bir-dört harfliler ABD'de standarttır.
    if re.fullmatch(r"[A-Z]{5}", kod):
        return Sembol(kod + ".IS", kod, "BIST", "Diğer", (kod,))
    return Sembol(kod, kod, "ABD", "Diğer", ())


def ara(q: str, sinir: int = 12) -> list[Sembol]:
    q = sade(q.strip())
    if not q:
        return []

    def sira(s: Sembol):
        kisa, ad = sade(s.kisa), sade(s.ad)
        if kisa == q:
            return 0
        if kisa.startswith(q):
            return 1
        if ad.startswith(q):
            return 2
        return 3 if q in kisa or q in ad else 9

    bulunan = sorted((s for s in EVREN.values() if s.tur != "kur" and sira(s) < 9), key=lambda s: (sira(s), s.kisa))
    return bulunan[:sinir]


def rakipler(s: Sembol, sinir: int = 5) -> list[Sembol]:
    if s.sektor in ("Diğer", "ETF", "Endeks", "Kur"):
        return []
    return [r for r in EVREN.values() if r.piyasa == s.piyasa and r.sektor == s.sektor and r.kod != s.kod][:sinir]


def karsilastirma_endeksi(s: Sembol) -> Sembol:
    return EVREN["XU100.IS"] if s.piyasa == "BIST" else EVREN["SPY"]
