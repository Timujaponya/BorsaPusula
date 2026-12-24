"""FastAPI uygulaması. Tüm uç noktalar `/api` altındadır ve hatalar Türkçe `{"hata": ...}` döner."""

import logging
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import pandas as pd
from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from .. import __version__
from .. import bicim as b
from ..ai import yorum
from ..analiz import backtest as bt
from ..analiz import hisse as hs
from ..ayarlar import YASAL_UYARI, ayarlar
from ..haber import toplayici
from ..hatalar import PusulaHatasi
from ..pdf import uretici
from ..semboller import ara, coz
from ..takip import alarmlar, izleme, portfoy, tarayici, zamanlayici
from ..terimler import TERIMLER
from ..veri.servis import servis

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # istek adreslerinde anahtar olabilir
log = logging.getLogger(__name__)
EN_BUYUK_DOSYA = 5 * 1024 * 1024


@asynccontextmanager
async def yasam(_: FastAPI):
    zamanlayici.baslat()
    yield
    zamanlayici.durdur()


app = FastAPI(title="BorsaPusula API", version=__version__, description=YASAL_UYARI, lifespan=yasam)


@app.middleware("http")
async def koken_denetimi(istek: Request, sonraki):
    """Kişisel portföyü korur: başka bir web sitesi tarayıcı üzerinden veri değiştiremez."""
    koken = istek.headers.get("origin")
    if koken and istek.method not in ("GET", "HEAD", "OPTIONS"):
        host = koken.split("//")[-1].split(":")[0]
        izinli = {"localhost", "127.0.0.1", (istek.headers.get("x-forwarded-host") or "").split(":")[0], istek.url.hostname}
        if host not in izinli:
            return JSONResponse({"hata": "Bu kaynaktan gelen isteklere izin verilmiyor."}, 403)
    return await sonraki(istek)


@app.exception_handler(PusulaHatasi)
async def _pusula(_, e: PusulaHatasi):
    return JSONResponse({"hata": str(e)}, e.durum)


@app.exception_handler(RequestValidationError)
async def _dogrulama(_, e: RequestValidationError):
    alan = ".".join(str(x) for x in e.errors()[0]["loc"][1:]) if e.errors() else ""
    return JSONResponse({"hata": f"Gönderilen bilgi geçersiz{f' ({alan})' if alan else ''}."}, 422)


@app.exception_handler(Exception)
async def _genel(_, e: Exception):
    log.exception("Beklenmeyen hata", exc_info=e)
    return JSONResponse({"hata": "Beklenmeyen bir sorun oluştu. Lütfen tekrar deneyin."}, 500)


# --- Genel ---

@app.get("/api/durum")
def durum():
    s, a = servis().saglayici, ayarlar()
    return {"surum": __version__, "veri": {"kaynak": s.ad, "gecikme": s.gecikme, "demo": s.demo},
            "ai": {"saglayici": a.ai_saglayici, "etkin": yorum.etkin(a)}, "yasal_uyari": YASAL_UYARI,
            "maliyet": {"abd_sabit": a.abd_sabit_komisyon, "abd_kayma": a.abd_kayma, "bist_oran": a.bist_komisyon_orani,
                        "bist_kayma": a.bist_kayma}}


@app.get("/api/terimler")
def terimler():
    return TERIMLER


@app.get("/api/ara")
def arama(q: Annotated[str, Query(max_length=40)] = ""):
    return [{"kod": s.kod, "kisa": s.kisa, "ad": s.ad, "piyasa": s.piyasa, "sektor": s.sektor} for s in ara(q) if s.tur in ("hisse", "etf")]


@app.get("/api/piyasa")
def piyasa():
    return hs.piyasa_seridi()


# --- Hisse ---

@app.get("/api/hisse/{kod}")
def hisse(kod: str, taze: bool = False):
    return hs.hisse_analizi(kod, taze)


@app.get("/api/hisse/{kod}/grafik")
def grafik(kod: str, dilim: str = "1D", para: str | None = None):
    return hs.grafik_verisi(kod, dilim, para)


@app.get("/api/hisse/{kod}/rakipler")
def rakipler(kod: str):
    return hs.rakip_tablosu(kod)


@app.get("/api/hisse/{kod}/yorum")
def yorum_getir(kod: str):
    return yorum.yorumla(hs.hisse_analizi(kod))


@app.get("/api/haberler")
def haberler(piyasa: Literal["BIST", "ABD"] = "BIST", sembol: str | None = None, cevir: bool = False):
    if sembol:
        s = coz(sembol)
        sonuc = dict(hs.hisse_analizi(s)["haber"])
        ingilizce = s.piyasa == "ABD"
    else:
        sonuc = toplayici.piyasa_haberleri(piyasa)
        ingilizce = piyasa == "ABD"
    if cevir and ingilizce:
        c = yorum.basliklari_cevir([h["baslik"] for h in sonuc["haberler"][:25]])
        sonuc["haberler"] = [{**h, "baslik_tr": c.get(h["baslik"])} for h in sonuc["haberler"]]
    return b.temizle(sonuc)


# --- Backtest ---

