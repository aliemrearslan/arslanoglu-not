/**
 * ARSLANOĞLU GROUP — OYSS SINAV PROGRAMI TAKİP · CANLI İDARE TAKİP KÖPRÜSÜ
 *
 * Kurulum (1 Dakika):
 * 1. OYSS SINAV PROGRAMI TAKİP Google Tablosunu açın.
 * 2. Menüden: Uzantılar > Apps Script seçin.
 * 3. Bu dosyanın tüm içeriğini yapıştırıp Kaydet'e basın.
 * 4. Sağ üstten Dağıt > Yeni dağıtım > Tür: Web uygulaması seçin.
 *    - Yürütme: Ben (hesabınız)
 *    - Erişimi olanlar: Herkes
 * 5. Çıkan Web Uygulaması URL'sini kopyalayıp Arslanoğlu masaüstü uygulamasındaki
 *    "⚙️ Ayarlar > OYSS Google Apps Script Web App URL" alanına yapıştırın.
 */

function doPost(e) {
  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    let sheet = ss.getSheetByName("Idare_Sinav_Takip");
    if (!sheet) {
      sheet = ss.insertSheet("Idare_Sinav_Takip");
      sheet.appendRow([
        "Gonderim_Tarihi", "Kullanici", "Ogretmen", "Okul",
        "Ders", "Sinav", "Format", "Sube",
        "Toplam_Ogrenci", "Giren", "Girmedi", "Ortalama", "Durum"
      ]);
      sheet.getRange(1, 1, 1, 13).setFontWeight("bold").setBackground("#ECE7DD");
      sheet.setFrozenRows(1);
    }

    const veri = JSON.parse(e.postData.contents);
    const subeler = veri.subeler || [];

    subeler.forEach(function(s) {
      const durum = s.giren > 0 ? "Tamamlandi" : "Bekliyor";
      sheet.appendRow([
        veri.tarih || new Date().toISOString(),
        veri.kullanici || "",
        veri.ogretmen || "",
        veri.okul || "",
        veri.ders || "",
        veri.sinav || "",
        veri.formati || "",
        s.sube || "",
        s.toplam || 0,
        s.giren || 0,
        s.girmedi || 0,
        s.ortalama || 0,
        durum
      ]);
    });

    return ContentService
      .createTextOutput(JSON.stringify({ ok: true, eklenen_satir: subeler.length }))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService
      .createTextOutput(JSON.stringify({ ok: false, hata: String(err) }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}
