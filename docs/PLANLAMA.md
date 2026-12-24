# Borsa Analiz & PDF Raporlama Uygulaması — Detaylı Planlama Raporu

> [!IMPORTANT]
> **Ürün Vizyonu:** Midas ile birlikte kullanıldığında başka hiçbir analiz sitesine, grafik aracına veya Excel tablosuna ihtiyaç bırakmayan; **BIST + ABD (NASDAQ/NYSE)** hisselerini teknik, temel, geçmiş performans, backtest ve yapay zeka katmanlarıyla analiz edip **kurumsal kalitede PDF raporlar** üreten kişisel yatırım araştırma platformu.

---

## 1. Kapsam ve Ürün İlkeleri

| Boyut | Karar |
|---|---|
| **Hedef Piyasalar** | BIST (`.IS` uzantılı hisseler + `XU100`/`XU030`) ve ABD (`NASDAQ`/`NYSE` hisseleri + ETF'ler + `S&P 500`/`NASDAQ`) |
| **Platform** | Modern Web Uygulaması — **Çift Katmanlı Deneyim:** Hem finans bilgisi olmayanlar için tek ekranda **Pozitif/Negatif + Al/Bekle/Sat + Artılar/Eksiler** özeti, hem de ileri düzey kullanıcılar için tüm teknik/temel/backtest uzman ekranları |
| **Aracı Kurum Uyumu** | **Midas odaklı karar destek** — Midas'ın herkese açık emir API'si olmadığı için uygulama otomatik al-sat yapmaz; bunun yerine net al-sat sinyali, dinamik Stop-Loss/Take-Profit seviyeleri, Midas işlem maliyetiyle backtest ve Midas portföy/CSV takibi sunar |
| **Veri Mimarisi** | **Hibrit adaptör** — Başlangıçta sıfır maliyetli kaynaklar (`yfinance`, TCMB/kur, KAP/RSS/SEC); ileride tek konfigürasyonla canlı/ücretli API'ye (`Finnhub`, `Polygon`, `Matriks` vb.) geçiş |
| **Raporlama** | 4 farklı PDF şablonu: Tek Sayfa Özet, Kapsamlı Araştırma Raporu (6–8 sayfa), Karşılaştırmalı Rapor ve Midas Portföy Raporu |

---

## 2. Sistem Mimarisi ve Veri Akışı

Uygulama; hesaplama gücü ve finans kütüphaneleri için **Python (FastAPI)** arka ucu, akıcı grafik ve ekran deneyimi için **Next.js (React + TypeScript)** ön yüzü üzerine kurulur.

```mermaid
flowchart LR
    subgraph Sources["Veri Kaynakları (Hibrit Adaptör)"]
        YF["yfinance (BIST + ABD OHLCV & Temel)"]
        FX["Kur Verisi (USD/TRY)"]
        NEWS["Güvenilir Haber & Araştırma Toplayıcı (KAP / SEC / Medya / Aracı Kurum)"]
        PRO["İleri Faz: Canlı API (Finnhub / Polygon / Matriks)"]
    end

    subgraph Backend["Python / FastAPI Çekirdek"]
        CACHE["Önbellek & Yerel DB (SQLite / PostgreSQL)"]
        IND["İndikatör & Sinyal Motoru"]
        BT["Geçmiş Performans, Risk & Backtest Motoru"]
        FUND["Temel Analiz & Rakip Kıyaslama"]
        INTEL["Anti-Manipülasyon Haber & Duygu Motoru"]
        VERDICT["Birleşik Karar Motoru (Al/Bekle/Sat + Artı/Eksi)"]
        AI["LLM Sentez Katmanı (Sadece Hesaplanmış Veri)"]
        PDF["PDF Üretim Motoru (HTML/CSS + SVG -> PDF)"]
    end

    subgraph UI["Web Arayüzü (Next.js)"]
        DASH["Piyasa & Portföy Özeti"]
        DECISION["Tek Ekran Birleşik Sonuç (Basit Karar)"]
        CHART["İleri Düzey Hisse Detay & Grafikler"]
        NEWSUI["Güvenilir Haber & Analiz Ekranı"]
        SCAN["Hisse Tarayıcı & Backtest Lab"]
        REP["PDF Rapor Merkezi"]
    end

    Sources --> CACHE
    CACHE --> IND
    CACHE --> BT
    CACHE --> FUND
    CACHE --> INTEL
    IND --> VERDICT
    BT --> VERDICT
    FUND --> VERDICT
    INTEL --> VERDICT
    VERDICT --> AI
    VERDICT --> PDF
    IND --> PDF
    BT --> PDF
    FUND --> PDF
    INTEL --> PDF
    AI --> PDF
    Backend <--> UI
```

> [!TIP]
> **Halüsinasyon Koruması:** Yapay zeka (LLM) asla kendi başına fiyat, oran veya indikatör hesaplamaz. Önce Python motorları deterministik bir **Analiz JSON'u** üretir; LLM yalnızca bu doğrulanmış sayıları yorumlayarak Türkçe yönetici özeti ve Boğa/Ayı senaryoları yazar.

---

## 3. Teknoloji Yığını (Önerilen)

| Katman | Teknoloji | Neden Bu Seçim? |
|---|---|---|
| **Backend API** | Python 3.12 + FastAPI | Finansal hesaplama, veri bilimi ve PDF üretimi için en güçlü ekosistem; otomatik OpenAPI şeması |
| **Teknik & Sayısal Hesaplama** | `pandas`, `numpy`, `pandas-ta` (veya `ta-lib`), `scipy` | 100+ hazır indikatör, hızlı vektörel zaman serisi ve risk metrikleri |
| **Backtest Motoru** | `vectorbt` veya özel deterministik Python motoru | Midas komisyon/kayma kurallarını tam kontrolle modelleyebilmek için şeffaf Python motoru |
| **Veri Adaptörleri** | `yfinance` + TCMB EVDS/XML + SEC EDGAR / RSS | Başlangıçta sıfır API maliyeti; ortak `VeriSaglayici` arayüzü ile canlı API'ye hazır |
| **Veritabanı & Önbellek** | SQLite (başlangıç) → PostgreSQL (büyüyünce) + yerel Parquet/TTL önbellek | Kurulum zahmeti yok; fiyat geçmişini tekrar tekrar indirmeyi önler, hız kazandırır |
| **Frontend (Web)** | Next.js (React + TypeScript) + Tailwind CSS | Hızlı geliştirme, modern karanlık/aydınlık tema, güçlü tablo ve dashboard bileşenleri |
| **İnteraktif Grafikler** | TradingView Lightweight Charts + ECharts / Recharts | Mum grafikleri TradingView kalitesinde; ısı haritası ve portföy dağılımı için ECharts |
| **PDF Üretim Motoru** | Jinja2 HTML/CSS şablonu + yüksek çözünürlüklü SVG/PNG grafikler + **Playwright (Chromium PDF)** veya **WeasyPrint** | Dergi/kurumsal rapor kalitesinde tipografi, sayfa numaraları, sabit başlık/altbilgi ve kusursuz Türkçe karakter desteği |
| **Zamanlayıcı & Alarm** | APScheduler + Telegram Bot / E-posta (SMTP) | Haftalık otomatik PDF raporu ve indikatör alarmları |

---

## 4. Çekirdek Analiz Modülleri

### 4.1. Veri, Kur ve Endeks Katmanı
- **Zaman Dilimleri:** `15m`, `1h`, `4h`, `1D`, `1W`, `1M` (geçmiş derinliği 5–10 yıl).
- **Düzeltilmiş Fiyat (Adjusted OHLCV):** Temettü ve bedelsiz/bölünme etkileri arındırılmış gerçek getiri hesabı.
- **USD/TRY Kur Dönüşümü:**
  - ABD hisseleri için hem **USD getirisi** hem **TL getirisi** (kur katkısı ayrı gösterilir).
  - BIST hisseleri için **TL fiyatı** yanında **USD bazlı grafik** (enflasyon/kur karşısında reel değer takibi).
- **Benchmark Kıyaslama:** BIST hisseleri otomatik `XU100`, ABD hisseleri `SPY` (S&P 500) ve `QQQ` (NASDAQ 100) ile karşılaştırılır.

### 4.2. Teknik İndikatörler & Al-Sat Sinyal Motoru
Her hisse için tüm indikatörler hesaplanır ve **TradingView tarzı 3'lü konsensüs puanına** dönüştürülür:

1. **Trend & Hareketli Ortalamalar:** `SMA/EMA (10, 20, 50, 100, 200)`, `Supertrend`, `Ichimoku Bulutu`, `VWAP`, `Hull MA`, `ADX (14)` (trend gücü).
2. **Momentum & Osilatörler:** `RSI (14)`, `MACD (12, 26, 9)`, `Stochastic RSI`, `CCI (20)`, `Williams %R`, `Momentum`.
3. **Volatilite & Hacim:** `Bollinger Bantları (20, 2)`, `ATR (14)`, `OBV`, `Göreli Hacim (RVOL — olağandışı hacim tespiti)`.
4. **Destek / Direnç & Pivotlar:** Klasik, Fibonacci ve Camarilla pivot seviyeleri (`S3, S2, S1, P, R1, R2, R3`) + yerel tepe/dip kümelemesi ile otomatik destek/direnç bölgeleri.
5. **Çoklu Zaman Dilimi Konsensüs Skoru (`-100` ile `+100`):**
   - Osilatörler özeti (`Al / Nötr / Sat` adetleri)
   - Hareketli Ortalamalar özeti (`Al / Nötr / Sat` adetleri)
   - Genel Karar: **Güçlü Al / Al / Nötr / Sat / Güçlü Sat** (`1s`, `4s`, `Günlük`, `Haftalık` ayrı sütunlarda)
6. **Dinamik Risk / İşlem Planı (Midas İşlem Hazırlığı):**
   - `ATR(14)` ve en yakın destek/direnç bazlı önerilen **Giriş Bölgesi**, **Stop-Loss**, **Hedef 1 / Hedef 2** ve **Risk/Ödül (R/R)** oranı.

### 4.3. Geçmiş Fiyat, Risk & Strateji Backtest Motoru
- **Dönem Getirileri:** `1H`, `1A`, `3A`, `6A`, `YTD`, `1Y`, `3Y`, `5Y` + **5 Yıllık Aylık Getiri Isı Haritası** (mevsimsellik tespiti).
- **Risk & Düşüş Metrikleri:** Yıllıklandırılmış Volatilite, Beta (endekse göre), Sharpe Oranı, Sortino Oranı, **Maksimum Düşüş (Max Drawdown)** ve zirveden dibe / tekrar zirveye **toparlanma gün sayısı**.
- **Strateji Backtest Laboratuvarı:**
  - Hazır stratejiler: *EMA 20/50 Kesişimi*, *RSI Aşırı Satım/Alım*, *MACD + Trend Filtresi*, *Supertrend Takibi*, *Bollinger Ortalama Dönüş* + kullanıcı tanımlı kural birleştirici.
  - Çıktılar: Toplam getiri vs. **Al-Tut (Buy & Hold)** farkı, işlem sayısı, kazanma oranı (*win-rate*), kâr faktörü (*profit factor*), ortalama kazanç/kayıp, bakiye eğrisi (*equity curve*).
  - **Midas Maliyet Modeli:** ABD hisselerinde işlem başı sabit **\$1,50** komisyon, BIST hisselerinde yapılandırılabilir komisyon/kayma (*slippage*) oranı simülasyona doğrudan yansıtılır.
  - **Look-ahead Bias Koruması:** Sinyal mum kapanışında üretilir, işlem bir sonraki mum açılışında gerçekleştirilir.

### 4.4. Temel Analiz, Rakip Kıyaslama & Takvim
- **Finansal Sağlık Karnesi (0–100 Skor):**
  - *Değerleme:* `F/K`, `PD/DD`, `FD/FAVÖK`, `PEG`
  - *Kârlılık:* `Brüt Kâr Marjı`, `FAVÖK Marjı`, `Net Kâr Marjı`, `ROE`, `ROA`
  - *Borçluluk & Likidite:* `Net Borç / FAVÖK`, `Cari Oran`, `Borç / Özkaynak`
  - *Büyüme:* Yıllık ciro ve net kâr büyümesi
- **Sektör / Rakip Kıyaslama:** Seçilen hissenin aynı sektördeki 3–5 rakibiyle yan yana çarpan ve getiri tablosu.
- **Temettü & Kurumsal Takvim:** Son 5 yıl temettü verimi/geçmişi, yaklaşan bilanço tarihleri, BIST için KAP bildirim başlıkları / ABD için son haber akışı.

### 4.5. Tek Ekran Birleşik Karar Motoru ("Sade Sonuç" Katmanı)
Tüm ileri düzey analizler arka planda ve uzman ekranlarında eksiksiz korunurken, finans terminolojisi bilmeyen kullanıcının **3 saniyede net resim görmesi** için 4 ana motorun çıktısı tek bir karar ekranında birleştirilir:

- **Tek Büyük Sonuç:** **POZİTİF / NÖTR / NEGATİF** durumu + net **AL / BEKLE / SAT** (veya *Güçlü Al … Güçlü Sat*) bileşik kararı.
- **0–100 Bileşik Puan & 4 Sütun Trafik Işığı:**
  1. **Teknik Sinyal** (Yeşil / Sarı / Kırmızı)
  2. **Temel Sağlık** (Yeşil / Sarı / Kırmızı)
  3. **Geçmiş Risk & Backtest** (Yeşil / Sarı / Kırmızı)
  4. **Güvenilir Haber & Duygu** (Yeşil / Sarı / Kırmızı)
- **Artılar (+) ve Eksiler (-) Özeti:** Jargonsuz, doğrudan sebep-sonuç anlatan maddeler (ör. `+ Son 3 aydır yükseliş trendinde ve hacim destekliyor`, `- Kısa vadede hızlı yükseldiği için düzeltme riski taşıyor`, `+ Son KAP bilançosu kâr artışını teyit etti`).
- **Tek Tıkla Uzman Görünümüne Geçiş:** Her maddenin yanında *"Detayını Gör"* bağlantısı yer alır; isteyen kullanıcı anında ilgili ileri düzey grafik, indikatör veya bilanço tablosuna iner.

### 4.6. Güvenilir Haber, Araştırma & Anti-Manipülasyon İstihbarat Modülü
Kullanıcının yerine internetten haber ve analiz toplayan, **çok bilinen resmi/ana akım kaynaklarla az bilinen derin araştırma kaynaklarını harmanlayan** ancak manipülatif/tıklama tuzağı kaynakları sistematik olarak eleyen modül:

- **3 Katmanlı Beyaz Liste (Whitelist) Kaynak Mimarisi:**
  - **Katman 1 — Birincil Resmi Kaynaklar (En Yüksek Güven, Saf Veri):**
    - BIST: **KAP (Kamuyu Aydınlatma Platformu)** resmi bildirimleri, SPK bültenleri, TCMB açıklamaları.
    - ABD: **SEC EDGAR** dosyalamaları (`8-K`, `10-Q`, `10-K`, `Form 4` içeriden alım-satım), şirket resmi yatırımcı ilişkileri (IR) bültenleri, FED kararları.
  - **Katman 2 — Güvenilir Ana Akım Finans Medyası (Çok Bilinen):**
    - Küresel/ABD: Reuters, Bloomberg (başlık/akış), Financial Times, WSJ, CNBC, MarketWatch.
    - Türkiye/BIST: Bloomberg HT, Anadolu Ajansı Ekonomi, Nasıl Bir Ekonomi / Dünya, Foreks resmi akışı.
  - **Katman 3 — Az Bilinen Ama Derin & Bağımsız Araştırma Kaynakları (Harmanlanmış Derinlik):**
    - Kamuya açık aracı kurum şirket/sektör araştırma raporları (İş Yatırım, Garanti BBVA Yatırım, Yapı Kredi Yatırım, Ak Yatırım vb.), bağımsız bilanço analizleri, ABD tarafında Earnings Call (bilanço toplantısı) transkript özetleri ve kurumsal araştırma notları.
- **Anti-Manipülasyon Kalkanı:**
  - Sosyal medya dedikoduları, Telegram/forum pompalama (pump-and-dump) kanalları ve kimliği belirsiz tıklama tuzağı siteler **varsayılan olarak tamamen dışlanır**.
  - **Çapraz Teyit Kuralı:** Tek bir ikincil kaynaktan çıkan sansasyonel haberler otomatik *"Tek Kaynak — Düşük Güven"* etiketi alır; resmi bildirimle veya en az 2 bağımsız güvenilir kaynakla örtüşen haberler *"Teyitli"* olarak öne çıkarılır.
  - **Haber-Fiyat Çakıştırma:** Önemli KAP/SEC veya haber günleri fiyat grafiğine işaretlenir; böylece bir yükseliş/düşüşün **gerçek bir habere mi yoksa habersiz spekülatif harekete mi** dayandığı tek bakışta görülür.
- **Haber Analiz Çıktısı:** Her haber Türkçe özetlenir ve 4 etiketle puanlanır: **Duygu** (`Pozitif / Nötr / Negatif`), **Kaynak Katmanı** (`Resmi / Ana Akım / Derin Araştırma`), **Teyit Durumu** ve **Etki Ufku** (`Kısa Vade / Uzun Vade`).

### 4.7. Yapay Zeka (LLM) Yorum Katmanı
- **Türkçe Yönetici Özeti:** Teknik konsensüs + risk profili + temel karne + güvenilir haber akışı tek paragrafta sade dille sentezlenir.
- **Boğa vs. Ayı (Bull / Bear) Kartı:** 3 güçlü yön / yükseliş katalizörü ve 3 temel risk / dikkat noktası.
- **Sohbet / Karşılaştırma Asistanı:** *"THYAO ile PGSUS'u son 1 yılda kıyasla ve PDF çıkar"* veya *"Midas portföyümde son haftada olumsuz haber çıkan hisseler hangileri?"* gibi doğal dil sorguları.

---

## 5. PDF Rapor Tasarımı (Sayfa Sayfa Şablon)

Uygulama 4 farklı PDF şablonu üretir. Ana şablon olan **Kapsamlı Hisse Araştırma Raporu (6–8 Sayfa)** aşağıdaki düzende tasarlanır:

| Sayfa | Bölüm | İçerik ve Görseller |
|---|---|---|
| **Sayfa 1** | **Kapak & Tek Bakışta Sonuç Özeti** | Şirket/hisse başlığı, piyasa (BIST/ABD), son fiyat, USD & TL görünümü, **Büyük Birleşik Karar Kutusu** (`POZİTİF / NÖTR / NEGATİF` + `AL / BEKLE / SAT`), 4 sütun trafik ışığı (Teknik, Temel, Risk, Haber), **Artılar (+) / Eksiler (-)** kutusu ve AI Yönetici Özeti |
| **Sayfa 2** | **Fiyat Grafiği & İşlem Planı** | Yüksek çözünürlüklü Mum Grafiği (EMA 20/50/200 + Bollinger + Destek/Direnç + Hacim + Al/Sat işaretleri), ATR bazlı Stop-Loss / Hedef fiyat tablosu ve Risk/Ödül özeti |
| **Sayfa 3** | **Çoklu Zaman Dilimi Sinyal Tablosu** | `1s / 4s / 1G / 1H` sütunlarında tüm osilatör ve hareketli ortalama değerleri ile tek tek Al/Nötr/Sat kararları; Klasik & Fibonacci Pivot tablosu |
| **Sayfa 4** | **Geçmiş Performans, Kur & Risk** | Dönem getirileri tablosu, Hisse vs. Benchmark (`XU100` veya `S&P 500`) çizgi grafiği, **5 Yıllık Aylık Getiri Isı Haritası**, Volatilite / Beta / Sharpe / Sortino / Max Drawdown & toparlanma süresi tablosu |
| **Sayfa 5** | **Strateji Backtest Raporu** | Seçilen al-sat stratejisinin geçmiş simülasyonu: Bakiye eğrisi (Strateji vs. Al-Tut), Midas komisyonu sonrası net getiri, işlem sayısı, win-rate, en iyi/en kötü işlemler tablosu |
| **Sayfa 6** | **Temel Analiz & Rakip Kıyaslama** | Gelir/kâr trendi mini grafikleri, F/K, PD/DD, marj ve borçluluk karnesi, sektördeki 3–5 rakiple yan yana kıyaslama tablosu, temettü geçmişi |
| **Sayfa 7** | **Güvenilir Haberler, İstihbarat & Yasal Uyarı** | Kaynak katmanına göre ayrılmış (Resmi KAP/SEC, Ana Akım, Derin Araştırma) teyitli haber özetleri, genel Haber Duygu Skoru, yaklaşan bilanço/temettü tarihi, veri kaynağı & gecikme bilgisi, rapor üretim zaman damgası ve **SPK uyumlu yasal uyarı** (*"Bu rapor bilgilendirme amaçlıdır, yatırım danışmanlığı kapsamında değildir."*) |

Diğer 3 PDF şablonu aynı bileşenleri yeniden kullanır:
- **Tek Sayfa Özet (One-Pager):** Sayfa 1 + kompakt fiyat grafiği + temel oranlar + işlem planı.
- **Karşılaştırmalı Rapor (2–5 Hisse):** Normalize getiri grafiği, yan yana teknik sinyal & temel çarpan matrisi, AI kıyaslama özeti.
- **Midas Portföy Raporu:** Toplam değer (TL + USD), hisse/sektör/döviz dağılımı, konsantrasyon uyarısı (tek hisse >%25), portföy betası & Max Drawdown, tüm hisselerin güncel al-sat sinyal tablosu.

---

## 6. Web Uygulaması Ekranları

1. **Ana Panel (Dashboard):** Midas portföy özeti (TL/USD), BIST 100 / S&P 500 / USDTRY şeridi, izleme listesindeki en güçlü Al/Sat sinyalleri, günün en önemli teyitli haberleri ve son üretilen PDF raporları.
2. **Birleşik Sonuç & Hisse Detay Ekranı (Çift Katmanlı):**
   - **Üst / Varsayılan Katman — Tek Bakışta Sonuç:** Büyük **Pozitif / Nötr / Negatif** ve **AL / BEKLE / SAT** karar kartı, 4 sütunlu skor özeti, sade Türkçe **Artılar (+) ve Eksiler (-)** listesi, kısa AI özeti ve tek tıkla **"PDF Rapor İndir"**.
   - **İleri Düzey Uzman Katmanı (Sekmeli / Aşağı Akış):** TradingView tarzı interaktif mum grafiği, indikatör aç/kapa, çoklu zaman dilimi sinyal matrisi, pivot/destek-dirençler, risk/drawdown ve temel finansal tablolar (hiçbir uzman detay gizlenmez veya eksiltilmez).
3. **Güvenilir Haber & Analiz İstihbarat Ekranı:** Hisseler ve piyasalar için resmi (KAP/SEC), ana akım ve az bilinen derin araştırma kaynaklarından harmanlanmış haberler; kaynak katmanı & teyit filtresi, manipülasyon/tek-kaynak uyarısı, haber duygu grafiği ve Türkçe özet analizler.
4. **Hisse Tarayıcı (Screener):** BIST ve ABD hisselerinde hem basit (*"Pozitif + AL sinyalli hisseler"*) hem de ileri düzey teknik + temel çoklu filtreler (ör. *"RSI < 35 + EMA200 üzerinde + F/K < 15"*).
5. **Backtest Laboratuvarı:** Strateji seç/kur, tarih aralığı ve Midas komisyon ayarını ver, sonuç grafiğini gör ve PDF'e ekle.
6. **Midas Portföy & İzleme Listesi:** Manuel işlem girişi veya Midas ekstre/CSV aktarımı ile maliyet, kâr/zarar, kur etkisi ve portföy PDF raporu.
7. **Rapor Merkezi & Alarmlar:** Geçmişte üretilen tüm PDF'lerin arşivi, fiyat/indikatör/önemli KAP haber alarmları ve haftalık otomatik PDF zamanlayıcısı.

---

## 7. Fazlı Geliştirme Yol Haritası

Her faz kendi içinde **çalışan, kullanılabilir bir ürün** teslim eder:

```mermaid
flowchart TD
    F1["Faz 1: Çekirdek MVP\nBIST+ABD Veri, Temel İndikatörler,\nSinyal Skoru, Web Grafik & İlk PDF Raporu"]
    F2["Faz 2: Geçmiş Risk, Backtest & Temel Analiz\nMax Drawdown, Isı Haritası, Midas Maliyetli Backtest,\nFinansal Karne, Rakip Kıyaslama & 7 Sayfalık PDF"]
    F3["Faz 3: Midas Portföy, Tarayıcı & AI Katmanı\nPortföy/CSV Takibi, Hisse Tarayıcı (Screener),\nLLM Özet/Boğa-Ayı/Sohbet, Karşılaştırmalı & Portföy PDF"]
    F4["Faz 4: Otomasyon, Alarm & Canlı Veri\nFiyat/İndikatör Alarmları, Haftalık Otomatik PDF\n(Telegram/E-posta) ve Canlı API Adaptörleri"]

    F1 --> F2 --> F3 --> F4
```

| Faz | Teslimatlar | Tahmini Odak |
|---|---|---|
| **Faz 1 (MVP)** | Proje iskeleti (FastAPI + Next.js), hibrit veri adaptörü (`yfinance` + USD/TRY), temel indikatörler + **Birleşik Sonuç Kartı (Al/Bekle/Sat + Artı/Eksi)** + uzman grafik ekranı, **Tek Sayfa & Temel PDF** | İlk günden hisse arayıp hem sade sonucu hem uzman grafiğini görüp PDF indirme |
| **Faz 2** | 5 yıllık aylık ısı haritası, Sharpe/Sortino/Max Drawdown, **Midas maliyetli Backtest Laboratuvarı**, temel oranlar/karne, rakip kıyaslama, **tam 7 sayfalık araştırma PDF'i** | Derin analiz ve strateji doğrulama |
| **Faz 3** | **Güvenilir Haber & Anti-Manipülasyon İstihbarat Ekranı** (KAP/SEC + Ana Akım + Derin Araştırma), Midas portföy & CSV içe aktarım, **Hisse Tarayıcı (Screener)**, LLM Yönetici Özeti + doğal dil kıyaslama, Karşılaştırmalı & Portföy PDF | Midas dışında ek araç ve haber sitesi ihtiyacını tamamen sıfırlama |
| **Faz 4** | Fiyat/indikatör/kritik KAP alarmları, zamanlanmış haftalık PDF (Telegram/e-posta), isteğe bağlı canlı API adaptörü | Tam otonom takip |

---

## 8. Riskler ve Alınacak Önlemler

> [!WARNING]
> **Önemli Teknik ve Yasal Noktalar**
> - **Yasal Uyarı:** Her ekranda ve her PDF'in altbilgisinde SPK uyumlu *"Yatırım danışmanlığı kapsamında değildir"* uyarısı ve veri gecikme bilgisi standart olarak yer alır.
> - **Ücretsiz Veri Sınırları:** `yfinance` zaman zaman BIST temel verilerinde eksik alan döndürebilir veya hız sınırına (*rate limit*) takılabilir. Çözüm: Yerel önbellekleme (TTL), eksik alanlarda zarif geri dönüş (*graceful fallback*) ve veri adaptörü soyutlaması.
> - **Backtest Yanılgıları:** Geçmiş performans geleceği garanti etmez. Overfitting'i azaltmak için işlem maliyeti/kayma zorunlu tutulur ve sonuçlar her zaman *Al-Tut* kıyaslamasıyla birlikte gösterilir.
> - **Yapay Zeka Maliyeti & Doğruluk:** LLM yalnızca hesaplanmış özet JSON üzerinden çalıştığı için token maliyeti çok düşüktür ve sayı uydurma riski ortadan kalkar.

---

## 9. Kesinleşen Proje Kararları

| Karar | Seçim | Gerekçe |
|---|---|---|
| **Proje Adı & Konumu** | **BorsaPusula** — `C:\Users\Timucin\Documents\borsa-pusula` | Mevcut `araclar` deposundan bağımsız, temiz kendi deposu; Türkçe ve kurumsal ürün kimliğine uygun |
| **LLM Sağlayıcısı** | **Varsayılan: Gemini API** + modüler sağlayıcı arayüzü (OpenAI / Claude / yerel Ollama destekli) | Yüksek hız ve düşük maliyet; `.env` ile tek satırda sağlayıcı değiştirilebilir, API anahtarı yoksa PDF ve analiz kesintisiz çalışır |
| **Planın PDF Çıktısı** | Uygulamanın kendi HTML→PDF motoruyla uyumlu şablonda **PDF olarak da dışa aktarılabilir** | Hem planlama dokümanı elde hazır bulunur hem de ilk PDF şablon testi yapılmış olur |