class Kural(BaseModel):
    sol: str
    op: Literal[">", "<", "yukari_keser", "asagi_keser"]
    sag: float | str


class BacktestIstegi(BaseModel):
    sembol: str
    strateji: str = "ema"
    giris: list[Kural] = Field([], max_length=6)
    cikis: list[Kural] = Field([], max_length=6)
    baglac_giris: Literal["VE", "VEYA"] = "VE"
    baglac_cikis: Literal["VE", "VEYA"] = "VEYA"
    dilim: Literal["1D", "1W", "4h", "1h"] = "1D"
    baslangic: str | None = None
    bitis: str | None = None
    sermaye: float | None = Field(None, gt=0, le=1e12)
    sabit_komisyon: float | None = Field(None, ge=0, le=1e6)
    komisyon_orani: float | None = Field(None, ge=0, le=0.1)
    kayma: float | None = Field(None, ge=0, le=0.1)


@app.get("/api/backtest/secenekler")
def bt_secenekler():
    return {"stratejiler": [{"kod": s.kod, "ad": s.ad, "aciklama": s.aciklama} for s in bt.STRATEJILER.values()],
            "islenenler": [{"kod": k, "ad": ad} for k, (ad, _) in bt.ISLENENLER.items()],
            "operatorler": [{"kod": k, "ad": ad} for k, ad in bt.OPERATORLER.items()]}


def _gun(metin: str | None) -> pd.Timestamp | None:
    if not metin:
        return None
    try:
        return pd.Timestamp(metin[:10], tz="UTC")
    except ValueError as e:
        raise PusulaHatasi("Tarih geçersiz.") from e


@app.post("/api/backtest")
def backtest(i: BacktestIstegi):
    s = coz(i.sembol)
    seri = servis().kapanmis_seri(s, i.dilim)
    df = seri.df
    if bitis := _gun(i.bitis):
        df = df[df.index < bitis + pd.Timedelta(days=1)]
    if len(df) < 60:
        raise PusulaHatasi("Seçilen dönemde backtest için yeterli veri yok.")
    v = bt.Maliyet.midas(s.piyasa)
    m = bt.Maliyet(sabit=v.sabit if i.sabit_komisyon is None else i.sabit_komisyon,
                   oran=v.oran if i.komisyon_orani is None else i.komisyon_orani,
                   kayma=v.kayma if i.kayma is None else i.kayma, tam_adet=v.tam_adet)
    bas = _gun(i.baslangic) or bt.varsayilan_baslangic(df)
    sermaye = i.sermaye or bt.varsayilan_sermaye(s.para_birimi)
    if i.strateji == "ozel":
        ad, aciklama = "Özel Strateji", "Kendi belirlediğiniz giriş ve çıkış kuralları."
        g, c = bt.ozel_sinyal(df, [k.model_dump() for k in i.giris], [k.model_dump() for k in i.cikis], i.baglac_giris, i.baglac_cikis)
        r = bt.calistir(df, g, c, m, sermaye, bas)
    else:
        r = bt.hazir(df, i.strateji, m, sermaye, bas)
        ad, aciklama = bt.STRATEJILER[i.strateji].ad, bt.STRATEJILER[i.strateji].aciklama
    return b.temizle({"sembol": s.kod, "kisa": s.kisa, "para_birimi": s.para_birimi, "ad": ad, "aciklama": aciklama, "ozet": r.ozet,
                      "islemler": r.islemler, "acik": r.acik, "tarihler": [t.isoformat() for t in r.egri.index],
                      "egri": [round(x, 2) for x in r.egri], "al_tut": [round(x, 2) for x in r.al_tut_egri], "yasal_uyari": YASAL_UYARI})


# --- Tarayıcı ---

class TaramaKurali(BaseModel):
    alan: str
    op: Literal["<", ">"]
    deger: float


class TaramaFiltresi(BaseModel):
    kurallar: list[TaramaKurali] = Field([], max_length=12)
    piyasa: Literal["BIST", "ABD"] | None = None
    karar: Literal["AL", "BEKLE", "SAT"] | None = None


@app.get("/api/tarayici")
def tarama_durumu():
    return tarayici.sonuclar()


@app.post("/api/tarayici/baslat")
def tarama_baslat(piyasa: Literal["BIST", "ABD"] | None = None):
    return tarayici.baslat(piyasa)


@app.post("/api/tarayici/filtrele")
def tarama_filtrele(f: TaramaFiltresi):
    return tarayici.filtrele(tarayici.sonuclar()["satirlar"], [k.model_dump() for k in f.kurallar], f.piyasa, f.karar)


# --- İzleme listesi ---

@app.get("/api/izleme")
def izleme_listesi():
    sonuc = []
    for k in izleme.liste():
        s = coz(k)
        try:
            a = hs.hisse_analizi(s)
            sonuc.append({"kod": k, "kisa": s.kisa, "ad": a["ad"], "piyasa": s.piyasa, "para_birimi": s.para_birimi, "fiyat": a["fiyat"],
                          "degisim": a["degisim"], "durum": a["karar"]["durum"], "karar": a["karar"]["karar"], "puan": a["karar"]["puan"]})
        except PusulaHatasi as e:
            sonuc.append({"kod": k, "kisa": s.kisa, "ad": s.ad, "piyasa": s.piyasa, "para_birimi": s.para_birimi, "fiyat": None,
                          "degisim": None, "durum": None, "karar": None, "puan": None, "hata": str(e)})
    return sonuc


