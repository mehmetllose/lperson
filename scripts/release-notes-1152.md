## Bildirimler düzeltildi

- **Personelden patrona fazla mesai onayı artık geliyor.** QR dışındaki girişlerde (uygulamadan giriş / patronun hızlı girişi) vardiya bitiş saati de kayda yazılıyor; sunucu bu kayda göre hatırlatma, fazla mesai sorusu ve otomatik çıkışı çalıştırıyor.
- **Otomatik çıkış garanti altına alındı.** Yanıt süresi dolduğunda çıkış, ilgili talep kaydı silinmiş veya onay akışı gecikmiş olsa bile planlanan bitiş saatiyle kapatılıyor.
- **Patronun Bildirimler sayfası ve cihaz bildirimleri** fazla mesai sorularını da gösteriyor; fazla mesai talebi Bekleyen talepler listesinde onaylanabilir.
- **Personelin Bildirimler sayfası** artık yalnız giriş/çıkışı değil, uygulamaya gelen tüm bildirimleri de listeliyor: talep sonuçları, vardiya hatırlatmaları, fazla mesai kararları, görev ve duyurular.
- **Bildirimler hesaba bağlı biriktirilir.** Uygulama kapalıyken gelen bildirimler de bir sonraki açılışta Bildirimler sayfasında görünür; cihaz değiştirince kaybolmaz.
- **Fazla Mesai filtresi** Bildirimler sayfasına eklendi; bildirime dokununca ilgili sayfa açılıyor.

Sunucu (Cloud Functions) tarafı bu sürümle birlikte yeniden yayınlandı.
