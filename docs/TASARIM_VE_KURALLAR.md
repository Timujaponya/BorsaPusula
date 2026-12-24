# Tasarım Sistemi, Stil Rehberi ve Geliştirme Kuralları

Bu doküman, Borsa Analiz & PDF Raporlama Uygulaması'nın hem **Web Arayüzü** hem de **PDF Rapor Çıktıları** için görsel tutarlılığını, kullanıcı deneyimi standartlarını ve mühendislik kurallarını belirler. Geliştirme boyunca tek kaynak (*single source of truth*) olarak kullanılır.

---

## 1. Tasarım Felsefesi

1. **Gürültüsüz Finansal Netlik:** Karmaşık terminal kalabalığı yerine yüksek kontrastlı, temiz hiyerarşili ve saniyeler içinde taranabilir ekranlar.
2. **Çift Tema Stratejisi:**
   - **Web Arayüzü:** *Dark-First* (göz yormayan derin lacivert/kömür zemin), isteğe bağlı Aydınlık Mod desteği.
   - **PDF Raporları:** Her zaman *Print-First Light* (beyaz zemin, yüksek kontrastlı koyu mürekkep, mürekkep dostu renk dolguları, ekranda ve baskıda kusursuz okunabilirlik).
3. **Çift Katmanlı Bilgi Mimarisi (Sade Üst Yüzey + Tam Uzman Derinliği):**
   - Her hissenin en üstünde ve PDF'in ilk sayfasında finans bilgisi olmayan birinin **3 saniyede okuyabileceği Tek Birleşik Sonuç** yer alır: `POZİTİF / NÖTR / NEGATİF`, net `AL / BEKLE / SAT` kararı ve sade Türkçe **Artılar (+) / Eksiler (-)** listesi.
   - Bu sade katman hiçbir ileri düzey özelliği azaltmaz; tüm teknik indikatörler, pivotlar, backtest tabloları ve finansal oranlar hemen altında / uzman sekmelerinde eksiksiz sunulur.
   - Her teknik terimin (RSI, Sharpe, Max Drawdown, F/K vb.) yanında tek cümlelik *"Bu ne demek?"* sade Türkçe açıklama ipucu (tooltip) bulunur.
4. **Sinyal Dili (Yasal & Net):** Emir veren ifadeler (*"Hemen al"*) yerine nesnel, ölçülebilir etiketler (*"Birleşik Sonuç: Pozitif — AL (Teknik + Temel + Haber 78/100)"*).

---

## 2. Renk Sistemi (Design Tokens)

### 2.1. Web Arayüzü — Karanlık Tema (Varsayılan)

| Token | Hex | Kullanım Alanı |
|---|---|---|
| `--bg-canvas` | `#0B0F17` | Ana sayfa arka planı |
| `--bg-surface` | `#121826` | Kartlar, paneller, kenar çubuğu |
| `--bg-elevated` | `#1A2234` | Hover durumları, açılır menüler, aktif sekme |
| `--border-subtle` | `#243047` | Kart kenarlıkları, tablo ayırıcı çizgileri |
| `--text-primary` | `#F1F5F9` | Ana başlıklar, fiyatlar, temel rakamlar |
| `--text-secondary` | `#94A3B8` | Etiketler, tablo başlıkları, ikincil açıklamalar |
| `--text-muted` | `#64748B` | Zaman damgaları, dipnotlar, pasif öğeler |
| `--accent-brand` | `#3B82F6` | Ana eylem butonları (*PDF İndir*, aktif filtreler, odak halkası) |
| `--accent-ai` | `#8B5CF6` | Yapay zeka özet ve Boğa/Ayı analiz vurguları |

### 2.2. PDF Raporları — Baskıya Uygun Aydınlık Tema

| Token | Hex | Kullanım Alanı |
|---|---|---|
| `--pdf-bg` | `#FFFFFF` | Sayfa zemini |
| `--pdf-surface` | `#F8FAFC` | Özet kutuları, alternatif tablo satırları (zebra) |
| `--pdf-border` | `#E2E8F0` | Tablo ve kart çizgileri |
| `--pdf-ink` | `#0F172A` | Başlıklar, ana sayılar |
| `--pdf-ink-secondary` | `#475569` | Açıklamalar, eksen yazıları |
| `--pdf-brand` | `#1E3A8A` | Kurumsal rapor başlık şeridi ve bölüm numaraları |

