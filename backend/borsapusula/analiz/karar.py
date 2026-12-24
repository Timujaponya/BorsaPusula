"""Birleşik Karar Motoru: dört sütunu tek sonuca, sade Artı/Eksi listesine çevirir."""

from .. import bicim as b
from . import sinyal

AGIRLIK = {"teknik": 0.35, "temel": 0.30, "risk": 0.20, "haber": 0.15}
SUTUN_AD = {"teknik": "Teknik Sinyal", "temel": "Temel Sağlık", "risk": "Geçmiş Risk ve Backtest", "haber": "Güvenilir Haber ve Duygu"}
SUTUN_SEKME = {"teknik": "sinyaller", "temel": "temel", "risk": "performans", "haber": "haberler"}


def isik(p: float | None) -> str:
    if p is None:
        return "veri-yok"
    return "yesil" if p >= 60 else "kirmizi" if p < 40 else "sari"


ISIK_METIN = {"yesil": "Olumlu", "sari": "Kararsız", "kirmizi": "Olumsuz", "veri-yok": "Veri yok"}


def _kis(x, a=0.0, c=100.0):
    return max(a, min(c, x))


def risk_puani(m: dict, testler: list[dict]) -> float | None:
    """Sharpe, en büyük düşüş ve volatilite ile beş stratejinin ortak başarısı."""
    p = []
    if m.get("sharpe") is not None:
        p.append((0.35, _kis(45 + 35 * m["sharpe"])))
    if m.get("max_dusus"):
        p.append((0.25, _kis(110 + 160 * m["max_dusus"]["oran"])))
    if m.get("volatilite") is not None:
        p.append((0.20, _kis(105 - 130 * m["volatilite"])))
    if testler:
        karli = sum(t["getiri"] > 0 for t in testler) / len(testler)
        ustun = sum(t["al_tut_farki"] > 0 for t in testler) / len(testler)
        p.append((0.20, 60 * karli + 40 * ustun))
    if len(p) < 2:
        return None
    return sum(a * x for a, x in p) / sum(a for a, _ in p)


def birlesik(sutunlar: dict[str, float | None], olumsuz_resmi_haber: bool = False) -> dict:
    var = {k: v for k, v in sutunlar.items() if v is not None}
    toplam = sum(AGIRLIK[k] for k in var)
    puan = sum(AGIRLIK[k] * v for k, v in var.items()) / toplam if toplam else None
    notlar = []
    if puan is None or toplam < 0.5 or "teknik" not in var:
        durum, karar = "NÖTR", "BEKLE"
        notlar.append("Karar için yeterli veri yok; sonuç temkinli olarak BEKLE gösterilir.")
    else:
        if puan >= 60:
            durum, karar = "POZİTİF", "GÜÇLÜ AL" if puan >= 78 else "AL"
        elif puan < 40:
            durum, karar = "NEGATİF", "GÜÇLÜ SAT" if puan < 22 else "SAT"
        else:
            durum, karar = "NÖTR", "BEKLE"
        # Emniyet kuralları: tek bir güçlü sütun, açık bir olumsuzluğu örtemez.
        if durum == "POZİTİF" and var["teknik"] < 40:
            durum, karar = "NÖTR", "BEKLE"
            notlar.append("Puan yüksek ancak fiyat düşüş trendinde olduğu için karar BEKLE'ye çekildi.")
        elif durum == "POZİTİF" and olumsuz_resmi_haber:
            durum, karar = "NÖTR", "BEKLE"
            notlar.append("Puan yüksek ancak yeni bir olumsuz resmi bildirim olduğu için karar BEKLE'ye çekildi.")
    eksik = [SUTUN_AD[k] for k in AGIRLIK if k not in var]
    if eksik and len(var):
        notlar.append("Veri olmadığı için hesaba katılmayan sütun: " + ", ".join(eksik) + ".")
    return {
        "durum": durum, "karar": karar, "sade_karar": karar.removeprefix("GÜÇLÜ "),
        "puan": round(puan) if puan is not None else None, "kapsam": toplam, "notlar": notlar,
        "sutunlar": [{"anahtar": k, "ad": SUTUN_AD[k], "puan": round(v) if v is not None else None, "isik": isik(v),
                      "metin": ISIK_METIN[isik(v)], "agirlik": AGIRLIK[k], "sekme": SUTUN_SEKME[k]}
                     for k, v in ((k, sutunlar.get(k)) for k in AGIRLIK)],
    }


