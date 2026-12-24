"""SQLite bağlantısı ve şema."""

import sqlite3
from contextlib import contextmanager

from .ayarlar import ayarlar

SEMA = """
CREATE TABLE IF NOT EXISTS onbellek(
  anahtar TEXT PRIMARY KEY, deger BLOB NOT NULL, yazildi REAL NOT NULL);
CREATE TABLE IF NOT EXISTS islemler(
  id INTEGER PRIMARY KEY, tarih TEXT NOT NULL, sembol TEXT NOT NULL,
  yon TEXT NOT NULL CHECK(yon IN ('AL','SAT')), adet REAL NOT NULL CHECK(adet>0),
  fiyat REAL NOT NULL CHECK(fiyat>=0), para_birimi TEXT NOT NULL CHECK(para_birimi IN ('TRY','USD')),
  komisyon REAL NOT NULL DEFAULT 0, kaynak TEXT NOT NULL DEFAULT 'manuel', parmak_izi TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS izleme(sembol TEXT PRIMARY KEY, eklendi TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS alarmlar(
  id INTEGER PRIMARY KEY, sembol TEXT NOT NULL, tur TEXT NOT NULL, esik REAL,
  aktif INTEGER NOT NULL DEFAULT 1, durum TEXT, olusturuldu TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS alarm_olaylari(
  id INTEGER PRIMARY KEY, alarm_id INTEGER, sembol TEXT NOT NULL, ileti TEXT NOT NULL,
  zaman TEXT NOT NULL, okundu INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS raporlar(
  id INTEGER PRIMARY KEY, dosya TEXT NOT NULL UNIQUE, tur TEXT NOT NULL, semboller TEXT NOT NULL,
  sayfa INTEGER NOT NULL, boyut INTEGER NOT NULL, demo INTEGER NOT NULL, olusturuldu TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tarama(sembol TEXT PRIMARY KEY, satir TEXT NOT NULL, zaman TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tercihler(anahtar TEXT PRIMARY KEY, deger TEXT NOT NULL);
"""


@contextmanager
def baglan():
    """Her kullanımda kısa ömürlü bağlantı açar; başarılıysa kaydeder, hatada geri alır."""
    yol = ayarlar().vt_yolu
    b = sqlite3.connect(yol, timeout=30)
    b.row_factory = sqlite3.Row
    try:
        b.execute("PRAGMA journal_mode=WAL")
        b.executescript(SEMA)
        yield b
        b.commit()
    except BaseException:
        b.rollback()
        raise
    finally:
        b.close()