### 2.3. Semantik Finansal Renkler (Web + PDF Ortak)

| Anlam | Ana Renk (Web) | Baskı Rengi (PDF) | Arka Plan Tonu |
|---|---|---|---|
| **Güçlü Al / Pozitif** | `#10B981` | `#047857` | `%12` opak yeşil |
| **Al / Hafif Pozitif** | `#34D399` | `#059669` | `%10` opak yeşil |
| **Nötr / Bekle** | `#F59E0B` | `#B45309` | `%12` opak kehribar |
| **Sat / Negatif** | `#F87171` | `#DC2626` | `%10` opak kırmızı |
| **Güçlü Sat / Risk** | `#EF4444` | `#B91C1C` | `%12` opak kırmızı |

> [!TIP]
> **Erişilebilirlik Kuralı:** Renk asla tek başına anlam taşımaz. Her pozitif/negatif değer mutlaka işaret (`+` / `-`), ok (`▲` / `▼`) veya metin etiketi (`AL` / `SAT`) ile birlikte gösterilir.

### 2.4. Grafik ve İndikatör Renk Standardı

Tüm web ve PDF grafiklerinde aynı indikatör her zaman aynı renkle çizilir (kullanıcı göz alışkanlığı için):

| Öğe | Renk | Stil |
|---|---|---|
| Yükseliş Mumu | `#10B981` | Dolu gövde |
| Düşüş Mumu | `#EF4444` | Dolu gövde |
| `EMA 20` | `#38BDF8` (Açık Mavi) | `1.5px` düz çizgi |
| `EMA 50` | `#F59E0B` (Kehribar) | `1.5px` düz çizgi |
| `EMA 200` | `#A855F7` (Mor) | `2px` düz çizgi |
| Bollinger Üst/Alt | `#64748B` | `1px` kesikli + `%8` dolgu |
| Destek Seviyesi | `#10B981` | Yatay kesikli çizgi + fiyat etiketi |
| Direnç Seviyesi | `#EF4444` | Yatay kesikli çizgi + fiyat etiketi |
| Benchmark (`XU100`/`SPY`) | `#94A3B8` | İnce kesikli karşılaştırma çizgisi |

---

## 3. Tipografi ve Sayısal Biçimlendirme

### 3.1. Yazı Tipleri
- **Başlık ve Arayüz Metinleri:** `Inter` (yedek: `system-ui, sans-serif`) — Türkçe karakter (`ğ, ü, ş, ı, İ, ö, ç`) desteği kusursuzdur.
- **Sayılar, Fiyatlar ve Tablolar:** `JetBrains Mono` veya `Inter` ile zorunlu `font-variant-numeric: tabular-nums;` — sütunlardaki ondalık virgüller her zaman alt alta hizalanır, canlı güncellemede rakamlar titremez.

### 3.2. Ölçek (Web & PDF)

| Rol | Web Boyutu | PDF Boyutu | Ağırlık |
|---|---|---|---|
| Hisse Kodu / Ana Başlık | `24px–28px` | `20pt` | `700` (Bold) |
| Bölüm Başlığı | `16px–18px` | `12pt` | `600` (SemiBold) |
| Büyük Fiyat / Ana KPI | `28px–32px` | `22pt` | `700` (`tabular-nums`) |
| Gövde Metni / AI Özeti | `14px` (`1.6` satır aralığı) | `9.5pt` (`1.45` satır aralığı) | `400` |
| Tablo Hücresi | `13px` | `8.5pt` | `500` (`tabular-nums`) |
| Dipnot / Yasal Uyarı | `11px–12px` | `7.5pt` | `400` |

### 3.3. Türkiye / Midas Finansal Biçimlendirme Kuralları

