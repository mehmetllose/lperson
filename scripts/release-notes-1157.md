## Okuma maliyeti optimizasyonu

- Uygulama açılırken verilerin **iki kez** sunucudan okunmasına yol açan akış düzeltildi; artık canlı bağlantı kurulunca yalnız değişen veriler okunur.
- Arka plandan dönüşte ve ağ dalgalanmalarında gereksiz toplu okuma yapılmaz.
- Bildirim kuyruğunda biriken eski kayıtlar (14 günden eski) temizlendi; cihazdaki Bildirimler geçmişi korunur.
- Abonelik uzaktan yenilendiğinde engel ekranı kendiliğinden kalkar.
- Görünüm ve kullanım aynı; yalnızca Firebase okuma sayısı düşer.
