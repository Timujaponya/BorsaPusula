"""Kullanıcıya gösterilebilecek Türkçe iletili hata türleri."""


class PusulaHatasi(Exception):
    """İletisi doğrudan arayüzde gösterilebilen hata."""

    durum = 400


class VeriBulunamadi(PusulaHatasi):
    durum = 404


class VeriKaynagiHatasi(PusulaHatasi):
    durum = 503


class PdfHatasi(PusulaHatasi):
    durum = 500