| Veri Türü | Kural | Doğru Örnek | Yanlış Örnek |
|---|---|---|---|
| **BIST Fiyatı** | Binlik `.`, ondalık `,`, sonda `₺` | `284,50 ₺` | `TRY 284.5` |
| **ABD Fiyatı** | Başta `\$`, ondalık `,` (veya tutarlı `.` — uygulama genelinde tek standart: Türkçe `,`) | `\$189,45` | `189.45 USD` |
| **Yüzde Değişim** | Her zaman işaretli, 2 ondalık | `+%12,40` / `-%3,15` | `12.4%` |
| **Çarpanlar** | 1–2 ondalık + `x` | `F/K: 14,2x` | `14.23412` |
| **Büyük Hacim / Değer** | Türkçe kısaltma (`Mn`, `Mr`, `Tr`) | `142,8 Mr ₺` / `\$2,84 Tr` | `142800000000` |
| **Tarih & Saat** | `GG.AA.YYYY SS:DD` + saat dilimi | `24.12.2026 14:30 TRT` | `12/24/26 2:30 PM` |
| **Eksik / Hesaplanamayan Veri** | Asla `NaN`, `null`, `0` yazma | `—` (ve tooltip: *"Veri sağlanamadı"*) | `NaN` / `0,00` |

---

## 4. Bileşen ve Yerleşim Kuralları (Web UI)

- **Grid & Boşluk:** `4px` tabanlı ölçek (`8px`, `12px`, `16px`, `24px`). Kart içi boşluk `16px–20px`, kartlar arası boşluk `16px`.
- **Köşe Yuvarlaklığı:** Kartlar `12px`, buton ve girdiler `8px`, rozetler (`AL`/`SAT`) `6px` veya tam yuvarlak (`9999px`).
- **Tablo Kuralları:**
  - Metin sütunları **sola**, sayısal sütunlar **sağa**, rozet sütunları **ortaya** hizalanır.
  - Uzun tablolarda başlık satırı sabit (`sticky`) kalır ve sütun başlıklarına tıklanarak sıralama yapılır.
- **Sinyal Rozetleri:** Sabit genişlikte, büyük harf, ince kenarlıklı (`GÜÇLÜ AL`, `AL`, `BEKLE`, `SAT`, `GÜÇLÜ SAT` + üst sonuç etiketi `POZİTİF / NÖTR / NEGATİF`).
- **Artılar (+) / Eksiler (-) Kartı:** Sol sütunda yeşil `+` işaretli güçlü yönler, sağ sütunda kırmızı `-` işaretli riskler; her madde en fazla 1–2 satır, sade Türkçe ve sonunda ilgili uzman bölümüne *"Detay →"* bağlantısı.
- **Haber Güven & Teyit Rozetleri:** Her haber kartında kaynak katmanı ve teyit durumu görünür:
  - `RESMİ (KAP / SEC)` — Koyu mavi/altın rozet (en yüksek güven)
  - `ANA AKIM TEYİTLİ` — Yeşilimsi gri rozet (en az 2 bağımsız kaynak)
  - `DERİN ARAŞTIRMA` — Mor rozet (aracı kurum / bağımsız analiz)
  - `TEK KAYNAK` — Kehribar uyarı rozeti (teyit bekleyen ikincil haber)
- **Durum Yönetimi (States):**
  - *Yükleniyor:* Dönen spinner yerine içerik şeklini taklit eden **Skeleton** iskeleti.
  - *Gecikmeli Veri:* Hisse başlığının yanında küçük, dürüst bir rozet: `15 dk gecikmeli` veya `Gün Sonu (EOD)`.
  - *Hata:* Teknik stack trace gösterilmez; kullanıcıya anlaşılır Türkçe açıklama + *"Tekrar Dene"* butonu sunulur.

---

## 5. PDF Rapor Tasarım Kuralları (A4 Standardı)

1. **Sayfa Boyutu & Kenar Boşlukları:** Standart **A4 Dikey** (`210mm × 297mm`); kenar boşlukları üst `16mm`, alt `16mm`, sol/sağ `14mm`.
2. **Sabit Üstbilgi (Header):** Sol üstte uygulama adı + rapor türü, sağ üstte hisse kodu ve analiz tarihi (Sayfa 1 kapak hariç tüm sayfalarda).
3. **Sabit Altbilgi (Footer):** Sol altta kısa yasal uyarı (*"Yatırım tavsiyesi değildir — Veri: [Kaynak / Tarih]"*), sağ altta `Sayfa X / Y`.
4. **Sayfa Kırılımı (Page-Break) Disiplini:**
   - Hiçbir grafik, KPI kartı veya kısa tablo sayfa ortasından bölünmez (`break-inside: avoid;`).
   - Bölüm başlığı tek başına sayfa sonunda kalamaz (`break-after: avoid;`).
   - Her ana bölüm mantıklı sayfa bloklarına oturur; boş sarkan yarım sayfalar engellenir.
