# BorsaPusula

BIST ve ABD hisseleri için Midas kullanıcısına yönelik kişisel analiz uygulaması. Bir hisseyi açtığınızda önce tek bir sonuç görürsünüz (POZİTİF / NÖTR / NEGATİF, AL / BEKLE / SAT ve 0–100 puan), altında ise bu sonucun dayandığı bütün uzman ekranları yer alır.

> Bu uygulama ve ürettiği raporlar bilgilendirme amaçlıdır, yatırım danışmanlığı kapsamında değildir. Uygulama emir göndermez.

## Kurulum

Gerekenler: [Python 3.12](https://www.python.org/downloads/) ve [Node.js 20.9+](https://nodejs.org).

**Windows (PowerShell)**

```powershell
git clone https://github.com/timujaponya/borsapusula.git
cd borsapusula
powershell -ExecutionPolicy Bypass -File .\baslat.ps1
```

**macOS / Linux**

```bash
git clone https://github.com/timujaponya/borsapusula.git
cd borsapusula
./baslat.sh
```

Betik ilk çalıştırmada paketleri ve PDF motorunu indirir, ardından uygulamayı açar: <http://127.0.0.1:3000>. İnternetsiz denemek için `.env` dosyasında `VERI_SAGLAYICI=demo` yapın; demo ekranları ve PDF'leri açıkça işaretlenir.

## Ekranlar

| Ekran | Ne yapar? |
|---|---|
| Panel | Endeksler, kur, izleme listesi, portföy özeti, haberler |
| Hisse | Birleşik karar, artılar ve eksiler, grafik, sinyal matrisi, pivotlar, risk, backtest, temel karne, rakipler, haberler |
| Haberler | Yalnız beyaz listedeki kaynaklar; teyit ve `TEK KAYNAK` rozetleri |
| Tarayıcı | Hazır listeler ve teknik + temel ölçütlerle arama |
| Backtest | Beş hazır strateji ve kendi kurallarınız; Midas maliyeti ve Al-Tut kıyası |
| Portföy | Elle giriş veya CSV/Excel aktarımı; TL ve dolar değer, kur katkısı |
| Raporlar | Dört PDF şablonu, arşiv, haftalık otomatik üretim |
| Alarmlar | Fiyat, RSI, karar değişimi ve kritik resmi bildirim uyarıları |

## Ayarlar

Bütün ayarlar kök dizindeki `.env` dosyasındadır; açıklamaları [.env.example](.env.example) içindedir. Değişiklikten sonra uygulamayı yeniden başlatın.

- **Yapay zeka:** `GEMINI_API_KEY` girildiğinde Türkçe özet ve başlık çevirisi açılır. `AI_SAGLAYICI` ile `openai` (bu seçenekte `AI_MODEL` da yazılmalıdır), `claude` veya `ollama` seçilebilir. Yapay zeka sayı hesaplamaz; metninde doğrulanmış veride bulunmayan bir sayı varsa metin reddedilir ve kural tabanlı özet gösterilir. Anahtar yoksa da her şey çalışır.
- **Midas maliyetleri:** ABD için işlem başına 1,50 dolar. BIST komisyonu varsayılan olarak %0, kayma %0,10 kabul edilir. Kendi hesabınızdaki oran farklıysa `BIST_KOMISYON_ORANI` değerini değiştirin.
- **Risksiz getiri:** Sharpe ve Sortino için kullanılır; faizler değiştikçe `RISKSIZ_TRY` ve `RISKSIZ_USD` değerlerini güncelleyin.

## Midas işlemlerini aktarma

Portföy ekranından CSV veya XLSX yükleyin. Sütun adları otomatik eşlenir; gerekli alanlar tarih, sembol, al/sat, adet ve fiyattır. Önce ön izleme görürsünüz. Aynı dosyayı yeniden yüklemek işlemleri çoğaltmaz. Dosyanız tanınmazsa aynı ekrandaki örnek şablonu kullanın.

## Bilinmesi gerekenler

- Yahoo Finance verisi gecikmelidir ve resmi bir hizmet güvencesi yoktur. Kaynağa ulaşılamazsa son kayıt "eski kayıt" uyarısıyla gösterilir.
- KAP bildirimleri kap.org.tr sitesinin belgelenmemiş uç noktalarından okunur; site değişirse uyarlama gerekebilir. Ulaşılamayan kaynaklar haber ekranında adıyla belirtilir.
- **ABD resmi bildirimleri (SEC) için bir adım gerekir:** SEC, otomatik isteklerde iletişim bilgisi ister. `.env` dosyasında `SEC_USER_AGENT=Ad Soyad eposta@ornek.com` yazın; bu bilgi yalnızca SEC'e gönderilir. Yazılmazsa SEC bölümü boş kalır, uygulamanın geri kalanı çalışır.
- FAVÖK, son dört çeyreğin esas faaliyet kârı ile amortismanının toplamıdır; dört çeyrek eksikse Yahoo'nun kendi değeri kullanılır.
- Alarmlar ve haftalık raporlar yalnızca uygulama açıkken çalışır.
- Uygulama tek kullanıcı içindir, oturum açma yoktur bu yüzden doğrudan internete açılmaz. Sunucuda yalnızca giriş isteyen bir ağ geçidinin arkasında çalıştırın: [Sunucuda yayın](docs/YAYIN.md).
- Portföy, önbellek ve raporlar `backend/veri_deposu` klasöründe tutulur; `.env` ve bu klasör depoya girmez. Yedek için bu klasörü kopyalayın.

## Geliştirme

```bash
# Arka uç (backend klasöründe)
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/ruff check .

# Web (frontend klasöründe)
npm run tip
npx playwright install chromium
npm run e2e
```

Tarayıcı testleri demo veriyle, geçici bir klasörde çalışır. Chromium başka bir yerdeyse `CHROMIUM_YOLU` değişkenini tanımlayın. Canlı geliştirme için arka ucu `uvicorn borsapusula.api.ana:app --reload`, web'i `npm run dev` ile başlatın.

**Başka bir veri kaynağı eklemek:** `backend/borsapusula/veri/arayuz.py` içindeki `VeriSaglayici` sınıfının `mumlar` ve `temel` yöntemlerini uygulayın, sınıfı `veri/servis.py` içindeki `SAGLAYICILAR` sözlüğüne ekleyin ve `.env` dosyasında `VERI_SAGLAYICI` değerini değiştirin.

Belgeler: [Sunucuda yayın](docs/YAYIN.md) · [Planlama](docs/PLANLAMA.md) · [Tasarım ve kurallar](docs/TASARIM_VE_KURALLAR.md)
