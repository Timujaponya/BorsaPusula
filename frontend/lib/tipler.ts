import type { PB, Sayi } from "./bicim";

export type Isik = "yesil" | "sari" | "kirmizi" | "veri-yok";
export type Sekme = "grafik" | "sinyaller" | "performans" | "backtest" | "temel" | "haberler";
export interface Sutun { anahtar: string; ad: string; puan: Sayi; isik: Isik; metin: string; agirlik: number; sekme: Sekme }
export interface Karar { durum: string; karar: string; sade_karar: string; puan: Sayi; notlar: string[]; sutunlar: Sutun[] }
export interface Madde { metin: string; sekme: Sekme }
export interface Gosterge { ad: string; terim: string; metin: string; karar: number | null; etiket: string }
export interface Ozet3 { al: number; notr: number; sat: number; puan: Sayi; etiket: string }
export interface Dilim { dilim: string; ad: string; osilatorler: Gosterge[]; ortalamalar: Gosterge[]; osilator_ozet: Ozet3; ortalama_ozet: Ozet3; puan: Sayi; etiket: string; mum_zamani: string | null }
export interface Plan { atr: number; atr_oran: number; giris_alt: number; giris_ust: number; stop: number; stop_oran: number; stop_dayanak: string; hedef1: number; hedef1_oran: number; hedef1_dayanak: string; hedef2: number; hedef2_oran: number; ro1: number; ro2: number }
export interface Seviye { fiyat: number; dokunma: number }
export interface BtOzet { baslangic: string; bitis: string; sermaye: number; son_deger: number; getiri: number; yillik_getiri: Sayi; al_tut_getiri: number; al_tut_yillik: Sayi; al_tut_farki: number; islem_sayisi: number; kazanma_orani: Sayi; kar_faktoru: Sayi; ort_kazanc: Sayi; ort_kayip: Sayi; max_dusus: number; al_tut_max_dusus: number; toplam_maliyet: number; piyasada_kalma: number; maliyet_modeli: { sabit: number; oran: number; kayma: number } }
export interface Haber { baslik: string; baslik_tr?: string | null; url: string; kaynak: string; katman: "resmi" | "ana_akim" | "derin"; katman_ad: string; zaman: string; rozet: string; teyitli: boolean; kaynak_sayisi: number; rutin?: boolean; duygu: number; duygu_etiket: string; konu: string; ufuk: string; ozet_tr: string; semboller?: string[] }
export interface HaberPaketi { haberler: Haber[]; puan?: Sayi; skor?: Sayi; etiket?: string | null; elenen: number; kapsam_basi?: string | null; habersiz_hareketler?: { tarih: string; getiri: number; rvol: number }[]; kaynaklar: { ad: string; calisiyor: boolean }[]; guncellendi: string | null }
export interface KarneKalem { anahtar: string; ad: string; terim: string; grup: string; metin: string; puan: Sayi; durum: "olumlu" | "notr" | "olumsuz" | null; uygulanmaz: boolean }
export interface VeriBilgi { kaynak: string; gecikme: string; demo: boolean; bayat?: boolean; alindi?: string }
export type Getiriler = Record<string, Sayi>;
export interface Analiz {
  sembol: string; kisa: string; ad: string; piyasa: "BIST" | "ABD"; sektor: string; tur: string; para_birimi: PB; fiyat: number; degisim: number; degisim_tutar: number;
  fiyat_diger: { para_birimi: PB; fiyat: Sayi }; kur: Sayi; gun: string; sinyal_gunu: string; hacim: number; veri: VeriBilgi; karar: Karar; artilar: Madde[]; eksiler: Madde[];
  sinyaller: { matris: Record<string, Dilim>; puan: Sayi; etiket: string }; pivotlar: Record<string, Record<string, Record<string, number>>>;
  destek_direnc: { destek: Seviye[]; direnc: Seviye[] }; plan: Plan | null;
  performans: { getiriler: Getiriler; endeks_ad: string; endeks_getiriler: Getiriler; diger_para_birimi: PB; diger_getiriler: Getiriler; isi_haritasi: { yil: number; aylar: Sayi[]; toplam: Sayi }[];
    metrikler: { volatilite: Sayi; beta: Sayi; sharpe: Sayi; sortino: Sayi; risksiz: number; max_dusus: { oran: number; zirve: string | null; dip: string | null; toparlanma: string | null; dusus_gun: number; toparlanma_gun: Sayi } | null } };
  backtestler: (BtOzet & { kod: string; ad: string; aciklama: string })[];
  temel: { oranlar: { piyasa_degeri: Sayi; temettu_verimi: Sayi; finansal_pb: string; kur_cevrildi: boolean }; karne: { puan: Sayi; gruplar: Record<string, Sayi>; kalemler: KarneKalem[]; kapsam: number }; yillik: { donem: string; ciro: Sayi; net_kar: Sayi }[]; temettuler: { tarih: string; tutar: number }[]; bilanco_tarihleri: string[]; temettu_tarihi: string | null };
  haber: HaberPaketi; yasal_uyari: string; hesaplandi: string;
}
export interface GrafikVeri { para_birimi: PB; bayat: boolean; zaman: number[]; open: number[]; high: number[]; low: number[]; close: number[]; volume: number[]; cizgiler: Record<string, (number | null)[]> }
export interface Rakip { kod: string; kisa: string; ad: string; secili: boolean; para_birimi: PB; piyasa_degeri: Sayi; fk: Sayi; pddd: Sayi; fd_favok: Sayi; roe: Sayi; net_marj: Sayi; net_borc_favok: Sayi; karne: Sayi; getiri_1y: Sayi }
export interface Yorum { kaynak: "ai" | "kural"; model: string | null; ozet: string; boga: string[]; ayi: string[]; uyari?: string }
export interface Durum { veri: VeriBilgi; ai: { saglayici: string; etkin: boolean }; yasal_uyari: string; maliyet: { abd_sabit: number; abd_kayma: number; bist_oran: number; bist_kayma: number } }
export interface IzlemeSatir { kod: string; kisa: string; ad: string; piyasa: string; para_birimi: PB; fiyat: Sayi; degisim: Sayi; durum: string | null; karar: string | null; puan: Sayi; hata?: string }
export interface Rapor { id: number; dosya: string; tur: string; semboller: string; sayfa: number; boyut: number; demo: boolean; olusturuldu: string }
export interface SeritOge { kod: string; kisa: string; ad: string; deger: Sayi; degisim: Sayi; gun: string | null; bayat: boolean; mini: number[]; tur: string }
export interface AramaSonuc { kod: string; kisa: string; ad: string; piyasa: string; sektor: string }
export interface PozSatir { sembol: string; kisa: string; ad: string; sektor: string; para_birimi: PB; adet: number; ort_maliyet: number; fiyat: Sayi; gunluk: Sayi; deger: Sayi; deger_try: Sayi; deger_usd: Sayi; kar_zarar: Sayi; kar_zarar_oran: Sayi; kar_zarar_try: Sayi; kur_katkisi_try: Sayi; agirlik: Sayi }
export interface Portfoy { satirlar: PozSatir[]; kur: Sayi; toplam_try: Sayi; toplam_usd: Sayi; kar_zarar_try: Sayi; kur_katkisi_try: Sayi; gerceklesen: { TRY: number; USD: number }; sektorler: { ad: string; oran: number }[]; para_birimleri: { ad: string; oran: number }[]; risk: { beta: Sayi; volatilite: Sayi; max_dusus: Sayi }; uyarilar: string[]; islem_sayisi: number }
export interface BtSonuc { kisa: string; para_birimi: PB; ad: string; aciklama: string; ozet: BtOzet; islemler: { giris_tarihi: string; giris_fiyati: number; adet: number; cikis_tarihi: string; cikis_fiyati: number; kar: number; getiri: number }[]; acik: { giris_tarihi: string; giris_fiyati: number; getiri: number } | null; tarihler: string[]; egri: number[]; al_tut: number[] }
export interface TaramaSatir { sembol: string; kisa: string; ad: string; piyasa: string; sektor: string; para_birimi: PB; fiyat: Sayi; degisim: Sayi; durum: string; karar: string; sade_karar: string; puan: Sayi; teknik: Sayi; temel: Sayi; rsi: Sayi; fk: Sayi; roe: Sayi; getiri_1y: Sayi; tarandi: string; [alan: string]: Sayi | string }
export interface Tarama { satirlar: TaramaSatir[]; durum: { calisiyor: boolean; biten: number; toplam: number; hatali: number }; alanlar: Record<string, string> }
export interface PortfoyIslem { id: number; tarih: string; sembol: string; kisa: string; yon: "AL" | "SAT"; adet: number; fiyat: number; para_birimi: PB; komisyon: number; kaynak: string }
export interface Aktarim { satirlar: Omit<PortfoyIslem, "id" | "kisa" | "kaynak">[]; hatalar: { satir: number; neden: string }[]; atlanan: number; eklenen: number; yinelenen: number }
export interface AlarmPaketi { alarmlar: { id: number; kisa: string; sembol: string; tur: string; tur_ad: string; esik: Sayi; aktif: boolean; para_birimi: PB; olusturuldu: string }[]; olaylar: { id: number; sembol: string; ileti: string; zaman: string; okundu: number }[]; turler: { kod: string; ad: string; esikli: boolean }[] }
export interface ZamanlamaAyar { acik: boolean; gun: string; saat: number; tur: string; portfoy: boolean }
export interface ZamanlamaDurum extends ZamanlamaAyar { gunler: Record<string, string>; sonraki: string | null; calisiyor: boolean; son: { zaman: string; uretilen: number; hatali: string[] } | null; kanallar: string[] }
export interface BtSecenek { stratejiler: { kod: string; ad: string; aciklama: string }[]; islenenler: { kod: string; ad: string }[]; operatorler: { kod: string; ad: string }[] }
