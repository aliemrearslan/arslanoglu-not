# Arslanoğlu Group — Okul & Öğretmen Sınav Yönetim Platformu (v4)

Türkiye'deki MEB sınav sürecinin tamamını (**Hazırlık → Uygulama → Ölçme, e-Okul & Raporlama**) tek yerde toplayan, her öğretmen için tam izole çalışma alanı ve pastel-mat tasarım sunan masaüstü + mobil platform.

## 7 Modüllü Masaüstü Uygulaması (`sınavsistemi.py`)

1. **🏫 1. Şubelerim:** e-Okul metin yapıştırma ile sınıf havuzu (1 kez ekle, tüm sınavlarda kullan) + manuel öğrenci yönetimi.
2. **📝 2. Sınavlar & Kazanımlar:** Her sınava özel ayrı format (`Soru Bazlı` / `Tek Puanlı`), ayrı MEB kazanım & puan tablosu, `EDA'dan Çek` ve **Hazır MEB Kazanım Bankası**.
3. **✏️ 3. Not Girişi:** Hızlı klavye girişi, `Girdi / Girmedi` ve `0` puan ayrımı, boyut sınırsız çoklu şube bulut senkronizasyonu (`PUT sync.json`) ve QR kodlu özel oda kodu.
4. **🚀 4. e-Okul Aktarım:** Büyük sınıflarda (40–50+ öğrenci) donmayı önleyen, iç içe tablo korumalı, hedef sütun seçicili asenkron aktarım motoru.
5. **📊 5. Raporlar:** Canlı renk kodlu kazanım önizleme tablosu + **Grafikli MEB Analiz PDF** (5'lik not dilimi histogramı & kazanım çubuk grafiği), **Zümre Değerlendirme & Telafi Tutanağı PDF**, **Mazeret Sınavı Listesi PDF**, **Öğrenci Bireysel Karneleri PDF**, **2 Sınav Gelişim Karşılaştırma PDF**, imzalı Excel, **Tüm Sınavları Toplu Raporla** ve **OYSS İdare Özet Gönderimi**.
6. **🦋 6. Kelebek & Performans:** Aynı şubeden öğrencileri yan yana getirmeyen karma **Kelebek Oturma Planı** (Yoklama/İmza + Kapı Listesi + Oturma Planı PDF'leri) ve **Performans/Proje Rubrik Hesaplayıcı** (e-Okul aktarımlı).
7. **🖨️ 7. Sınav Kâğıdı & AI Stüdyosu:**
   - **Ders Kitabı Kütüphanesi:** PDF / DOCX / TXT ders kitaplarını kullanıcıya özel yerel bilgi tabanına kaydetme.
   - **Google Gemini API Entegrasyonu:** Ders kitabına dayalı otomatik adım adım **Cevap Anahtarı** ve **Puanlama Ölçeği (Rubrik)** üretimi + öğretmen düzenleme/onay ekranı.
   - **4'lü Baskı & Müdür Onay Paketi (Tek Klasör):**
     - `1_Sinav_Soru_Kitapcigi.pdf` *(Okul başlığı, öğrenci bilgi & puan kutuları, düzenli yazma satırları, sonda öğretmen adı)*
     - `2_Cevap_Anahtari.pdf`
     - `3_Puanlama_Olcegi_Rubrik.pdf`
     - `4_Mudur_Onay_ve_Uygunluk_Belgesi.pdf` *(Kazanım + cevap özeti + UYGUNDUR imza/mühür belgesi)*

## Mobil Web Uygulaması (`index.html`, PWA)
- Canlı Adres: https://aliemrearslan.github.io/arslanoglu-not/
- Kullanıcı bazlı izole `localStorage`, çoklu sınav desteği (`sinav_id`), **Türkçe Sesli Not Girişi (`🎙️ Sesli`)**, fiziksel klavye desteği ve OYSS Google E-Tablo canlı doğrulama.

## Kurulum & Paketleme

```bash
pip install PyQt6 openpyxl qrcode[pil] pypdf
python3 sınavsistemi.py
```

Tek dosya uygulama (`.app` / `.exe`) üretmek için:
```bash
pip install pyinstaller
python3 build_paket.py
```

Okul idaresi canlı takibi için `apps_script_idare.gs` dosyasını `OYSS SINAV PROGRAMI TAKİP` Google Tablosundaki *Uzantılar → Apps Script* bölümüne yapıştırıp Web Uygulaması olarak dağıtabilirsiniz.
