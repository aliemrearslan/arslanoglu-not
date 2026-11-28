# Arslanoğlu Group — Sınav & Mobil Not Yönetim Merkezi (v3)

Her öğretmen için tamamen izole çalışma alanı, sınav bazlı ayrı MEB kazanım tabloları, profesyonel pastel-mat arayüz ve büyük sınıflara dayanıklı e-Okul aktarım motoru sunan bütünleşik masaüstü + mobil not sistemi.

## Öne Çıkan Özellikler (v3)

- **Tam Kullanıcı İzolasyonu:** Her öğretmen (`OYSS SINAV PROGRAMI TAKİP` Google Tablosu üzerinden doğrulanır) kendi ayrı veritabanı (`~/Desktop/Arslanoglu_Veriler/veritabani_<kullanici>.json`), kendi kurum bilgileri, kendi şube havuzu ve kendi özel senkronizasyon oda koduyla açılır.
- **Sınav Bazlı Ayrı Kazanım Tabloları:** Her sınav kendi formatına (`Soru Bazlı` veya `Tek Puanlı`), kendi dahil şubelerine, kendi MEB kazanım/puan tablosuna (ve isteğe bağlı şubeye özel kazanımlara) ve kendi notlarına sahiptir.
- **Sadeleştirilmiş 5 Sekmeli Masaüstü Arayüzü (`sınavsistemi.py`):**
  1. `🏫 Şubelerim` — e-Okul'dan 1 kez şube/öğrenci ekle, tüm sınavlarda tekrar kullan
  2. `📝 Sınavlar & Kazanımlar` — Sınav oluştur/çoğalt ve her sınava özel kazanım tablosunu yönet (`EDA'dan Çek` dahil)
  3. `✏️ Not Girişi` — Hızlı klavye girişi, `Girdi / Girmedi` ve `0` puan ayrımı, anlık başarı yüzdeleri
  4. `🚀 e-Okul Aktarım` — İç içe tablo korumalı, donmayan asenkron parçalı aktarım motoru + hedef sütun seçici
  5. `📊 Raporlar` — Canlı KPI özet kartları + resmî imzalı Excel & PDF analiz raporları
- **Mobil Web Uygulaması (`index.html`, PWA):**
  - Kullanıcıya özel izole `localStorage` deposu ve çoklu sınav desteği (`sinav_id`)
  - Boyut sınırsız (`PUT sync.json`) çoklu şube bulut aktarımı ve QR kodla otomatik oda kodu eşleştirme
  - Arslanoğlu Group logosu ve göz yormayan pastel-mat not uygulaması tasarımı

## Kurulum (Masaüstü)

```bash
pip install PyQt6 openpyxl qrcode[pil]
python3 sınavsistemi.py
```

## Canlı Mobil Uygulama

https://aliemrearslan.github.io/arslanoglu-not/
