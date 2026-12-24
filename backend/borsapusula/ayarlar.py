"""Uygulama ayarları. Tümü depo kökündeki `.env` dosyasından değiştirilebilir."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

KOK = Path(__file__).resolve().parents[2]

YASAL_UYARI = "Bu rapor bilgilendirme amaçlıdır, yatırım danışmanlığı kapsamında değildir."


class Ayarlar(BaseSettings):
    model_config = SettingsConfigDict(env_file=KOK / ".env", env_file_encoding="utf-8", extra="ignore")

    # Veri
    veri_saglayici: str = "yfinance"
    veri_dizini: Path = KOK / "backend" / "veri_deposu"
    sec_user_agent: str = "BorsaPusula kisisel-kullanim"
    haber_google_arama: bool = True

    # Yapay zeka (anahtar yoksa kural tabanlı özet kullanılır)
    ai_saglayici: str = "gemini"
    ai_model: str = ""
    gemini_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    ollama_url: str = "http://localhost:11434"

    # Midas maliyet varsayımları (oranlar ondalık: 0.001 = %0,10)
    abd_sabit_komisyon: float = 1.50
    abd_kayma: float = 0.0005
    bist_komisyon_orani: float = 0.0
    bist_kayma: float = 0.001

    # Sharpe/Sortino için yıllık risksiz getiri varsayımları
    risksiz_try: float = 0.36
    risksiz_usd: float = 0.04

    # Zamanlayıcı ve bildirimler
    zamanlayici_acik: bool = True
    alarm_dakika: int = 15
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    smtp_sunucu: str = ""
    smtp_port: int = 587
    smtp_kullanici: str = ""
    smtp_parola: str = ""
    eposta_alici: str = ""

    chromium_yolu: str = ""

    @property
    def vt_yolu(self) -> Path:
        self.veri_dizini.mkdir(parents=True, exist_ok=True)
        return self.veri_dizini / "borsapusula.db"

    @property
    def rapor_dizini(self) -> Path:
        d = self.veri_dizini / "raporlar"
        d.mkdir(parents=True, exist_ok=True)
        return d


@lru_cache
def ayarlar() -> Ayarlar:
    return Ayarlar()
