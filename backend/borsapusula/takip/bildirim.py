"""İsteğe bağlı Telegram ve e-posta bildirimi. Ayarlanmamışsa sessizce atlanır."""

import logging
import smtplib
from email.message import EmailMessage
from pathlib import Path

import httpx

from ..ayarlar import ayarlar

log = logging.getLogger(__name__)


def gonder(konu: str, metin: str, ekler: list[Path] | None = None) -> list[str]:
    """Ulaşılan kanalları döndürür; bir kanalın hatası diğerini durdurmaz."""
    a, giden, ekler = ayarlar(), [], ekler or []
    if a.telegram_bot_token and a.telegram_chat_id:
        kok = f"https://api.telegram.org/bot{a.telegram_bot_token}"
        try:
            with httpx.Client(timeout=30) as c:
                c.post(f"{kok}/sendMessage", json={"chat_id": a.telegram_chat_id, "text": f"{konu}\n\n{metin}"}).raise_for_status()
                for yol in ekler:
                    c.post(f"{kok}/sendDocument", data={"chat_id": a.telegram_chat_id},
                           files={"document": (yol.name, yol.read_bytes(), "application/pdf")}).raise_for_status()
            giden.append("telegram")
        except Exception as e:
            # İstisna metni bot anahtarını taşıyan adresi içerir; yalnız türü yazılır.
            log.warning("Telegram bildirimi gönderilemedi (%s)", type(e).__name__)
    if a.smtp_sunucu and a.eposta_alici:
        try:
            m = EmailMessage()
            m["Subject"], m["From"], m["To"] = f"BorsaPusula: {konu}", a.smtp_kullanici or a.eposta_alici, a.eposta_alici
            m.set_content(metin)
            for yol in ekler:
                m.add_attachment(yol.read_bytes(), maintype="application", subtype="pdf", filename=yol.name)
            with smtplib.SMTP(a.smtp_sunucu, a.smtp_port, timeout=30) as s:
                s.starttls()
                if a.smtp_kullanici:
                    s.login(a.smtp_kullanici, a.smtp_parola)
                s.send_message(m)
            giden.append("e-posta")
        except Exception as e:
            log.warning("E-posta gönderilemedi (%s)", type(e).__name__)
    return giden