def arti_eksi(*, matris: dict, gunluk, getiriler: dict, endeks_getiri: dict, risk: dict, testler: list[dict],
              karne: dict, oran: dict, haber: dict, plan: dict | None, endeks_ad: str, sinir: int = 5) -> dict:
    """Jargonsuz, sebep-sonuç anlatan maddeler. Sayılar yalnız hesaplanmış değerlerden gelir."""
    arti, eksi = [], []

    def ekle(iyi: bool, agirlik: float, metin: str, sekme: str):
        (arti if iyi else eksi).append((agirlik, {"metin": metin, "sekme": sekme}))

    g, h = matris.get("1D", {}), matris.get("1W", {})
    if g.get("puan") is not None and h.get("puan") is not None:
        if g["puan"] >= 10 and h["puan"] >= 10:
            ekle(True, 9, "Hem günlük hem haftalık görünüm yükselişi destekliyor.", "sinyaller")
        elif g["puan"] <= -10 and h["puan"] <= -10:
            ekle(False, 9, "Hem günlük hem haftalık görünüm düşüşe işaret ediyor.", "sinyaller")
        elif g["puan"] * h["puan"] < 0 and min(abs(g["puan"]), abs(h["puan"])) >= 10:
            ekle(False, 5, "Kısa ve uzun vadeli görünüm birbiriyle çelişiyor; yön net değil.", "sinyaller")

    bul = {s["ad"]: s for s in [*g.get("osilatorler", []), *g.get("ortalamalar", [])]}
    ema200, rsi_ = bul.get("EMA 200", {}), bul.get("RSI (14)", {})
    if ema200.get("karar") == 1:
        ekle(True, 6, "Fiyat uzun vadeli ortalamasının üzerinde; ana yön yukarı.", "grafik")
    elif ema200.get("karar") == -1:
        ekle(False, 6, "Fiyat uzun vadeli ortalamasının altında; ana yön aşağı.", "grafik")
    if rsi_.get("deger") is not None:
        if rsi_["deger"] > 70:
            ekle(False, 7, "Kısa sürede hızlı yükseldi; soluklanma veya geri çekilme riski var.", "sinyaller")
        elif rsi_["deger"] < 30:
            ekle(True, 4, "Kısa sürede sert düştü; tepki yükselişi ihtimali arttı.", "sinyaller")

    g3, e3 = getiriler.get("3A"), endeks_getiri.get("3A")
    if g3 is not None:
        fark = g3 - e3 if e3 is not None else None
        yanina = f" ({endeks_ad}: {b.yuzde(e3)})" if e3 is not None else ""
        if g3 > 0.03 and (fark is None or fark > 0):
            ekle(True, 6, f"Son 3 ayda {b.yuzde(g3)} getiri sağladı{yanina}.", "performans")
        elif fark is not None and fark < -0.05:
            ekle(False, 6, f"Son 3 ayda endeksin gerisinde kaldı: {b.yuzde(g3)}{yanina}.", "performans")
        elif g3 < -0.05:
            ekle(False, 6, f"Son 3 ayda {b.yuzde(g3)} değer kaybetti{yanina}.", "performans")

    v = risk.get("volatilite")
    if v is not None:
        if v > 0.45:
            ekle(False, 5, f"Fiyatı çok oynak: yıllık dalgalanma {b.yuzde(v, False, 0)} civarında.", "performans")
        elif v < 0.25:
            ekle(True, 4, f"Fiyatı görece sakin: yıllık dalgalanma {b.yuzde(v, False, 0)} civarında.", "performans")
    d = risk.get("max_dusus")
    if d and d["oran"] < -0.45:
        ekle(False, 5, f"Son 5 yılda zirvesinden {b.yuzde(d['oran'], False, 0).lstrip('-')} kadar düştüğü bir dönem yaşadı.", "performans")
    if testler:
        ustun = sum(t["al_tut_farki"] > 0 for t in testler)
        if ustun >= 3:
            ekle(True, 3, f"Denenen {len(testler)} al-sat yönteminin {ustun} tanesi geçmişte bekleyip tutmaktan iyi sonuç verdi.", "backtest")
        elif ustun == 0:
            ekle(False, 3, "Geçmişte sık al-sat yapmak, alıp beklemekten daha iyi sonuç vermedi.", "backtest")

    durum = {k["anahtar"]: k for k in karne.get("kalemler", [])}

    def kalem(ad, iyi_metin, kotu_metin, agirlik):
        k = durum.get(ad)
        if not k or k["puan"] is None:
            return
        if k["puan"] >= 70 and iyi_metin:
            ekle(True, agirlik, iyi_metin.format(k["metin"]), "temel")
        elif k["puan"] < 35 and kotu_metin:
            ekle(False, agirlik, kotu_metin.format(k["metin"]), "temel")

    if oran.get("zarar_ediyor"):
        ekle(False, 8, "Şirket son 12 ayda zarar açıkladı.", "temel")
    else:
        kalem("fk", "Kârına göre ucuz fiyatlanıyor (F/K {}).", "Kârına göre pahalı fiyatlanıyor (F/K {}).", 6)
    kalem("roe", "Ortakların parasını verimli kullanıyor (yıllık özkaynak kârlılığı {}).", "Özkaynak kârlılığı zayıf ({}).", 5)
    kalem("net_borc_favok", "Borcu, ürettiği kâra göre düşük ({}).", "Borcu, ürettiği kâra göre yüksek ({}).", 6)
    kalem("kar_buyume", "Kârı geçen yılın aynı dönemine göre büyüdü ({}).", "Kâr büyümesi zayıf ({}).", 6)
    kalem("ciro_buyume", "Satışları güçlü büyüyor ({}).", "Satış büyümesi zayıf ({}).", 4)

    if haber.get("puan") is not None:
        if haber["puan"] >= 60:
            ekle(True, 6, "Güvenilir kaynaklardaki son haberler ağırlıkla olumlu.", "haberler")
        elif haber["puan"] < 40:
            ekle(False, 7, "Güvenilir kaynaklardaki son haberler ağırlıkla olumsuz.", "haberler")
    if haber.get("habersiz_hareketler"):
        ekle(False, 5, "Son dönemde haberle açıklanamayan sert fiyat hareketi var; spekülasyon olabilir.", "haberler")
    if plan and plan["ro1"] < 1:
        ekle(False, 4, f"İlk hedefe kadar kazanç alanı, göze alınan riskten küçük (oran {b.sayi(plan['ro1'], 1)}).", "grafik")
    elif plan and plan["ro1"] >= 2:
        ekle(True, 3, f"İlk hedefteki olası kazanç, göze alınan riskin {b.sayi(plan['ro1'], 1)} katı.", "grafik")

    def sec(liste):
        return [m for _, m in sorted(liste, key=lambda x: -x[0])[:sinir]]
    return {"artilar": sec(arti), "eksiler": sec(eksi)}


def teknik_puani(matris: dict) -> float | None:
    k = sinyal.konsensus(matris)
    return None if k is None else (k + 100) / 2
