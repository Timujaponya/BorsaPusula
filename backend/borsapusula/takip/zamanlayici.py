"""Alarm denetimi ve haftalık otomatik PDF. Uygulama açık olduğu sürece çalışır."""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from .. import bicim as b
from ..ayarlar import ayarlar
from ..hatalar import PusulaHatasi
from ..veri import onbellek
from . import alarmlar, izleme
from .bildirim import gonder

log = logging.getLogger(__name__)
GUNLER = {"mon": "Pazartesi", "tue": "Salı", "wed": "Çarşamba", "thu": "Perşembe", "fri": "Cuma", "sat": "Cumartesi", "sun": "Pazar"}
VARSAYILAN = {"acik": False, "gun": "sun", "saat": 20, "tur": "ozet", "portfoy": True}
_z: BackgroundScheduler | None = None


def ayar() -> dict:
    return {**VARSAYILAN, **izleme.tercih("haftalik_rapor", {})}


def ayar_yaz(yeni: dict) -> dict:
    d = {**ayar(), **yeni}
    if d["gun"] not in GUNLER or not 0 <= int(d["saat"]) <= 23 or d["tur"] not in ("ozet", "kapsamli"):
        raise PusulaHatasi("Zamanlama ayarı geçersiz.")
    izleme.tercih_yaz("haftalik_rapor", d)
    _haftalik_kur()
    return d


def haftalik_uret() -> list[str]:
    """İzleme listesindeki her hisse ve istenirse portföy için PDF üretir."""
    from ..pdf import uretici
    from . import portfoy
    d, yollar, hatali = ayar(), [], []
    for kod in izleme.liste():
        try:
            yollar.append(uretici.hisse_raporu(kod, d["tur"])["yol"])
        except Exception as e:
            log.warning("Haftalık rapor %s üretilemedi: %s", kod, e)
            hatali.append(kod.removesuffix(".IS"))
    if d["portfoy"] and portfoy.islemler():
        try:
            yollar.append(uretici.portfoy_raporu()["yol"])
        except Exception as e:
            log.warning("Haftalık portföy raporu üretilemedi: %s", e)
            hatali.append("portföy")
    if yollar or hatali:
        ek = f" Üretilemeyenler: {', '.join(hatali)}." if hatali else ""
        gonder("Haftalık raporlar", f"{len(yollar)} rapor hazırlandı.{ek}", yollar)
    izleme.tercih_yaz("haftalik_son", {"zaman": b.simdi().isoformat(), "uretilen": len(yollar), "hatali": hatali})
    return [y.name for y in yollar]


def _haftalik_kur() -> None:
    if _z is None:
        return
    if _z.get_job("haftalik"):
        _z.remove_job("haftalik")
    d = ayar()
    if d["acik"]:
        _z.add_job(haftalik_uret, CronTrigger(day_of_week=d["gun"], hour=int(d["saat"]), timezone=b.TRT), id="haftalik",
                   misfire_grace_time=6 * 3600, coalesce=True)


def durum() -> dict:
    is_ = _z.get_job("haftalik") if _z else None
    a = ayarlar()
    return {**ayar(), "gunler": GUNLER, "sonraki": is_.next_run_time.isoformat() if is_ else None, "calisiyor": _z is not None,
            "son": izleme.tercih("haftalik_son", None),
            "kanallar": [ad for ad, var in (("Telegram", a.telegram_bot_token and a.telegram_chat_id),
                                            ("E-posta", a.smtp_sunucu and a.eposta_alici)) if var]}


def baslat() -> None:
    global _z
    if _z or not ayarlar().zamanlayici_acik:
        return
    _z = BackgroundScheduler(timezone=b.TRT)
    _z.add_job(alarmlar.denetle, "interval", minutes=max(1, ayarlar().alarm_dakika), id="alarm", max_instances=1, coalesce=True)
    _z.add_job(onbellek.temizlik, "interval", days=1, id="temizlik")
    _z.start()
    _haftalik_kur()


def durdur() -> None:
    global _z
    if _z:
        _z.shutdown(wait=False)
        _z = None
