# Arslanoğlu Group — Mobil Not & MEB Ortak Sınav Sistemi

Öğretmenlerin telefon üzerinden hızlı sınav notu girmesini, bulut üzerinden masaüstü uygulamasına aktarmasını, e-Okul'a güvenli biçimde yüklemesini ve MEB uyumlu Excel/PDF analiz raporları üretmesini sağlayan bütünleşik sistem.

## Bileşenler

- **`index.html`** — GitHub Pages üzerinden çalışan mobil web uygulaması (PWA):
  - **OYSS Sınav Programı Takip** Google E-Tablosu ile çok katmanlı kullanıcı doğrulama + çevrimdışı güvenli önbellek
  - Çift modlu not girişi: **Soru Bazlı Ortak Sınav** ve **Tek Puanlı Klasik / Seçmeli Sınav**
  - Öğrenci bazlı **Girdi / Girmedi** işaretleme (`0` puan ile `Girmedi` tam ayrımı)
  - Özel **Senkronizasyon Oda Kodu** (`?oda=XXXX` QR kod desteği)
  - Boyut sınırı olmadan (`PUT sync.json`) tek veya **çoklu şube** bulut aktarımı
  - Fiziksel klavye ve hızlı arama desteği

- **`sınavsistemi.py`** — PyQt6 tabanlı masaüstü yönetim merkezi:
  - Google E-Tablo üzerinden öğretmen doğrulama ve hızlı tablo erişimi
  - Şube bazlı MEB kazanım ve soru puanı şablonları + EDA kazanım ayrıştırma sihirbazı
  - e-Okul metin yapıştırma ile otomatik şube/öğrenci oluşturma
  - Büyük sınıflarda (40+ öğrenci) donmayı önleyen **asenkron parçalı e-Okul aktarım motoru** (iç içe tablo koruması, sınav sütunu seçici, `Girmedi` yönetimi, canlı ilerleme çubuğu ve eşleşmeyen öğrenci raporu)
  - Gecikmeli (debounced) otomatik JSON veritabanı kaydı
  - Resmî imzalı **Excel** ve **PDF** analiz raporları

## Kurulum ve Çalıştırma (Masaüstü)

```bash
pip install PyQt6 openpyxl qrcode[pil]
python3 sınavsistemi.py
```

## Canlı Mobil Uygulama

https://aliemrearslan.github.io/arslanoglu-not/
