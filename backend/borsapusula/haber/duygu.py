"""Kural tabanlı duygu, konu ve etki ufku. Aynı başlık her zaman aynı puanı alır."""

import re

from ..semboller import sade

# (kök/ifade, ağırlık). Türkçe ekler için kelime başı eşleşmesi kullanılır.
_OLUMLU = {
    "rekor": 2, "artir": 1, "artt": 1, "artis": 1, "yuksel": 1, "buyu": 1, "kar acikla": 1, "net kar": 1, "temettu": 1.5,
    "kar pay": 1.5, "geri al": 1.5, "yeni is iliskisi": 2, "sozlesme imza": 2, "ihale kazan": 2,
    "siparis": 1.5, "anlasma": 1.5, "not artir": 2, "hedef fiyat yuksel": 2, "beklentileri as": 2, "beklentinin uzerinde": 2,
    "bedelsiz": 1, "onay": 1, "yatirim tesvik": 1.5, "toparlan": 1, "guclu": 1,
    "beat": 2, "beats": 2, "surge": 2, "soar": 2, "jump": 1.5, "rise": 1, "rises": 1, "gain": 1, "rally": 1.5, "record": 1.5,
    "upgrade": 2, "raises": 1.5, "raised": 1.5, "outperform": 1.5, "strong": 1, "growth": 1, "buyback": 1.5, "dividend": 1,
    "approval": 1.5, "wins": 1.5, "profit up": 2, "tops": 1.5, "expands": 1, "partnership": 1,
}
_OLUMSUZ = {
    "dusus": 1, "dustu": 1, "geril": 1, "azal": 1, "zarar": 2, "sorusturma": 2, "ceza": 2, "dava": 1.5, "iflas": 3,
    "konkordato": 3, "tedbir": 1.5, "not indir": 2, "hedef fiyat dusur": 2, "beklentilerin altinda": 2, "iptal": 1.5,
    "grev": 1.5, "manipulasyon": 2, "islem yasag": 2, "kaza": 1.5, "temerrut": 3, "zayif": 1, "kayip": 1, "durdur": 1.5,
    "miss": 2, "misses": 2, "fall": 1, "falls": 1, "drop": 1.5, "plunge": 2, "slump": 2, "sink": 1.5, "tumble": 2, "cut": 1, "cuts": 1,
    "downgrade": 2, "lawsuit": 1.5, "probe": 2, "investigation": 2, "recall": 1.5, "layoff": 1.5, "fraud": 3, "bankruptcy": 3,
    "weak": 1, "loss": 1.5, "losses": 1.5, "warns": 1.5, "warning": 1.5, "fine": 1, "fined": 2, "antitrust": 1.5, "halt": 1.5, "tariff": 1,
}
# "not" İngilizce olumsuzluktur; Türkçe kredi notu haberlerinde ("not artırdı") ters çevirmez.
_TERS = re.compile(r"\b(degil|yalanla\w*|son buldu|denies|not(?! (?:artir|indir|gorunum))|avoids|ends)\b")
# Benzer yazılan ama farklı anlamlı kelimeler köke takılmasın: kaza/kazandı, ceza/Cezayir, büyü/büyük, anlaşma/anlaşmazlık.
_HARIC = {"geri al": r"(?=im|in)", "kaza": r"(?!n)", "ceza": r"(?!yir)", "buyu": r"(?!k)", "anlasma": r"(?!z)"}
# Şirketin kendisiyle ilgili olmayan otomatik borsa ve takas duyuruları.
_RUTIN = re.compile(r"spk islem yasagi nedeniyle|viop islem iptal|temerrut islemi|devre kesici|kamuyu aydinlatma platformu duyurusu|"
                    r"islem sirasi|brut takas|aciga satis|tertip birlestirme|endeks sirketleri")
RUTIN_KONU = "Borsa duyurusu"


def _desen(kok: str) -> re.Pattern:
    # İngilizce kısa kelimelerde tam kelime, Türkçe köklerde ek kabul edilir.
    ing = kok in {"beat", "beats", "rise", "rises", "gain", "cut", "cuts", "fall", "falls", "miss", "misses", "drop", "fine",
                  "fined", "loss", "losses", "wins", "tops", "jump", "sink", "halt", "record", "strong", "weak", "growth", "raised", "raises"}
    return re.compile(rf"\b{re.escape(kok)}{r's?' if ing else ''}{r'\b' if ing else ''}{_HARIC.get(kok, '')}")


_KURAL = [(_desen(sade(k)), a) for k, a in _OLUMLU.items()] + [(_desen(sade(k)), -a) for k, a in _OLUMSUZ.items()]

# konu: (desen, ad, ufuk)
_KONULAR = [
    (r"finansal rapor|bilanco|10-q|10-k|earnings|quarter|ceyrek|net kar|results|ciro|revenue", "Bilanço", "Uzun Vade"),
    (r"temettu|kar pay|dividend", "Temettü", "Kısa Vade"),
    (r"geri alim|geri alinmasi|buyback|repurchase", "Hisse geri alımı", "Kısa Vade"),
    (r"form 4|insider|pay alim satim bildirimi|iceriden", "İçeriden alım-satım", "Kısa Vade"),
    (r"pay disinda sermaye piyasasi|borclanma arac|kira sertifika|tahvil", "Borçlanma", "Uzun Vade"),
    (r"sozlesme|is iliskisi|ihale|siparis|contract|deal|order", "Sözleşme / sipariş", "Uzun Vade"),
    (r"sermaye art|bedelsiz|bedelli|birlesme|devral|acquir|merger", "Sermaye ve birleşme", "Uzun Vade"),
    (r"dava|sorusturma|ceza(?!yir)|lawsuit|probe|investigation|antitrust|fined?\b", "Hukuk ve düzenleme", "Uzun Vade"),
    (r"hedef fiyat|not artir|not indir|upgrade|downgrade|price target|analyst", "Analist görüşü", "Kısa Vade"),
    (r"faiz|enflasyon|fed\b|tcmb|interest rate|inflation|tariff", "Makro", "Uzun Vade"),
]
_KONU = [(re.compile(rf"\b(?:{d})"), ad, ufuk) for d, ad, ufuk in _KONULAR]


def rutin(baslik: str) -> bool:
    return bool(_RUTIN.search(sade(baslik)))


def puanla(baslik: str, ozet: str = "") -> int:
    """-100..+100. Başlık, özetten iki kat ağırlıklıdır."""
    def ham(metin):
        t = sade(metin)
        p = sum(a for d, a in _KURAL if d.search(t))
        return -0.5 * p if _TERS.search(t) and p else p
    h = 2 * ham(baslik) + ham(ozet)
    return round(max(-100, min(100, h * 20)))


def etiket(puan: float) -> str:
    return "Pozitif" if puan >= 20 else "Negatif" if puan <= -20 else "Nötr"


def konu_ufuk(baslik: str) -> tuple[str, str]:
    t = sade(baslik)
    for d, ad, ufuk in _KONU:
        if d.search(t):
            return ad, ufuk
    return "Genel", "Kısa Vade"
