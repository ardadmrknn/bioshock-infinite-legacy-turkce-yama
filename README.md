# BioShock Infinite: Legacy Edition Türkçe Yama

Windows Steam sürümü için DonanımHaber Türkçe Yama V2.0 uyarlaması. Ana oyunun V2.0 çevirisini kurar ve Legacy Edition’da değişen menüleri, ayarları ve dil anahtarlarını tamamlar. Desteklenen Steam yapısı **26635214**.

## Kurulum

1. [Releases](https://github.com/ardadmrknn/bioshock-infinite-legacy-turkce-yama/releases) sayfasından paketi indir ve bir klasöre çıkar. Python 3.10 veya daha yeni bir sürüm gerekir.
2. Oyunu kapat. V2.0 zaten kuruluysa `Kur.cmd` dosyasına çift tıkla.
3. Temiz oyun kurulumunda [DonanımHaber’in V2.0 arşivini](https://www.dropbox.com/s/5g789r4ci8k7hwl/Bioshock%20Infinite%20T%C3%BCrk%C3%A7e%20Yama%20V2.0.rar?dl=1) indir. RAR arşivini veya içindeki V2.0 EXE dosyasını `Kur.cmd` üzerine sürükle. Paketi okumak için WinRAR veya 7-Zip kullanılır.
4. Oyunu Steam’den İngilizce dil seçimiyle başlat. Çeviri oyunun `INT` dil kaynakları üzerinden yüklenir.

Kurulum, oyun sürümünü ve dil dosyalarını özetleriyle doğrular. V2.0 EXE dosyasının içinden metinleri arşiv olarak okur. Değişen dosyaların yedeği `%LOCALAPPDATA%\BioShockInfiniteLegacyTR\Yedekler` altında tutulur. Geri almak için oyun kapalıyken ilgili tarihli yedeğin içindekileri oyunun `XGame\Localization\INT` klasörüne kopyala.

Steam klasörü otomatik bulunamazsa komut satırından oyun yolunu belirt. Çıkardığın V2.0 `INT` klasörünü `--source-dir` ile verebilirsin. `--check` seçeneği kurulumu yazmadan doğrular.

```powershell
py -3 kur.py --game "D:\SteamLibrary\steamapps\common\BioShock Infinite" --check
py -3 kur.py --source-dir "D:\Bioshock V2.0\INT"
```

## Kapsam

- Ana oyunun 338 dosyalık V2.0 çevirisi.
- Legacy Edition’ın 297 eksik dil anahtarı ve 10 menü veya zorluk etiketi düzeltmesi.
- Önceden İngilizce kalan 85 ek arayüz, etkileşim ve altyazı satırı.

Resmî güncel ana oyun dil dosyalarına karşı anahtar kapsamı ve biçim belirteçleri doğrulandı. Oyun içi metinlerin tamamı baştan sona oynanarak dil ve bağlam açısından kontrol edilmedi. Burial at Sea ve diğer DLC çevirileri ayrı paketlerdir.

## Katkıda bulunanlar

Ana oyun çevirisi DonanımHaber topluluğunun 2013 tarihli V2.0 çalışmasıdır. [Orijinal forum konusu](https://forum.donanimhaber.com/bioshock-infinite-turkce-yama-v2-0-yayinda-link-ilk-mesajda--73559035)

- Proje sorumlusu Cem Binay
- Çevirmenler Kutluata Fatih Kibar, Cem Binay, Nejat B. Soydan, Erhan Karaçam, Eyüp Yağız Yücel, Yusuf Yıldırım, Emre Uluer, Metehan Çapacı, Hasan Yosun, Alper Şanlı ve Yunus Emre Uygun
- Test Burak Bayraktaroğlu
- V2.0 paketleme Emin Gören
- Legacy Edition uyarlaması Arda Demirkan

Bu depo kurulum aracını ve Legacy düzeltmelerini içerir. DonanımHaber çevirisi orijinal kaynaktan edinilir.
