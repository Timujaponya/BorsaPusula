# Sunucuda yayın

BorsaPusula'nın kendi oturum açması yoktur. Bu yüzden **hiçbir zaman doğrudan internete açılmaz**: özel bir ağda çalışır, önünde giriş isteyen bir ağ geçidi durur.

Kullanılan kurulum: `apps.timucin.site` panelini sunan servis, girişi ve panel kilidini denetledikten sonra `/apps/a/borsapusula` altındaki istekleri bu servise aktarır.

## İmaj

Kökteki `Dockerfile` web arayüzünü, Python arka ucunu ve PDF için Chromium'u tek imajda toplar. Dışarıya yalnız web sunucusu açılır (`PORT`, varsayılan 3000).

| Değişken | Değer | Ne işe yarar? |
|---|---|---|
| `NEXT_PUBLIC_KOK` | `/apps/a/borsapusula` | Yayınlandığı alt yol. Derleme sırasında okunur; değişirse yeniden derleyin. |
| `PORT` | `3000` | Web sunucusunun kapısı |
| `DINLE` | boş | Yalnız IPv6 olmayan ortamlarda `0.0.0.0` yazın |
| `VERI_DIZINI` | `/veri` | Portföy, raporlar ve önbellek. **Kalıcı disk buraya bağlanır**; bağlanmazsa her yayında silinir. |

`.env.example` içindeki diğer ayarlar da ortam değişkeni olarak verilebilir.

## Railway

1. Ağ geçidiyle aynı projede bu depodan bir servis açın. Alan adı **vermeyin**.
2. Yukarıdaki değişkenleri girin, `/veri` yoluna kalıcı disk bağlayın, tek kopya çalıştırın.
3. Sağlık denetimi yolu: `/apps/a/borsapusula/api/durum`.
4. Ağ geçidine `BORSAPUSULA_URL=http://<servis>.railway.internal:3000` ekleyin.

Alarmlar ve haftalık raporlar arka planda çalıştığı için servisin uykuya geçmesini (serverless) açmayın.

## Yerelde deneme

```bash
docker build --build-arg NEXT_PUBLIC_KOK= -t borsapusula .
docker run --rm -p 127.0.0.1:3000:3000 -e DINLE=0.0.0.0 -v borsapusula:/veri borsapusula
```