@app.put("/api/izleme/{kod}")
def izleme_ekle(kod: str):
    return {"kod": izleme.ekle(kod)}


@app.delete("/api/izleme/{kod}")
def izleme_cikar(kod: str):
    izleme.cikar(kod)
    return {"tamam": True}


# --- Portföy ---

class Islem(BaseModel):
    tarih: str
    sembol: str
    yon: Literal["AL", "SAT"]
    adet: float
    fiyat: float
    komisyon: float = 0


@app.get("/api/portfoy")
def portfoy_getir():
    return portfoy.portfoy()


@app.get("/api/portfoy/islemler")
def islemler():
    return [{**i, "kisa": coz(i["sembol"]).kisa} for i in reversed(portfoy.islemler())]


@app.post("/api/portfoy/islemler")
def islem_ekle(i: Islem):
    portfoy.islem_ekle(i.tarih, i.sembol, i.yon, i.adet, i.fiyat, komisyon=i.komisyon)
    return {"tamam": True}


@app.delete("/api/portfoy/islemler/{no}")
def islem_sil(no: int):
    portfoy.islem_sil(no)
    return {"tamam": True}


@app.post("/api/portfoy/ice-aktar")
def ice_aktar(dosya: Annotated[UploadFile, File()], kaydet: bool = False):
    icerik = dosya.file.read(EN_BUYUK_DOSYA + 1)
    if len(icerik) > EN_BUYUK_DOSYA:
        raise PusulaHatasi("Dosya 5 MB'tan büyük olamaz.")
    return portfoy.ice_aktar(icerik, dosya.filename or "", kaydet)


@app.get("/api/portfoy/sablon.csv")
def sablon():
    return PlainTextResponse("\ufeff" + portfoy.SABLON_CSV, media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": 'attachment; filename="midas_islem_sablonu.csv"'})


# --- Raporlar ---

class RaporIstegi(BaseModel):
    tur: Literal["ozet", "kapsamli", "karsilastirma", "portfoy"]
    semboller: list[str] = Field([], max_length=5)
    strateji: str = "ema"


@app.get("/api/raporlar")
def raporlar():
    return uretici.arsiv()


@app.post("/api/raporlar")
def rapor_uret(i: RaporIstegi):
    if i.tur == "portfoy":
        r = uretici.portfoy_raporu()
    elif i.tur == "karsilastirma":
        r = uretici.karsilastirma_raporu(i.semboller)
    elif i.semboller:
        r = uretici.hisse_raporu(i.semboller[0], i.tur, i.strateji)
    else:
        raise PusulaHatasi("Rapor için bir hisse seçin.")
    return {k: r[k] for k in ("id", "dosya", "sayfa", "boyut")}


@app.get("/api/raporlar/{no}/dosya")
def rapor_dosyasi(no: int, indir: bool = True):
    yol = uretici.dosya(no)
    return FileResponse(yol, media_type="application/pdf", filename=yol.name, content_disposition_type="attachment" if indir else "inline")


@app.delete("/api/raporlar/{no}")
def rapor_sil(no: int):
    uretici.sil(no)
    return {"tamam": True}


# --- Alarmlar ve zamanlama ---

class Alarm(BaseModel):
    sembol: str
    tur: str
    esik: float | None = None


@app.get("/api/alarmlar")
def alarm_listesi():
    return alarmlar.listele()


@app.post("/api/alarmlar")
def alarm_ekle(i: Alarm):
    return {"id": alarmlar.ekle(i.sembol, i.tur, i.esik)}


@app.patch("/api/alarmlar/{no}")
def alarm_durumu(no: int, aktif: bool):
    alarmlar.ac_kapat(no, aktif)
    return {"tamam": True}


@app.delete("/api/alarmlar/{no}")
def alarm_sil(no: int):
    alarmlar.sil(no)
    return {"tamam": True}


@app.post("/api/alarmlar/denetle")
def alarm_denetle():
    return {"calan": alarmlar.denetle()}


@app.post("/api/alarmlar/okundu")
def alarm_okundu():
    alarmlar.okundu()
    return {"tamam": True}


class Zamanlama(BaseModel):
    acik: bool
    gun: str
    saat: int = Field(ge=0, le=23)
    tur: Literal["ozet", "kapsamli"]
    portfoy: bool


@app.get("/api/zamanlama")
def zamanlama():
    return zamanlayici.durum()


@app.put("/api/zamanlama")
def zamanlama_yaz(i: Zamanlama):
    zamanlayici.ayar_yaz(i.model_dump())
    return zamanlayici.durum()


@app.post("/api/zamanlama/calistir")
def zamanlama_calistir():
    return {"uretilen": zamanlayici.haftalik_uret()}