5. **Grafik Kalitesi:** PDF içindeki tüm grafikler öncelikle **vektörel SVG** olarak gömülür (yakınlaştırınca piksel bozulması olmaz); ısı haritası veya yoğun mum grafikleri raster gerektirirse en az **300 DPI** üretilir.
6. **Dosya Adlandırma Standardı:** Otomatik, temiz ve sıralanabilir dosya adı:
   - Tek hisse: `THYAO_Kapsamli_Rapor_2026-12-24.pdf`
   - Karşılaştırma: `Karsilastirma_THYAO_PGSUS_2026-12-24.pdf`
   - Portföy: `Midas_Portfoy_Raporu_2026-12-24.pdf`

---

## 6. Mühendislik ve Mimari Kurallar

| Kural Alanı | Zorunlu İlke |
|---|---|
| **1. Tek Veri Sözleşmesi** | Frontend ve PDF motoru asla doğrudan `yfinance` veya harici API çağırmaz. Tüm veriler Python backend'deki `VeriSaglayici` arayüzü ve TTL önbellek katmanından geçer. |
| **2. Deterministik Hesaplama** | Tüm indikatörler, sinyal skorları, risk metrikleri ve backtest sonuçları yalnızca Python'da deterministik olarak hesaplanır ve birim testlerle doğrulanır. |
| **3. LLM Sınırı (Sıfır Halüsinasyon)** | Yapay zeka yalnızca doğrulanmış JSON analiz çıktısını alır; yeni sayı uyduramaz, kaynakta olmayan oran yazamaz. LLM erişilemezse uygulama ve PDF üretimi kesintisiz çalışmaya devam eder (AI bloğu zarifçe gizlenir). |
| **4. Backtest Dürüstlüğü** | Gelecekten veri sızdırma (*look-ahead bias*) yasaktır: sinyal kapanışta oluşur, işlem sonraki açılışta gerçekleşir. Midas komisyon varsayımları ve *Al-Tut* kıyaslaması her zaman görünür. |
| **5. Kur ve Birim Ayrımı** | Veritabanında ve API yanıtlarında para birimi (`TRY` / `USD`) her fiyat alanıyla açıkça taşınır; TL ve USD tutarlar kur dönüşümü yapılmadan asla toplanmaz. |
| **6. Türkçe Dil Standardı** | Arayüz, PDF şablonları, bildirimler ve kullanıcı hata mesajları doğal Türkçe yazılır; finansal yerleşik terimler (RSI, MACD, Sharpe, Max Drawdown) parantez içi kısa açıklamayla verilir. |
| **7. Yasal Uyumluluk** | Her PDF raporunda ve web analiz ekranında SPK mevzuatına uygun *"Bu içerik bilgilendirme amaçlıdır, yatırım danışmanlığı kapsamında değildir"* uyarısı zorunludur. |
| **8. Anti-Manipülasyon Haber Kuralı** | Haber toplayıcı yalnızca onaylı beyaz liste (resmi KAP/SEC, güvenilir finans medyası ve bağımsız araştırma kaynakları) üzerinden çalışır; sosyal medya söylentisi ve tıklama tuzağı kaynaklar içeri alınmaz. Tek kaynaklı ikincil haberler otomatik *"Tek Kaynak"* uyarısıyla işaretlenir ve bileşik skorda düşük ağırlık alır. |
| **9. Test & Kalite Kapısı** | İndikatör hesapları, sinyal konsensüsü, birleşik karar puanı, haber güven filtresi, backtest motoru ve PDF üretim akışı için otomatik birim/entegrasyon testleri yazılır; her yeni modül testle teslim edilir. |

---

## 7. Onay ve Sonraki Adım

Bu tasarım ve kural dokümanı ile [planlama_raporu.md](file:///C:/Users/Timucin/.gemini/antigravity/brain/5c3aaa3b-5018-4b2b-9d00-5d9c9b3b7ac8/planlama_raporu.md) birlikte geliştirme temelimizi oluşturuyor. Onaylamanızın ardından **Faz 1 (MVP)** kurulumuna geçebiliriz.
