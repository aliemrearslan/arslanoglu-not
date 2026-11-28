import os
import json
import platform
import subprocess

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QSpinBox, QDoubleSpinBox, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QTabWidget, QDialog, QTextEdit, QSplitter, QListWidget, QListWidgetItem,
    QFrame, QCheckBox, QComboBox, QFileDialog, QInputDialog, QApplication
)
from PyQt6.QtCore import Qt, QMarginsF
from PyQt6.QtGui import QFont, QColor, QTextDocument, QPageSize, QPageLayout
from PyQt6.QtPrintSupport import QPrinter, QPrintPreviewWidget, QPrintDialog

from core.ayarlar import (
    gizli_ayarlari_yukle, gizli_ayarlari_kaydet, dosya_adi_temizle, normalize_tr_lower
)
from core.kelebek_motoru import (
    kelebek_dagit, kelebek_pdf_paketi_uret, VARSAYILAN_PERFORMANS_KRITERLERI
)
from core.meb_kazanim_bankasi import (
    MEB_KAZANIM_BANKASI, kazanim_ara, idare_ozet_gonder
)
from core.kitap_ve_ai import KitapKutuphanesi, gemini_cevap_ve_rubrik_uret
from core.sinav_kagidi_pdf import (
    sinav_hazirlik_paketi_uret, duzen_ayarlarini_al,
    kitapcik_html_uret, cevap_anahtari_html_uret, rubrik_html_uret, mudur_onay_html_uret,
    ab_kitapcigi_pdf_paketi_uret, bep_sinav_pdf_uret
)
from core.sinav_word_export import sinav_word_paketi_uret
from core.soru_bankasi import (
    SoruBankasi, b_kitapcigi_sirasi_olustur, b_kitapcigi_sorularini_olustur, bep_sorularini_hazirla
)
from core.veli_ve_arsiv import veli_mesajlari_uret


def _klasor_ac(yol):
    try:
        if platform.system() == "Darwin":
            subprocess.run(["open", yol])
        elif platform.system() == "Windows":
            os.startfile(yol)
    except Exception:
        pass


# =====================================================================
# 1. YEREL AYARLAR & GEMINI API / APPS SCRIPT PENCERESİ
# =====================================================================
def ac_ayarlar_penceresi(parent, raw_kullanici):
    ayarlar = gizli_ayarlari_yukle(raw_kullanici)
    d = QDialog(parent)
    d.setWindowTitle("Ayarlar — Google Gemini API & İdare Bağlantısı")
    d.setFixedWidth(520)
    d.setStyleSheet("""
        QDialog { background-color: #F5F2EB; }
        QLabel { color: #2B2E35; }
        QLineEdit, QComboBox { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 8px; padding: 9px; font-weight: 600; }
        QLineEdit:focus { border: 2px solid #A8833D; background-color: #FFFFFF; }
    """)
    lay = QVBoxLayout(d)
    lay.setContentsMargins(20, 18, 20, 18)
    lay.setSpacing(10)

    lbl_t = QLabel("<b>⚙️ Kişisel API ve Okul İdare Entegrasyon Ayarları</b>")
    lbl_t.setStyleSheet("color: #74561D; font-size: 13.5px;")
    lay.addWidget(lbl_t)

    bilgi = QLabel(
        "🔒 Bu ayarlar <b>yalnızca kendi bilgisayarınızda</b> (<code>Arslanoglu_Veriler/.ayarlar_*.json</code>) saklanır; "
        "GitHub'a veya başka kullanıcılara asla gönderilmez."
    )
    bilgi.setWordWrap(True)
    bilgi.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; border-radius: 8px; padding: 9px; font-size: 11px;")
    lay.addWidget(bilgi)

    lay.addWidget(QLabel("<b>🤖 Google Gemini API Anahtarı (Otomatik Cevap Anahtarı & Rubrik için):</b>"))
    ed_key = QLineEdit(ayarlar.get("gemini_api_key", ""))
    ed_key.setEchoMode(QLineEdit.EchoMode.Password)
    ed_key.setPlaceholderText("AIzaSy... (Google AI Studio'dan ücretsiz alabilirsiniz)")
    lay.addWidget(ed_key)

    lay.addWidget(QLabel("<b>Gemini Modeli:</b>"))
    cmb_model = QComboBox()
    cmb_model.addItems(["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"])
    idx = cmb_model.findText(ayarlar.get("gemini_model", "gemini-2.5-flash"))
    if idx != -1:
        cmb_model.setCurrentIndex(idx)
    lay.addWidget(cmb_model)

    lay.addWidget(QLabel("<b>📊 OYSS Google Apps Script Web App URL (İdare Canlı Takip için — isteğe bağlı):</b>"))
    ed_script = QLineEdit(ayarlar.get("apps_script_url", ""))
    ed_script.setPlaceholderText("https://script.google.com/macros/s/.../exec")
    lay.addWidget(ed_script)

    btn_row = QHBoxLayout()
    btn_kaydet = QPushButton("💾 Ayarları Güvenle Kaydet")
    btn_kaydet.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 10px; border-radius: 8px; border: none;")

    def kaydet():
        gizli_ayarlari_kaydet(raw_kullanici, {
            "gemini_api_key": ed_key.text().strip(),
            "gemini_model": cmb_model.currentText().strip(),
            "apps_script_url": ed_script.text().strip(),
        })
        QMessageBox.information(d, "Kaydedildi 🔒", "Kişisel API ve entegrasyon ayarlarınız güvenle kaydedildi.")
        d.accept()

    btn_kaydet.clicked.connect(kaydet)
    btn_row.addWidget(btn_kaydet)
    lay.addLayout(btn_row)
    d.exec()


# =====================================================================
# 2. HAZIR TYMM 9-12 & MEB ÖĞRENME ÇIKTISI / KAZANIM BANKASI PENCERESİ
# =====================================================================
def ac_meb_kazanim_bankasi_penceresi(parent, tekli_secim=False, varsayilan_filtre=""):
    """
    Seçilen MEB / TYMM 9-12 öğrenme çıktısı / kazanım metinlerinin listesini döndürür.
    tekli_secim=True olduğunda tek bir soru için hızlı seçim (çift tık destekli) açılır.
    """
    d = QDialog(parent)
    d.setWindowTitle("📚 TYMM (9-12) & MEB Öğrenme Çıktısı / Kazanım Bankası")
    d.setGeometry(130, 80, 880, 590)
    d.setStyleSheet("""
        QDialog { background-color: #F5F2EB; }
        QLabel { color: #2B2E35; }
        QLineEdit, QComboBox { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 7px; font-weight: 600; }
    """)
    lay = QVBoxLayout(d)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(10)

    bilgi_lbl = QLabel(
        "<b>🎯 TYMM 9–12 Din Kültürü ve Ahlak Bilgisi (2026)</b> ve diğer MEB derslerinin öğrenme çıktılarından "
        + ("bu soru için 1 kazanım seçin (çift tıklayabilirsiniz):" if tekli_secim else "birden fazla kazanım seçip sınava ekleyebilirsiniz:")
    )
    bilgi_lbl.setWordWrap(True)
    bilgi_lbl.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; border-radius: 8px; padding: 8px 10px; font-size: 11.5px;")
    lay.addWidget(bilgi_lbl)

    ust = QHBoxLayout()
    ust.addWidget(QLabel("<b>Ders / Sınıf:</b>"))
    cmb_ders = QComboBox()
    cmb_ders.addItem("Tümü")
    for k in MEB_KAZANIM_BANKASI.keys():
        cmb_ders.addItem(k)
    if varsayilan_filtre:
        nf = normalize_tr_lower(varsayilan_filtre)
        for i in range(1, cmb_ders.count()):
            t = normalize_tr_lower(cmb_ders.itemText(i))
            if nf in t or (("din" in nf or "dkab" in nf) and "din kültürü" in t):
                cmb_ders.setCurrentIndex(i)
                break
    ust.addWidget(cmb_ders, 3)

    ed_ara = QLineEdit()
    ed_ara.setPlaceholderText("🔍 Kod veya konu ara (örn: DKAB.9, iman, ibadet, ahlak, kader, tasavvuf)...")
    ust.addWidget(ed_ara, 3)
    lay.addLayout(ust)

    lst = QListWidget()
    lst.setSelectionMode(
        QListWidget.SelectionMode.SingleSelection if tekli_secim else QListWidget.SelectionMode.MultiSelection
    )
    lst.setWordWrap(True)
    lst.setStyleSheet("""
        QListWidget { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 8px; padding: 4px; font-size: 12px; }
        QListWidget::item { padding: 8px; border-bottom: 1px solid #ECE7DD; color: #2B2E35; }
        QListWidget::item:selected { background-color: #E5F0EA; color: #2D6246; font-weight: bold; }
    """)
    lay.addWidget(lst)

    def doldur():
        lst.clear()
        for ders, k in kazanim_ara(ed_ara.text(), cmb_ders.currentText()):
            it = QListWidgetItem(f"[{ders}]  {k}")
            it.setData(Qt.ItemDataRole.UserRole, k)
            lst.addItem(it)

    cmb_ders.currentIndexChanged.connect(doldur)
    ed_ara.textChanged.connect(doldur)
    doldur()

    secilenler = []
    btn_txt = "✅ Seçili Öğrenme Çıktısını Bu Soruya Ata" if tekli_secim else "✅ Seçili Kazanımları Aktif Sınava Ekle"
    btn_ekle = QPushButton(btn_txt)
    btn_ekle.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 11px; border-radius: 8px; border: none;")

    def onayla():
        for it in lst.selectedItems():
            secilenler.append(it.data(Qt.ItemDataRole.UserRole))
        if not secilenler:
            QMessageBox.warning(d, "Uyarı", "Listeden en az bir öğrenme çıktısı / kazanım seçin.")
            return
        d.accept()

    if tekli_secim:
        lst.itemDoubleClicked.connect(lambda _: onayla())

    btn_ekle.clicked.connect(onayla)
    lay.addWidget(btn_ekle)
    return secilenler if d.exec() == QDialog.DialogCode.Accepted else []


# =====================================================================
# 2B. CANLI BASKI ÖN İZLEME & SAYFA DÜZENLEME PENCERESİ (A4 GERÇEK ÖN İZLEME)
# =====================================================================
class BaskiOnizlemePenceresi(QDialog):
    def __init__(self, parent, kurum, sinav, sorular_detay, on_duzen_degisti=None, on_pdf_kaydet=None, on_word_kaydet=None):
        super().__init__(parent)
        self.kurum = kurum
        self.sinav = sinav
        self.sorular_detay = sorular_detay
        self.on_duzen_degisti = on_duzen_degisti
        self.on_pdf_kaydet = on_pdf_kaydet
        self.on_word_kaydet = on_word_kaydet
        self.duzen = duzen_ayarlarini_al(sinav.get("baski_duzeni"))
        self.aktif_belge_idx = 0

        self.setWindowTitle("👁️ Baskı Ön İzleme & Sayfa Düzenleme (Gerçek A4 Görünümü)")
        self.setGeometry(80, 45, 1180, 790)
        self.setStyleSheet("""
            QDialog { background-color: #F5F2EB; }
            QLabel { color: #2B2E35; }
            QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
                background-color: #FCFBF8; color: #2B2E35;
                border: 1.5px solid #DDD6C7; border-radius: 6px; padding: 4px 8px; font-weight: 700;
            }
        """)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)

        # Üst Satır 1: Belge Seçimi + Yakınlaştırma + Doğrudan Çıktı Butonları
        bar1 = QHBoxLayout()
        bar1.setSpacing(8)
        bar1.addWidget(QLabel("<b>📄 Önizlenen Belge:</b>"))
        self.cmb_belge = QComboBox()
        self.cmb_belge.addItems([
            "1. Sınav Soru Kitapçığı",
            "2. Cevap Anahtarı",
            "3. Puanlama Ölçeği (Rubrik)",
            "4. Müdür Onay ve Uygunluk Belgesi",
        ])
        self.cmb_belge.currentIndexChanged.connect(self._belge_degisti)
        bar1.addWidget(self.cmb_belge)

        btn_z_out = QPushButton("🔍−")
        btn_z_in = QPushButton("🔍+")
        btn_fit_p = QPushButton("📄 Sayfa")
        btn_fit_w = QPushButton("↔️ Genişlik")
        for b in (btn_z_out, btn_z_in, btn_fit_p, btn_fit_w):
            b.setStyleSheet("background-color: #ECE7DD; color: #2B2E35; border: 1px solid #CFC6B5; font-weight: bold; padding: 6px 9px; border-radius: 6px;")
            bar1.addWidget(b)

        bar1.addStretch()

        btn_yazdir = QPushButton("🖨️ Yazıcıdan Yazdır")
        btn_yazdir.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: 800; padding: 7px 12px; border-radius: 7px; border: none;")
        btn_yazdir.clicked.connect(self._yazdir)
        bar1.addWidget(btn_yazdir)

        btn_word = QPushButton("📝 Düzenlenebilir Word (.docx)")
        btn_word.setStyleSheet("background-color: #5278A3; color: #FCFBF8; font-weight: 800; padding: 7px 12px; border-radius: 7px; border: none;")
        btn_word.clicked.connect(self._word_kaydet)
        bar1.addWidget(btn_word)

        btn_pdf = QPushButton("🖨️ 4'lü PDF Paketi Kaydet")
        btn_pdf.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 7px 13px; border-radius: 7px; border: none;")
        btn_pdf.clicked.connect(self._pdf_kaydet)
        bar1.addWidget(btn_pdf)
        lay.addLayout(bar1)

        # Üst Satır 2: Canlı Sayfa Düzeni Ayarları (Anında ön izlemeyi yeniler)
        ayar_kart = QFrame()
        ayar_kart.setObjectName("onizlemeAyarKart")
        ayar_kart.setStyleSheet("QFrame#onizlemeAyarKart { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 8px; }")
        bar2 = QHBoxLayout(ayar_kart)
        bar2.setContentsMargins(10, 6, 10, 6)
        bar2.setSpacing(10)

        bar2.addWidget(QLabel("<b>Yazı (pt):</b>"))
        self.sp_pt = QDoubleSpinBox()
        self.sp_pt.setRange(8.0, 12.5)
        self.sp_pt.setSingleStep(0.5)
        self.sp_pt.setDecimals(1)
        self.sp_pt.setValue(float(self.duzen["yazi_boyutu"]))
        self.sp_pt.valueChanged.connect(self._ayar_degisti)
        bar2.addWidget(self.sp_pt)

        bar2.addWidget(QLabel("<b>Soru Aralığı:</b>"))
        self.sp_soru_aralik = QSpinBox()
        self.sp_soru_aralik.setRange(4, 24)
        self.sp_soru_aralik.setValue(int(self.duzen["soru_araligi"]))
        self.sp_soru_aralik.valueChanged.connect(self._ayar_degisti)
        bar2.addWidget(self.sp_soru_aralik)

        bar2.addWidget(QLabel("<b>Satır Yüksekliği:</b>"))
        self.sp_satir_h = QSpinBox()
        self.sp_satir_h.setRange(14, 30)
        self.sp_satir_h.setValue(int(self.duzen["satir_yuksekligi"]))
        self.sp_satir_h.valueChanged.connect(self._ayar_degisti)
        bar2.addWidget(self.sp_satir_h)

        bar2.addWidget(QLabel("<b>Süre:</b>"))
        self.ed_sure = QLineEdit(str(self.duzen.get("sinav_suresi") or "40 Dakika"))
        self.ed_sure.setFixedWidth(96)
        self.ed_sure.textChanged.connect(self._ayar_degisti)
        bar2.addWidget(self.ed_sure)

        self.chk_kazanim = QCheckBox("Soruların üstünde soluk kazanım göster")
        self.chk_kazanim.setChecked(bool(self.duzen["kazanim_goster"]))
        self.chk_kazanim.setStyleSheet("font-weight: 700; color: #74561D;")
        self.chk_kazanim.stateChanged.connect(self._ayar_degisti)
        bar2.addWidget(self.chk_kazanim)
        bar2.addStretch()
        lay.addWidget(ayar_kart)

        # Gerçek A4 Yazıcı & Ön İzleme Widget'ı
        self.printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        self.printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        self.printer.setPageMargins(QMarginsF(12, 12, 12, 12), QPageLayout.Unit.Millimeter)

        self.preview = QPrintPreviewWidget(self.printer, self)
        self.preview.paintRequested.connect(self._sayfayi_ciz)
        self.preview.setZoomMode(QPrintPreviewWidget.ZoomMode.FitToWidth)
        lay.addWidget(self.preview, 1)

        btn_z_out.clicked.connect(lambda: self.preview.zoomOut(1.15))
        btn_z_in.clicked.connect(lambda: self.preview.zoomIn(1.15))
        btn_fit_p.clicked.connect(self.preview.fitInView)
        btn_fit_w.clicked.connect(self.preview.fitToWidth)

    def _aktif_html(self):
        idx = self.aktif_belge_idx
        if idx == 0:
            return kitapcik_html_uret(self.kurum, self.sinav, self.sorular_detay, self.duzen)
        if idx == 1:
            return cevap_anahtari_html_uret(self.kurum, self.sinav, self.sorular_detay, self.duzen)
        if idx == 2:
            return rubrik_html_uret(self.kurum, self.sinav, self.sorular_detay, self.duzen)
        return mudur_onay_html_uret(self.kurum, self.sinav, self.sorular_detay, self.duzen)

    def _sayfayi_ciz(self, printer):
        doc = QTextDocument()
        doc.setHtml(self._aktif_html())
        doc.print(printer)

    def _belge_degisti(self, idx):
        self.aktif_belge_idx = idx
        self.preview.updatePreview()

    def _ayar_degisti(self):
        self.duzen = {
            "yazi_boyutu": round(self.sp_pt.value(), 1),
            "soru_araligi": self.sp_soru_aralik.value(),
            "satir_yuksekligi": self.sp_satir_h.value(),
            "kazanim_goster": self.chk_kazanim.isChecked(),
            "sinav_suresi": self.ed_sure.text().strip() or "40 Dakika",
        }
        if self.on_duzen_degisti:
            self.on_duzen_degisti(self.duzen)
        self.preview.updatePreview()

    def _yazdir(self):
        dlg = QPrintDialog(self.printer, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._sayfayi_ciz(self.printer)

    def _pdf_kaydet(self):
        if self.on_pdf_kaydet:
            self.on_pdf_kaydet()

    def _word_kaydet(self):
        if self.on_word_kaydet:
            self.on_word_kaydet()


# =====================================================================
# 2C. VELİ BİLGİLENDİRME MESAJI PENCERESİ (GRUP C)
# =====================================================================
def ac_veli_mesaj_penceresi(parent, kurum, sinav, sube_adi, ogrenciler, kazanimlar):
    d = QDialog(parent)
    d.setWindowTitle(f"💬 Veli Bilgilendirme Mesajları — {sube_adi}")
    d.setGeometry(130, 80, 860, 560)
    d.setStyleSheet("""
        QDialog { background-color: #F5F2EB; }
        QLabel { color: #2B2E35; }
        QComboBox, QTextEdit { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 7px; font-size: 12px; }
    """)
    lay = QVBoxLayout(d)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(10)

    ust = QHBoxLayout()
    ust.addWidget(QLabel("<b>Kategori:</b>"))
    cmb_kat = QComboBox()
    cmb_kat.addItem("🔴 50 Altı / Destek Gereken Öğrenciler", "dusuk")
    cmb_kat.addItem("🟡 Sınava Girmeyenler (Mazeret)", "girmedi")
    cmb_kat.addItem("🟢 Tüm Öğrenciler (Başarı Bildirimi)", "tumu")
    ust.addWidget(cmb_kat, 1)

    btn_tumu = QPushButton("📋 Tüm Listeyi Panoya Kopyala")
    btn_tumu.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: 800; padding: 7px 12px; border-radius: 7px; border: none;")
    ust.addWidget(btn_tumu)
    lay.addLayout(ust)

    sp = QSplitter(Qt.Orientation.Horizontal)
    lst = QListWidget()
    lst.setStyleSheet("""
        QListWidget { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 8px; padding: 4px; font-weight: 700; font-size: 12px; }
        QListWidget::item { padding: 8px; border-bottom: 1px solid #ECE7DD; color: #2B2E35; }
        QListWidget::item:selected { background-color: #2F333B; color: #F4E6C3; }
    """)
    sp.addWidget(lst)

    sag = QWidget()
    sl = QVBoxLayout(sag)
    sl.setContentsMargins(6, 0, 0, 0)
    sl.setSpacing(8)
    sl.addWidget(QLabel("<b>📱 WhatsApp / SMS Mesaj Metni (Düzenleyebilirsiniz):</b>"))
    txt = QTextEdit()
    sl.addWidget(txt)
    btn_tek = QPushButton("📋 Seçili Öğrencinin Mesajını Kopyala")
    btn_tek.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 10px; border-radius: 8px; border: none;")
    sl.addWidget(btn_tek)
    sp.addWidget(sag)
    sp.setSizes([280, 540])
    lay.addWidget(sp, 1)

    aktif_liste = []

    def yenile():
        aktif_liste.clear()
        lst.clear()
        txt.clear()
        kat = cmb_kat.currentData()
        aktif_liste.extend(veli_mesajlari_uret(kurum, sinav, sube_adi, ogrenciler, kazanimlar, kategori=kat))
        for m in aktif_liste:
            lst.addItem(f"{m['no']} — {m['ad_soyad']} ({m['not_metni']})")
        if aktif_liste:
            lst.setCurrentRow(0)
            txt.setPlainText(aktif_liste[0]["mesaj"])
        else:
            txt.setPlainText("Bu kategoride mesaj oluşturulacak öğrenci bulunamadı.")

    def secildi(r):
        if 0 <= r < len(aktif_liste):
            txt.setPlainText(aktif_liste[r]["mesaj"])

    def kopyala_tek():
        t = txt.toPlainText().strip()
        if t:
            QApplication.clipboard().setText(t)
            QMessageBox.information(d, "Kopyalandı 💬", "Veli bilgilendirme mesajı panoya kopyalandı; WhatsApp veya SMS'e yapıştırabilirsiniz.")

    def kopyala_tumu():
        if not aktif_liste:
            return
        metin = "\n\n" + ("-" * 42) + "\n\n"
        QApplication.clipboard().setText(metin.join(f"[{m['no']} - {m['ad_soyad']}]\n{m['mesaj']}" for m in aktif_liste))
        QMessageBox.information(d, "Kopyalandı 📋", f"<b>{len(aktif_liste)}</b> öğrenci için veli bilgilendirme mesajları panoya kopyalandı!")

    cmb_kat.currentIndexChanged.connect(yenile)
    lst.currentRowChanged.connect(secildi)
    btn_tek.clicked.connect(kopyala_tek)
    btn_tumu.clicked.connect(kopyala_tumu)
    yenile()
    d.exec()


# =====================================================================
# 3. SAYFA 6: KELEBEK SİSTEMİ & PERFORMANS RUBRİĞİ PANELİ (PAKET 2)
# =====================================================================
class KelebekVePerformansPaneli(QWidget):
    def __init__(self, ana_pencere):
        super().__init__()
        self.ana = ana_pencere
        self._salon_planlari = []
        self._kelebek_sube_chks = {}
        self._init_ui()

    def _init_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #DDD6C7; background-color: #FCFBF8; border-radius: 10px; }
            QTabBar::tab { background-color: #ECE7DD; color: #686E7A; font-weight: bold; padding: 9px 18px; font-size: 12.5px; border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 4px; border: 1px solid #DDD6C7; border-bottom: none; }
            QTabBar::tab:selected { background-color: #FCFBF8; color: #74561D; border-top: 2.5px solid #A8833D; }
        """)
        self.tabs.addTab(self._olustur_kelebek_sekmesi(), "🦋 Kelebek Oturma Planı && Yoklama")
        self.tabs.addTab(self._olustur_performans_sekmesi(), "⭐ Performans / Proje Rubriği && e-Okul")
        lay.addWidget(self.tabs)

    # --- KELEBEK SEKMESİ ---
    def _olustur_kelebek_sekmesi(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        ust_kart = QFrame()
        ust_kart.setObjectName("kelebekUstKart")
        ust_kart.setStyleSheet("""
            QFrame#kelebekUstKart { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 9px; }
            QFrame#kelebekUstKart QSpinBox { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 6px; padding: 4px 8px; font-weight: 700; min-width: 58px; }
        """)
        ul = QVBoxLayout(ust_kart)
        ul.setContentsMargins(12, 10, 12, 10)
        ul.setSpacing(10)

        sat1 = QHBoxLayout()
        sat1.setSpacing(10)
        lbl_s = QLabel("<b>🏫 Kelebek Dağıtımına Katılacak Şubeler:</b>")
        lbl_s.setStyleSheet("color: #74561D; border: none; background: transparent;")
        sat1.addWidget(lbl_s)
        self.kelebek_chk_lay = QHBoxLayout()
        self.kelebek_chk_lay.setSpacing(10)
        sat1.addLayout(self.kelebek_chk_lay)
        sat1.addStretch()
        ul.addLayout(sat1)

        sat2 = QHBoxLayout()
        sat2.setSpacing(10)
        lbl_sal = QLabel("<b>Salon:</b>")
        lbl_sal.setStyleSheet("border: none; background: transparent;")
        sat2.addWidget(lbl_sal)
        self.sp_salon_sayisi = QSpinBox()
        self.sp_salon_sayisi.setRange(1, 30)
        self.sp_salon_sayisi.setValue(2)
        sat2.addWidget(self.sp_salon_sayisi)

        lbl_kap = QLabel("<b>Kapasite:</b>")
        lbl_kap.setStyleSheet("border: none; background: transparent;")
        sat2.addWidget(lbl_kap)
        self.sp_salon_kap = QSpinBox()
        self.sp_salon_kap.setRange(6, 60)
        self.sp_salon_kap.setValue(24)
        sat2.addWidget(self.sp_salon_kap)

        btn_dagit = QPushButton("🦋 Kelebek Dağıt")
        btn_dagit.setStyleSheet("background-color: #7A6B99; color: #FCFBF8; font-weight: 800; padding: 8px 14px; border-radius: 7px; border: none;")
        btn_dagit.clicked.connect(self.kelebek_dagitimi_calistir)
        sat2.addWidget(btn_dagit)

        btn_pdf = QPushButton("📄 Yoklama, Kapı && Oturma Planı PDF")
        btn_pdf.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 8px 14px; border-radius: 7px; border: none;")
        btn_pdf.clicked.connect(self.kelebek_pdf_kaydet)
        sat2.addWidget(btn_pdf)
        sat2.addStretch()
        ul.addLayout(sat2)
        lay.addWidget(ust_kart)

        self.tablo_kelebek = QTableWidget(0, 5)
        self.tablo_kelebek.setHorizontalHeaderLabels(["Salon", "Sıra No", "Şube", "Okul No", "Adı Soyadı"])
        self.tablo_kelebek.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tablo_kelebek.setColumnWidth(0, 140)
        self.tablo_kelebek.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tablo_kelebek.setColumnWidth(1, 80)
        self.tablo_kelebek.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.tablo_kelebek.setColumnWidth(2, 90)
        self.tablo_kelebek.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.tablo_kelebek.setColumnWidth(3, 110)
        self.tablo_kelebek.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.tablo_kelebek.verticalHeader().setVisible(False)
        lay.addWidget(self.tablo_kelebek)
        return w

    def kelebek_dagitimi_calistir(self):
        secilen = [s for s, c in self._kelebek_sube_chks.items() if c.isChecked()]
        if not secilen:
            QMessageBox.warning(self, "Uyarı", "Kelebek dağıtımı için en az bir şube seçin (önce 1. Şubelerim sekmesinden şube ekleyin).")
            return
        salonlar = [(f"Salon {i + 1}", self.sp_salon_kap.value()) for i in range(self.sp_salon_sayisi.value())]
        self._salon_planlari = kelebek_dagit(secilen, self.ana.sinif_havuzu, salonlar)

        satirlar = []
        for sp in self._salon_planlari:
            for o in sp["ogrenciler"]:
                satirlar.append((sp["salon_adi"], str(o["sira_no"]), o["sube"], o["no"], o["ad_soyad"]))

        self.tablo_kelebek.setRowCount(len(satirlar))
        kalin = QFont(); kalin.setBold(True)
        for r, (sal, sno, sube, ono, ad) in enumerate(satirlar):
            for c, txt in enumerate([sal, sno, sube, ono, ad]):
                it = QTableWidgetItem(txt)
                if c < 4:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if c in (0, 2):
                    it.setFont(kalin)
                if c == 2:
                    it.setForeground(QColor("#74561D"))
                self.tablo_kelebek.setItem(r, c, it)

    def kelebek_pdf_kaydet(self):
        if not self._salon_planlari:
            self.kelebek_dagitimi_calistir()
        if not self._salon_planlari:
            return
        sinav = self.ana.aktif_sinav()
        baslik = self.ana.sinav_baslik(sinav) if sinav else "Ortak Yazılı Sınavı"
        klasor_ad = f"Kelebek_Planlari_{dosya_adi_temizle(baslik)}"
        hedef = os.path.join(os.path.expanduser("~/Desktop"), klasor_ad)
        dosyalar = kelebek_pdf_paketi_uret(self.ana.kurum, baslik, self._salon_planlari, hedef)
        QMessageBox.information(
            self, "Kelebek Paketi Hazır 🦋",
            f"3 resmî PDF dosyası masaüstüne kaydedildi:\n\n📁 <b>{klasor_ad}</b>\n"
            "• 1_Salon_Yoklama_Imza_Listeleri.pdf\n"
            "• 2_Salon_Kapi_Listeleri.pdf\n"
            "• 3_Kelebek_Oturma_Planlari.pdf"
        )
        _klasor_ac(hedef)

    # --- PERFORMANS / PROJE RUBRİĞİ SEKMESİ ---
    def _olustur_performans_sekmesi(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("<b>Şube:</b>"))
        self.cmb_perf_sube = QComboBox()
        self.cmb_perf_sube.setMinimumWidth(120)
        self.cmb_perf_sube.currentIndexChanged.connect(self._perf_tablosu_ciz)
        bar.addWidget(self.cmb_perf_sube)

        bar.addWidget(QLabel("<b>Hedef e-Okul Sütunu:</b>"))
        self.cmb_perf_sutun = QComboBox()
        self.cmb_perf_sutun.addItems(["1. Performans (Sütun 4)", "2. Performans (Sütun 5)", "1. Sütun", "2. Sütun", "3. Sütun"])
        bar.addWidget(self.cmb_perf_sutun)

        btn_tumu_tam = QPushButton("✨ Tümüne Tam Puan Doldur")
        btn_tumu_tam.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: bold; padding: 7px 12px; border-radius: 7px;")
        btn_tumu_tam.clicked.connect(self._perf_tam_puan_doldur)
        bar.addWidget(btn_tumu_tam)

        btn_eokul_perf = QPushButton("⚡ Performans Notlarını e-Okul Kodu Olarak Kopyala")
        btn_eokul_perf.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: 800; padding: 7px 14px; border-radius: 7px; border: none;")
        btn_eokul_perf.clicked.connect(self._perf_eokul_kopyala)
        bar.addWidget(btn_eokul_perf)
        bar.addStretch()
        lay.addLayout(bar)

        kriter_basliklar = ["Okul No", "Adı Soyadı"] + [f"{k['ad']} ({k['maks']}p)" for k in VARSAYILAN_PERFORMANS_KRITERLERI] + ["TOPLAM (100)"]
        self.tablo_perf = QTableWidget(0, len(kriter_basliklar))
        self.tablo_perf.setHorizontalHeaderLabels(kriter_basliklar)
        self.tablo_perf.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tablo_perf.verticalHeader().setVisible(False)
        self.tablo_perf.itemChanged.connect(self._perf_hucre_degisti)
        lay.addWidget(self.tablo_perf)
        return w

    def _perf_tablosu_ciz(self):
        sube = self.cmb_perf_sube.currentText()
        ogrler = self.ana.sinif_havuzu.get(sube, [])
        self.tablo_perf.blockSignals(True)
        self.tablo_perf.setRowCount(len(ogrler))
        kalin = QFont(); kalin.setBold(True)
        k_say = len(VARSAYILAN_PERFORMANS_KRITERLERI)
        for r, o in enumerate(ogrler):
            i0 = QTableWidgetItem(o["no"]); i0.setFlags(Qt.ItemFlag.ItemIsEnabled); i0.setTextAlignment(Qt.AlignmentFlag.AlignCenter); i0.setForeground(QColor("#74561D")); i0.setFont(kalin)
            i1 = QTableWidgetItem(o["ad_soyad"]); i1.setFlags(Qt.ItemFlag.ItemIsEnabled); i1.setFont(kalin)
            self.tablo_perf.setItem(r, 0, i0)
            self.tablo_perf.setItem(r, 1, i1)
            for c_i in range(k_say):
                ic = QTableWidgetItem("")
                ic.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tablo_perf.setItem(r, 2 + c_i, ic)
            it_top = QTableWidgetItem("0"); it_top.setFlags(Qt.ItemFlag.ItemIsEnabled); it_top.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            it_top.setBackground(QColor("#E5F0EA")); it_top.setForeground(QColor("#2D6246")); it_top.setFont(kalin)
            self.tablo_perf.setItem(r, 2 + k_say, it_top)
        self.tablo_perf.blockSignals(False)

    def _perf_hucre_degisti(self, item):
        k_say = len(VARSAYILAN_PERFORMANS_KRITERLERI)
        r = item.row()
        if item.column() < 2 or item.column() >= 2 + k_say:
            return
        maks = VARSAYILAN_PERFORMANS_KRITERLERI[item.column() - 2]["maks"]
        txt = item.text().strip()
        if txt.isdigit() and int(txt) > maks:
            self.tablo_perf.blockSignals(True)
            item.setText(str(maks))
            self.tablo_perf.blockSignals(False)
        toplam = 0
        for c_i in range(k_say):
            it = self.tablo_perf.item(r, 2 + c_i)
            if it and it.text().strip().isdigit():
                toplam += int(it.text().strip())
        self.tablo_perf.blockSignals(True)
        self.tablo_perf.item(r, 2 + k_say).setText(str(min(100, toplam)))
        self.tablo_perf.blockSignals(False)

    def _perf_tam_puan_doldur(self):
        k_say = len(VARSAYILAN_PERFORMANS_KRITERLERI)
        self.tablo_perf.blockSignals(True)
        for r in range(self.tablo_perf.rowCount()):
            for c_i, k in enumerate(VARSAYILAN_PERFORMANS_KRITERLERI):
                self.tablo_perf.item(r, 2 + c_i).setText(str(k["maks"]))
            self.tablo_perf.item(r, 2 + k_say).setText("100")
        self.tablo_perf.blockSignals(False)

    def _perf_eokul_kopyala(self):
        k_say = len(VARSAYILAN_PERFORMANS_KRITERLERI)
        paket = {}
        for r in range(self.tablo_perf.rowCount()):
            no = self.tablo_perf.item(r, 0).text().strip()
            top = self.tablo_perf.item(r, 2 + k_say).text().strip()
            if top.isdigit() and int(top) > 0:
                paket[no] = [int(top)]
        if not paket:
            QMessageBox.warning(self, "Uyarı", "Önce en az bir öğrenci için rubrik puanı girin.")
            return
        sutun_map = {0: 3, 1: 4, 2: 0, 3: 1, 4: 2}
        hedef_idx = sutun_map.get(self.cmb_perf_sutun.currentIndex(), 3)
        js = f"""(async function(){{const d={json.dumps(paket)};const idx={hedef_idx};let n=0;const setV=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')?.set;function run(doc){{if(!doc)return;doc.querySelectorAll('tr').forEach(r=>{{if(r.querySelector('table'))return;const ks=Array.from(r.querySelectorAll('input')).filter(i=>['text','number'].includes((i.type||'text').toLowerCase())&&!i.disabled&&!i.readOnly);if(!ks[idx])return;const cells=Array.from(r.children).filter(c=>c.tagName==='TD'||c.tagName==='TH');for(let c of cells.slice(0,4)){{const t=(c.innerText||'').trim();if(d[t]){{if(setV)setV.call(ks[idx],String(d[t][0]));else ks[idx].value=d[t][0];['input','change','blur'].forEach(e=>ks[idx].dispatchEvent(new Event(e,{{bubbles:true}})));n++;break;}}}}}});doc.querySelectorAll('iframe,frame').forEach(f=>{{try{{run(f.contentDocument||f.contentWindow.document)}}catch(e){{}}}});}}run(document);alert('🎉 '+n+' öğrencinin performans notu e-Okul kutularına yazıldı!');}})();"""
        QApplication.clipboard().setText(js)
        QMessageBox.information(self, "Kopyalandı 🚀", f"<b>{len(paket)}</b> öğrencinin performans rubrik notu e-Okul aktarım kodu olarak panoya kopyalandı!")

    def tazele(self):
        while self.kelebek_chk_lay.count():
            it = self.kelebek_chk_lay.takeAt(0)
            w_old = it.widget()
            if w_old:
                w_old.hide()
                w_old.setParent(None)
                w_old.deleteLater()
        self._kelebek_sube_chks = {}
        for s in sorted(self.ana.sinif_havuzu.keys()):
            c = QCheckBox(f"{s} ({len(self.ana.sinif_havuzu[s])})")
            c.setChecked(True)
            c.setStyleSheet("font-weight: 700; color: #2B2E35;")
            self.kelebek_chk_lay.addWidget(c)
            self._kelebek_sube_chks[s] = c

        onceki = self.cmb_perf_sube.currentText()
        self.cmb_perf_sube.blockSignals(True)
        self.cmb_perf_sube.clear()
        for s in sorted(self.ana.sinif_havuzu.keys()):
            self.cmb_perf_sube.addItem(s)
        idx = self.cmb_perf_sube.findText(onceki)
        if idx != -1:
            self.cmb_perf_sube.setCurrentIndex(idx)
        self.cmb_perf_sube.blockSignals(False)
        self._perf_tablosu_ciz()


# =====================================================================
# 4. SAYFA 7: DERS KİTABI + GEMINI AI + 4'LÜ SINAV KÂĞIDI & MÜDÜR ONAY STÜDYOSU (PAKET 4)
# =====================================================================
class SinavKagidiVeAIStudyoPaneli(QWidget):
    def __init__(self, ana_pencere):
        super().__init__()
        self.ana = ana_pencere
        self.kutuphane = KitapKutuphanesi(ana_pencere.raw_kullanici)
        self.soru_bankasi = SoruBankasi(ana_pencere.raw_kullanici)
        self._is_loading = False
        self._init_ui()

    def _init_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #DDD6C7; background-color: #FCFBF8; border-radius: 10px; }
            QTabBar::tab { background-color: #ECE7DD; color: #686E7A; font-weight: bold; padding: 9px 16px; font-size: 12px; border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 4px; border: 1px solid #DDD6C7; border-bottom: none; }
            QTabBar::tab:selected { background-color: #FCFBF8; color: #74561D; border-top: 2.5px solid #A8833D; }
        """)
        self.tabs.addTab(self._olustur_studyo_sekmesi(), "✍️ Soru Kâğıdı, AI && Baskı Stüdyosu")
        self.tabs.addTab(self._olustur_soru_bankasi_sekmesi(), "🗃️ Kişisel Soru Bankam")
        self.tabs.addTab(self._olustur_kitap_sekmesi(), "📚 Ders Kitabı Kütüphanesi")
        lay.addWidget(self.tabs)

    # --- KİŞİSEL SORU BANKASI SEKMESİ (GRUP B) ---
    def _olustur_soru_bankasi_sekmesi(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        ust = QHBoxLayout()
        ust.setSpacing(8)
        ust.addWidget(QLabel("<b>Ders:</b>"))
        self.cmb_banka_ders = QComboBox()
        self.cmb_banka_ders.addItem("Tümü")
        self.cmb_banka_ders.currentIndexChanged.connect(self._banka_listesini_doldur)
        ust.addWidget(self.cmb_banka_ders)

        self.ed_banka_ara = QLineEdit()
        self.ed_banka_ara.setPlaceholderText("🔍 Soru metni veya kazanım ara...")
        self.ed_banka_ara.textChanged.connect(self._banka_listesini_doldur)
        ust.addWidget(self.ed_banka_ara, 1)

        self.chk_banka_bep = QCheckBox("Sadece BEP")
        self.chk_banka_bep.stateChanged.connect(self._banka_listesini_doldur)
        ust.addWidget(self.chk_banka_bep)

        btn_gecmis = QPushButton("📥 Geçmiş Sınavdan Soru Çek")
        btn_gecmis.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: 800; padding: 7px 11px; border-radius: 7px;")
        btn_gecmis.clicked.connect(self._gecmis_sinavdan_soru_cek)
        ust.addWidget(btn_gecmis)

        btn_aktar = QPushButton("➕ Seçiliyi Aktif Sınava Ekle")
        btn_aktar.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 7px 12px; border-radius: 7px; border: none;")
        btn_aktar.clicked.connect(self._bankadan_sinava_ekle)
        ust.addWidget(btn_aktar)

        btn_sil = QPushButton("🗑️ Sil")
        btn_sil.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: bold; padding: 7px 10px; border-radius: 7px;")
        btn_sil.clicked.connect(self._bankadan_soru_sil)
        ust.addWidget(btn_sil)
        lay.addLayout(ust)

        self.tablo_banka = QTableWidget(0, 5)
        self.tablo_banka.setHorizontalHeaderLabels(["Ders", "Puan", "Kazanım / Öğrenme Çıktısı", "Soru Metni", "Etiket"])
        self.tablo_banka.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tablo_banka.setColumnWidth(0, 130)
        self.tablo_banka.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tablo_banka.setColumnWidth(1, 60)
        self.tablo_banka.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        self.tablo_banka.setColumnWidth(2, 260)
        self.tablo_banka.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tablo_banka.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.tablo_banka.setColumnWidth(4, 80)
        self.tablo_banka.verticalHeader().setVisible(False)
        self.tablo_banka.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo_banka.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.tablo_banka)
        return w

    def _banka_listesini_doldur(self):
        sonuclar = self.soru_bankasi.ara(
            sorgu=self.ed_banka_ara.text(),
            ders_filtre=self.cmb_banka_ders.currentText(),
            sadece_bep=self.chk_banka_bep.isChecked(),
        )
        self.tablo_banka.setRowCount(len(sonuclar))
        for r, s in enumerate(sonuclar):
            i0 = QTableWidgetItem(s.get("ders", ""))
            i0.setData(Qt.ItemDataRole.UserRole, s.get("id"))
            i1 = QTableWidgetItem(f"{s.get('puan', 10)}p"); i1.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            i2 = QTableWidgetItem(s.get("kazanim", ""))
            i3 = QTableWidgetItem(s.get("metin", "").replace("\n", " "))
            etiket = "🧩 BEP" if s.get("bep_uygun") else ("⭐ Bonus" if s.get("bonus") else "Standart")
            i4 = QTableWidgetItem(etiket); i4.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            for c, it in enumerate([i0, i1, i2, i3, i4]):
                self.tablo_banka.setItem(r, c, it)

    def _aktif_soruyu_bankaya_kaydet(self):
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        if row >= len(detay):
            return
        try:
            self.soru_bankasi.soru_ekle(sinav.get("ders", "Genel"), detay[row])
            self._banka_combo_tazele()
            QMessageBox.information(self, "Bankaya Kaydedildi 🗃️", f"Soru {row + 1}, kazanımı, cevabı ve rubriğiyle birlikte Kişisel Soru Bankanıza kaydedildi.")
        except Exception as e:
            QMessageBox.warning(self, "Uyarı", str(e))

    def _banka_combo_tazele(self):
        mevcut = self.cmb_banka_ders.currentText()
        self.cmb_banka_ders.blockSignals(True)
        self.cmb_banka_ders.clear()
        self.cmb_banka_ders.addItem("Tümü")
        for d in self.soru_bankasi.ders_listesi():
            self.cmb_banka_ders.addItem(d)
        idx = self.cmb_banka_ders.findText(mevcut)
        if idx != -1:
            self.cmb_banka_ders.setCurrentIndex(idx)
        self.cmb_banka_ders.blockSignals(False)
        self._banka_listesini_doldur()

    def _bankadan_sinava_ekle(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        r = self.tablo_banka.currentRow()
        if r < 0:
            QMessageBox.warning(self, "Uyarı", "Bankadan eklenecek soruyu seçin.")
            return
        sid = self.tablo_banka.item(r, 0).data(Qt.ItemDataRole.UserRole)
        hedef = next((s for s in self.soru_bankasi.sorular if s.get("id") == sid), None)
        if not hedef:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        yeni = dict(hedef)
        yeni["soru_no"] = len(detay) + 1
        detay.append(yeni)
        self._sinav_kazanimlarini_guncelle(sinav, detay)
        self.ana.veritabanini_kaydet(force=True)
        self.tazele(secili_satir=len(detay) - 1)
        self.tabs.setCurrentIndex(0)

    def _bankadan_soru_sil(self):
        r = self.tablo_banka.currentRow()
        if r < 0:
            return
        sid = self.tablo_banka.item(r, 0).data(Qt.ItemDataRole.UserRole)
        if sid:
            self.soru_bankasi.soru_sil(sid)
            self._banka_combo_tazele()

    def _gecmis_sinavdan_soru_cek(self):
        aktif = self.ana.aktif_sinav()
        if not aktif:
            QMessageBox.warning(self, "Uyarı", "Önce hedef sınavı oluşturun!")
            return
        diger_secenekler = []
        for sid, sv in self.ana.sinavlar.items():
            if sid == self.ana.aktif_sinav_id:
                continue
            if sv.get("soru_detaylari"):
                diger_secenekler.append((f"{sv.get('ders', '')} — {sv.get('sinav_adi', '')} ({len(sv['soru_detaylari'])} soru)", sid))
        if not diger_secenekler:
            QMessageBox.information(self, "Bilgi", "Sorusu girilmiş başka bir geçmiş sınav bulunamadı.")
            return
        etiketler = [x[0] for x in diger_secenekler]
        sec, ok = QInputDialog.getItem(self, "Geçmiş Sınavdan Soru Çek", "Hangi sınavın soruları kopyalansın?", etiketler, 0, False)
        if not ok:
            return
        kaynak_id = next(x[1] for x in diger_secenekler if x[0] == sec)
        kaynak_sorular = self.ana.sinavlar[kaynak_id].get("soru_detaylari", [])
        detay = self._soru_detaylarini_senkronla(aktif)
        for ks in kaynak_sorular:
            if ks.get("metin"):
                kopya = dict(ks)
                kopya["soru_no"] = len(detay) + 1
                detay.append(kopya)
        self._sinav_kazanimlarini_guncelle(aktif, detay)
        self.ana.veritabanini_kaydet(force=True)
        self.tazele(secili_satir=len(detay) - 1)
        self.tabs.setCurrentIndex(0)
        QMessageBox.information(self, "Sorular Aktarıldı 📥", "Geçmiş sınavdaki yazılı sorular aktif sınava eklendi.")

    # --- DERS KİTABI KÜTÜPHANESİ ---
    def _olustur_kitap_sekmesi(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        ust = QHBoxLayout()
        lbl = QLabel("<b>📚 Kayıtlı Ders Kitaplarınız (PDF / DOCX / TXT):</b>")
        lbl.setStyleSheet("color: #74561D; font-size: 13px;")
        ust.addWidget(lbl)
        ust.addStretch()

        btn_ekle = QPushButton("➕ Ders Kitabı Dosyası Ekle")
        btn_ekle.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; padding: 8px 14px; border-radius: 8px; border: none;")
        btn_ekle.clicked.connect(self.kitap_yukle)
        ust.addWidget(btn_ekle)

        btn_sil = QPushButton("🗑️ Seçili Kitabı Sil")
        btn_sil.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: bold; padding: 8px 14px; border-radius: 8px;")
        btn_sil.clicked.connect(self.kitap_sil)
        ust.addWidget(btn_sil)
        lay.addLayout(ust)

        self.tablo_kitaplar = QTableWidget(0, 5)
        self.tablo_kitaplar.setHorizontalHeaderLabels(["Kitap Adı", "Ders", "Format", "Boyut (KB)", "İndekslenen Bölüm"])
        self.tablo_kitaplar.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tablo_kitaplar.verticalHeader().setVisible(False)
        self.tablo_kitaplar.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        lay.addWidget(self.tablo_kitaplar)

        not_lbl = QLabel("💡 Yüklediğiniz ders kitapları yerel veritabanınızda indekslenir. Gemini AI ile cevap anahtarı üretirken ilgili ders kitabı bölümleri doğrudan bağlam olarak kullanılır.")
        not_lbl.setWordWrap(True)
        not_lbl.setStyleSheet("color: #686E7A; font-size: 11px; background-color: #F5F2EB; padding: 9px; border-radius: 8px;")
        lay.addWidget(not_lbl)
        return w

    def kitap_yukle(self):
        yol, _ = QFileDialog.getOpenFileName(
            self, "Ders Kitabı Seç", os.path.expanduser("~/Desktop"),
            "Ders Kitabı Dosyaları (*.pdf *.docx *.txt *.md);;Tüm Dosyalar (*)"
        )
        if not yol:
            return
        aktif = self.ana.aktif_sinav()
        vars_ders = aktif.get("ders", "Matematik") if aktif else "Matematik"
        ders, ok = QInputDialog.getText(self, "Ders Adı", "Bu kitap hangi derse ait?", text=vars_ders)
        if not ok:
            return
        try:
            k = self.kutuphane.kitap_ekle(yol, ders or vars_ders)
            self.tazele()
            QMessageBox.information(
                self, "Kitap Kaydedildi 📚",
                f"<b>{k['ad']}</b> veritabanınıza eklendi!\n\n"
                f"• İndekslenen metin bölümü: <b>{k['parca_sayisi']}</b>\n"
                "• PDF metni sınırlı olsa bile Gemini API doğrudan PDF dosyasını okuyabilir."
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Kitap eklenemedi: {e}")

    def kitap_sil(self):
        r = self.tablo_kitaplar.currentRow()
        if r < 0:
            return
        kid = self.tablo_kitaplar.item(r, 0).data(Qt.ItemDataRole.UserRole)
        if kid:
            self.kutuphane.kitap_sil(kid)
            self.tazele()

    # --- SORU KÂĞIDI, AI CEVAP ANAHTARI, BASKI ÖN İZLEME & 4'LÜ MÜDÜR ONAY STÜDYOSU ---
    def _olustur_studyo_sekmesi(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        # Üst Araç Çubuğu — Satır 1: Ders Kitabı + Gemini AI + API Ayarları
        ust_bar1 = QHBoxLayout()
        ust_bar1.setSpacing(8)
        ust_bar1.addWidget(QLabel("<b>📚 Ders Kitabı:</b>"))
        self.cmb_kaynak_kitap = QComboBox()
        self.cmb_kaynak_kitap.setMinimumWidth(190)
        ust_bar1.addWidget(self.cmb_kaynak_kitap)

        btn_ai = QPushButton("🤖 Gemini AI Cevap && Rubrik Üret")
        btn_ai.setStyleSheet("background-color: #7A6B99; color: #FCFBF8; font-weight: 800; padding: 7px 13px; border-radius: 8px; border: none;")
        btn_ai.clicked.connect(self.ai_cevap_anahtari_uret)
        ust_bar1.addWidget(btn_ai)

        btn_ayar = QPushButton("⚙️ API Ayarları")
        btn_ayar.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: bold; padding: 7px 11px; border-radius: 8px;")
        btn_ayar.clicked.connect(lambda: ac_ayarlar_penceresi(self, self.ana.raw_kullanici))
        ust_bar1.addWidget(btn_ayar)
        ust_bar1.addStretch()
        lay.addLayout(ust_bar1)

        # Üst Araç Çubuğu — Satır 2: Baskı Ön İzleme + Word + 4'lü PDF + A/B Kitapçığı + BEP
        ust_bar2 = QHBoxLayout()
        ust_bar2.setSpacing(6)

        btn_onizle = QPushButton("👁️ Baskı Ön İzleme")
        btn_onizle.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: 800; padding: 7px 11px; border-radius: 8px; border: none;")
        btn_onizle.clicked.connect(self.baski_onizleme_ac)
        ust_bar2.addWidget(btn_onizle)

        btn_word = QPushButton("📝 Word (.docx)")
        btn_word.setStyleSheet("background-color: #5278A3; color: #FCFBF8; font-weight: 800; padding: 7px 11px; border-radius: 8px; border: none;")
        btn_word.clicked.connect(self.word_paketi_uret)
        ust_bar2.addWidget(btn_word)

        btn_paket = QPushButton("🖨️ 4'lü PDF Paketi")
        btn_paket.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 7px 11px; border-radius: 8px; border: none;")
        btn_paket.clicked.connect(self.dortlu_baski_paketi_uret)
        ust_bar2.addWidget(btn_paket)

        btn_ab = QPushButton("🔀 A && B Kitapçığı")
        btn_ab.setStyleSheet("background-color: #EFEBF5; color: #5C4B7A; border: 1px solid #D3C8E6; font-weight: 800; padding: 7px 10px; border-radius: 8px;")
        btn_ab.clicked.connect(self.ab_kitapcigi_uret)
        ust_bar2.addWidget(btn_ab)

        btn_bep = QPushButton("🧩 BEP Sınavı")
        btn_bep.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: 800; padding: 7px 10px; border-radius: 8px;")
        btn_bep.clicked.connect(self.bep_sinavi_uret)
        ust_bar2.addWidget(btn_bep)

        ust_bar2.addStretch()
        self.lbl_toplam_puan = QLabel("<b>Toplam: 100 Puan</b>")
        self.lbl_toplam_puan.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; border-radius: 7px; padding: 5px 9px; font-size: 11px;")
        ust_bar2.addWidget(self.lbl_toplam_puan)
        lay.addLayout(ust_bar2)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Sol Panel: Sınav Soruları Listesi + Ekle / Sil / Sıra Taşı + Puan Dağıtım Araçları
        sol_panel = QWidget()
        sol_lay = QVBoxLayout(sol_panel)
        sol_lay.setContentsMargins(0, 0, 4, 0)
        sol_lay.setSpacing(5)

        sol_btn_row = QHBoxLayout()
        sol_btn_row.setSpacing(4)
        btn_soru_ekle = QPushButton("➕ Ekle")
        btn_soru_ekle.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: 800; padding: 5px 6px; border-radius: 6px; font-size: 11px;")
        btn_soru_ekle.clicked.connect(self._soru_ekle)
        sol_btn_row.addWidget(btn_soru_ekle)

        btn_soru_sil = QPushButton("🗑️ Sil")
        btn_soru_sil.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: 800; padding: 5px 6px; border-radius: 6px; font-size: 11px;")
        btn_soru_sil.clicked.connect(self._soru_sil)
        sol_btn_row.addWidget(btn_soru_sil)

        btn_yukari = QPushButton("⬆️")
        btn_yukari.setToolTip("Seçili soruyu yukarı taşı")
        btn_yukari.setStyleSheet("background-color: #ECE7DD; color: #2B2E35; border: 1px solid #CFC6B5; font-weight: bold; padding: 5px 7px; border-radius: 6px;")
        btn_yukari.clicked.connect(lambda: self._soru_tasi(-1))
        sol_btn_row.addWidget(btn_yukari)

        btn_asagi = QPushButton("⬇️")
        btn_asagi.setToolTip("Seçili soruyu aşağı taşı")
        btn_asagi.setStyleSheet("background-color: #ECE7DD; color: #2B2E35; border: 1px solid #CFC6B5; font-weight: bold; padding: 5px 7px; border-radius: 6px;")
        btn_asagi.clicked.connect(lambda: self._soru_tasi(1))
        sol_btn_row.addWidget(btn_asagi)
        sol_lay.addLayout(sol_btn_row)

        sol_puan_row = QHBoxLayout()
        sol_puan_row.setSpacing(4)
        btn_esitle = QPushButton("⚖️ 100'e Eşitle")
        btn_esitle.setToolTip("100 puanı normal sorulara eşit dağıt")
        btn_esitle.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: 800; padding: 5px 6px; border-radius: 6px; font-size: 10.5px;")
        btn_esitle.clicked.connect(self._puanlari_yuze_esitle)
        sol_puan_row.addWidget(btn_esitle)

        btn_kalan = QPushButton("🎯 Kalanı Ekle")
        btn_kalan.setToolTip("100'e eksik/fazla puanı seçili soruya tamamla")
        btn_kalan.setStyleSheet("background-color: #E6EEF6; color: #34577D; border: 1px solid #BFD2E6; font-weight: 800; padding: 5px 6px; border-radius: 6px; font-size: 10.5px;")
        btn_kalan.clicked.connect(self._kalan_puani_tamamla)
        sol_puan_row.addWidget(btn_kalan)
        sol_lay.addLayout(sol_puan_row)

        self.lst_sorular = QListWidget()
        self.lst_sorular.setStyleSheet("""
            QListWidget { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 8px; padding: 4px; font-weight: 700; font-size: 11.5px; }
            QListWidget::item { padding: 8px; border-radius: 6px; margin-bottom: 3px; color: #2B2E35; }
            QListWidget::item:selected { background-color: #2F333B; color: #F4E6C3; }
        """)
        self.lst_sorular.currentRowChanged.connect(self._soru_secildi)
        sol_lay.addWidget(self.lst_sorular)
        splitter.addWidget(sol_panel)

        # Sağ: Seçili Sorunun Editörü (Kazanım Seçici + Puan + Bonus/BEP + Metin + Cevap + Rubrik)
        sag = QFrame()
        sag.setObjectName("studyoSagKart")
        sag.setStyleSheet("""
            QFrame#studyoSagKart { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 10px; }
            QFrame#studyoSagKart QTextEdit, QFrame#studyoSagKart QLineEdit, QFrame#studyoSagKart QSpinBox { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 6px; font-size: 12px; }
        """)
        sl = QVBoxLayout(sag)
        sl.setContentsMargins(14, 10, 14, 10)
        sl.setSpacing(6)

        ust_s = QHBoxLayout()
        ust_s.setSpacing(7)
        self.lbl_aktif_soru = QLabel("<b>Soru Editörü</b>")
        self.lbl_aktif_soru.setStyleSheet("color: #74561D; font-size: 13px; border: none; background: transparent;")
        ust_s.addWidget(self.lbl_aktif_soru)
        ust_s.addStretch()

        lbl_puan = QLabel("<b>Puan:</b>")
        lbl_puan.setStyleSheet("border: none; background: transparent;")
        ust_s.addWidget(lbl_puan)
        self.sp_soru_puan = QSpinBox()
        self.sp_soru_puan.setRange(1, 100)
        self.sp_soru_puan.setValue(10)
        self.sp_soru_puan.setFixedWidth(60)
        self.sp_soru_puan.valueChanged.connect(self._soru_icerigi_degisti)
        ust_s.addWidget(self.sp_soru_puan)

        lbl_sat = QLabel("<b>Satır:</b>")
        lbl_sat.setStyleSheet("border: none; background: transparent;")
        ust_s.addWidget(lbl_sat)
        self.sp_cevap_satir = QSpinBox()
        self.sp_cevap_satir.setRange(1, 14)
        self.sp_cevap_satir.setValue(5)
        self.sp_cevap_satir.setFixedWidth(52)
        self.sp_cevap_satir.valueChanged.connect(self._soru_icerigi_degisti)
        ust_s.addWidget(self.sp_cevap_satir)

        self.chk_soru_bonus = QCheckBox("Bonus")
        self.chk_soru_bonus.setToolTip("100 puan tavanına ek bonus soru olarak işaretle")
        self.chk_soru_bonus.setStyleSheet("font-weight: 700; color: #74561D; background: transparent;")
        self.chk_soru_bonus.stateChanged.connect(self._soru_icerigi_degisti)
        ust_s.addWidget(self.chk_soru_bonus)

        self.chk_soru_bep = QCheckBox("BEP")
        self.chk_soru_bep.setToolTip("Bu soruyu BEP (Kaynaştırma) sınav kâğıdına dahil et")
        self.chk_soru_bep.setStyleSheet("font-weight: 700; color: #2D6246; background: transparent;")
        self.chk_soru_bep.stateChanged.connect(self._soru_icerigi_degisti)
        ust_s.addWidget(self.chk_soru_bep)

        btn_gorsel = QPushButton("🖼️ Görsel")
        btn_gorsel.setStyleSheet("background-color: #E6EEF6; color: #34577D; border: 1px solid #BFD2E6; font-weight: bold; padding: 5px 8px; border-radius: 7px;")
        btn_gorsel.clicked.connect(self._soru_gorsel_sec)
        ust_s.addWidget(btn_gorsel)

        btn_bankaya = QPushButton("💾 Bankaya")
        btn_bankaya.setToolTip("Bu soruyu Kişisel Soru Bankasına kaydet")
        btn_bankaya.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: bold; padding: 5px 8px; border-radius: 7px;")
        btn_bankaya.clicked.connect(self._aktif_soruyu_bankaya_kaydet)
        ust_s.addWidget(btn_bankaya)
        sl.addLayout(ust_s)

        # HER SORU İÇİN ÖĞRENME ÇIKTISI / KAZANIM SEÇİCİ (TYMM 9-12 & MEB)
        l_kaz = QLabel("<b>🎯 Öğrenme Çıktısı / Kazanım</b> <span style='color:#7E838F; font-size:11px;'>(Yazılı kâğıdında sorunun üstünde soluk renkte görünür)</span>:")
        l_kaz.setStyleSheet("border: none; background: transparent;")
        sl.addWidget(l_kaz)

        kaz_row = QHBoxLayout()
        kaz_row.setSpacing(6)
        self.ed_soru_kazanim = QLineEdit()
        self.ed_soru_kazanim.setPlaceholderText("TYMM 9–12 / MEB öğrenme çıktısını seçin veya yazın (örn: DKAB.9.1.1...)")
        self.ed_soru_kazanim.textChanged.connect(self._soru_icerigi_degisti)
        kaz_row.addWidget(self.ed_soru_kazanim, 1)

        btn_kaz_sec = QPushButton("📚 TYMM 9–12 / MEB Seç")
        btn_kaz_sec.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1.5px solid #DCC89B; font-weight: 800; padding: 6px 12px; border-radius: 7px;")
        btn_kaz_sec.clicked.connect(self._soru_kazanim_sec)
        kaz_row.addWidget(btn_kaz_sec)
        sl.addLayout(kaz_row)

        l1 = QLabel("<b>1. Soru Metni (Soru Kitapçığına Basılır):</b>")
        l1.setStyleSheet("border: none; background: transparent;")
        sl.addWidget(l1)
        self.txt_soru_metni = QTextEdit()
        self.txt_soru_metni.setMaximumHeight(92)
        self.txt_soru_metni.setPlaceholderText("Soruyu buraya yazın...")
        self.txt_soru_metni.textChanged.connect(self._soru_icerigi_degisti)
        sl.addWidget(self.txt_soru_metni)

        l2 = QLabel("<b>2. Cevap Anahtarı (AI üretir, öğretmen kontrol edip düzenleyebilir):</b>")
        l2.setStyleSheet("border: none; background: transparent;")
        sl.addWidget(l2)
        self.txt_cevap_metni = QTextEdit()
        self.txt_cevap_metni.setMaximumHeight(92)
        self.txt_cevap_metni.setPlaceholderText("Adım adım çözüm / beklenen cevap...")
        self.txt_cevap_metni.textChanged.connect(self._soru_icerigi_degisti)
        sl.addWidget(self.txt_cevap_metni)

        rub_row = QHBoxLayout()
        l3 = QLabel("<b>3. Puanlama Ölçeği / Rubrik (Her satır: Kriter | Puan):</b>")
        l3.setStyleSheet("border: none; background: transparent;")
        rub_row.addWidget(l3)
        rub_row.addStretch()
        self.lbl_rubrik_durum = QLabel("")
        self.lbl_rubrik_durum.setStyleSheet("border: none; background: transparent; font-size: 11px; font-weight: 800;")
        rub_row.addWidget(self.lbl_rubrik_durum)
        btn_rub_esitle = QPushButton("⚖️ Rubriği Soru Puanına Eşitle")
        btn_rub_esitle.setStyleSheet("background-color: #ECE7DD; color: #2B2E35; border: 1px solid #CFC6B5; font-weight: bold; padding: 3px 8px; border-radius: 6px; font-size: 10.5px;")
        btn_rub_esitle.clicked.connect(self._rubrik_puani_esitle)
        rub_row.addWidget(btn_rub_esitle)
        sl.addLayout(rub_row)

        self.txt_rubrik_metni = QTextEdit()
        self.txt_rubrik_metni.setMaximumHeight(82)
        self.txt_rubrik_metni.setPlaceholderText("Örnek:\nKavramı doğru açıklama | 5\nÖrnekle destekleme | 5")
        self.txt_rubrik_metni.textChanged.connect(self._soru_icerigi_degisti)
        sl.addWidget(self.txt_rubrik_metni)

        splitter.addWidget(sag)
        splitter.setSizes([255, 735])
        lay.addWidget(splitter, 1)
        return w

    def _soru_detaylarini_senkronla(self, sinav):
        kazanimlar = self.ana.sinav_sube_kazanimlarini_al(sinav)
        detay = sinav.setdefault("soru_detaylari", [])
        yeni = []
        for idx, k in enumerate(kazanimlar):
            eski = detay[idx] if idx < len(detay) else {}
            kaz_metin = k.get("kazanim") or eski.get("kazanim") or f"Kazanım {idx + 1}"
            puan_val = int(k.get("puan", eski.get("puan", 10)) or 10)
            yeni.append({
                "soru_no": idx + 1,
                "puan": puan_val,
                "kazanim": kaz_metin,
                "metin": eski.get("metin", ""),
                "cevap_satir": eski.get("cevap_satir", 5),
                "gorsel_yolu": eski.get("gorsel_yolu", ""),
                "cevap": eski.get("cevap", ""),
                "kitap_referans": eski.get("kitap_referans", ""),
                "bonus": bool(eski.get("bonus", False)),
                "bep_uygun": bool(eski.get("bep_uygun", False)),
                "rubrik": eski.get("rubrik") or [{"kriter": "Tam ve doğru çözüm", "puan": puan_val}],
            })
        sinav["soru_detaylari"] = yeni
        return yeni

    def _sinav_kazanimlarini_guncelle(self, sinav, detay):
        """Stüdyoda yapılan kazanım/puan/soru sayısı değişikliklerini sınav kazanım tablosuna yansıtır."""
        yeni_kaz = [
            {"soru_no": idx + 1, "puan": int(s.get("puan", 10) or 10), "kazanim": s.get("kazanim", f"Kazanım {idx + 1}")}
            for idx, s in enumerate(detay)
        ]
        sinav["genel_kazanimlar"] = [dict(k) for k in yeni_kaz]
        sube_map = sinav.get("sube_kazanimlari", {})
        for sb in list(sube_map.keys()):
            sube_map[sb] = [dict(k) for k in yeni_kaz]
        self._toplam_puan_etiketini_guncelle(detay)

    def _toplam_puan_etiketini_guncelle(self, detay):
        normal_top = sum(int(s.get("puan", 0) or 0) for s in detay if not s.get("bonus"))
        bonus_top = sum(int(s.get("puan", 0) or 0) for s in detay if s.get("bonus"))
        bonus_ek = f" (+{bonus_top}B)" if bonus_top > 0 else ""
        if normal_top == 100:
            self.lbl_toplam_puan.setText(f"<b>Toplam: {normal_top}{bonus_ek} ✅</b>")
            self.lbl_toplam_puan.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; border-radius: 7px; padding: 5px 9px; font-size: 11px;")
        else:
            self.lbl_toplam_puan.setText(f"<b>Toplam: {normal_top}{bonus_ek} ⚠️</b>")
            self.lbl_toplam_puan.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; border-radius: 7px; padding: 5px 9px; font-size: 11px;")

    def _rubrik_durumunu_guncelle(self, s):
        hedef = int(s.get("puan", 0) or 0)
        rub_top = sum(int(r.get("puan", 0) or 0) for r in (s.get("rubrik") or []))
        if rub_top == hedef:
            self.lbl_rubrik_durum.setText(f"<span style='color:#2D6246;'>Rubrik: {rub_top}/{hedef}p ✅</span>")
        else:
            self.lbl_rubrik_durum.setText(f"<span style='color:#8F3D3D;'>Rubrik: {rub_top}/{hedef}p ⚠️</span>")

    def _rubrik_puani_esitle(self):
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        s = detay[row]
        hedef = int(s.get("puan", 10) or 10)
        rub = list(s.get("rubrik") or [])
        if not rub:
            rub = [{"kriter": "Tam ve doğru çözüm", "puan": hedef}]
        else:
            esit = max(1, hedef // len(rub))
            for r_item in rub:
                r_item["puan"] = esit
            fark = hedef - sum(r_item["puan"] for r_item in rub)
            rub[-1]["puan"] = max(0, rub[-1]["puan"] + fark)
        s["rubrik"] = rub
        self._soru_secildi(row)
        self.ana.veritabanini_kaydet(force=True)

    def _puanlari_yuze_esitle(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        normaller = [s for s in detay if not s.get("bonus")]
        if not normaller:
            return
        esit = max(1, 100 // len(normaller))
        for s in normaller:
            s["puan"] = esit
        fark = 100 - sum(s["puan"] for s in normaller)
        normaller[-1]["puan"] += fark
        self._sinav_kazanimlarini_guncelle(sinav, detay)
        self.ana.veritabanini_kaydet(force=True)
        self.tazele(secili_satir=max(0, self.lst_sorular.currentRow()))

    def _kalan_puani_tamamla(self):
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        s = detay[row]
        diger = sum(int(x.get("puan", 0) or 0) for i, x in enumerate(detay) if i != row and not x.get("bonus"))
        yeni_p = max(1, min(100, 100 - diger))
        s["puan"] = yeni_p
        self._sinav_kazanimlarini_guncelle(sinav, detay)
        self.ana.veritabanini_kaydet(force=True)
        self.tazele(secili_satir=row)

    def _soru_tasi(self, yon):
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        hedef = row + yon
        if hedef < 0 or hedef >= len(detay):
            return
        detay[row], detay[hedef] = detay[hedef], detay[row]
        for idx, s in enumerate(detay):
            s["soru_no"] = idx + 1
        self._sinav_kazanimlarini_guncelle(sinav, detay)
        self.ana.veritabanini_kaydet(force=True)
        self.tazele(secili_satir=hedef)

    def _soru_liste_satirini_yenile(self, row, s):
        it = self.lst_sorular.item(row)
        if not it:
            return
        durum_ikon = "✅" if (s.get("metin") and s.get("cevap")) else ("📝" if s.get("metin") else "⏳")
        kaz = (s.get("kazanim") or "").strip()
        kisa_kaz = (kaz.split(" ")[0] if "." in kaz.split(" ")[0] else kaz[:16]) if kaz else ""
        ek = f" · {kisa_kaz}" if kisa_kaz and not kisa_kaz.startswith("Kazanım") else ""
        b_tag = " ⭐" if s.get("bonus") else ""
        bep_tag = " 🧩" if s.get("bep_uygun") else ""
        it.setText(f"{durum_ikon} S{s['soru_no']} ({s['puan']}p){ek}{b_tag}{bep_tag}")

    def _soru_secildi(self, row):
        sinav = self.ana.aktif_sinav()
        if not sinav or row < 0:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        if row >= len(detay):
            return
        s = detay[row]
        self._is_loading = True
        try:
            g_etiket = " · 🖼️ Görsel" if s.get("gorsel_yolu") else ""
            self.lbl_aktif_soru.setText(f"<b>Soru {s['soru_no']}{g_etiket}</b>")
            self.sp_soru_puan.setValue(int(s.get("puan", 10) or 10))
            self.sp_cevap_satir.setValue(int(s.get("cevap_satir", 5) or 5))
            self.chk_soru_bonus.setChecked(bool(s.get("bonus", False)))
            self.chk_soru_bep.setChecked(bool(s.get("bep_uygun", False)))
            self.ed_soru_kazanim.setText(s.get("kazanim", ""))
            self.txt_soru_metni.setPlainText(s.get("metin", ""))
            self.txt_cevap_metni.setPlainText(s.get("cevap", ""))
            rub_lines = [f"{r.get('kriter', '')} | {r.get('puan', 0)}" for r in (s.get("rubrik") or [])]
            self.txt_rubrik_metni.setPlainText("\n".join(rub_lines))
            self._rubrik_durumunu_guncelle(s)
        finally:
            self._is_loading = False

    def _soru_icerigi_degisti(self):
        if self._is_loading:
            return
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        if row >= len(detay):
            return
        s = detay[row]
        s["puan"] = self.sp_soru_puan.value()
        s["bonus"] = self.chk_soru_bonus.isChecked()
        s["bep_uygun"] = self.chk_soru_bep.isChecked()
        s["kazanim"] = self.ed_soru_kazanim.text().strip() or f"Kazanım {s['soru_no']}"
        s["metin"] = self.txt_soru_metni.toPlainText()
        s["cevap"] = self.txt_cevap_metni.toPlainText()
        s["cevap_satir"] = self.sp_cevap_satir.value()

        rubrik = []
        for line in self.txt_rubrik_metni.toPlainText().splitlines():
            if not line.strip():
                continue
            if "|" in line:
                k_ad, k_p = line.rsplit("|", 1)
                p = int(k_p.strip()) if k_p.strip().isdigit() else 0
                rubrik.append({"kriter": k_ad.strip(), "puan": p})
            else:
                rubrik.append({"kriter": line.strip(), "puan": s["puan"]})
        if rubrik:
            s["rubrik"] = rubrik

        self._sinav_kazanimlarini_guncelle(sinav, detay)
        self._soru_liste_satirini_yenile(row, s)
        self._rubrik_durumunu_guncelle(s)
        self.ana.veritabanini_kaydet()

    def _soru_kazanim_sec(self):
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            QMessageBox.warning(self, "Uyarı", "Önce soldan bir soru seçin.")
            return
        filtre = f"{sinav.get('ders', '')} {sinav.get('sinav_adi', '')}".strip()
        secilen = ac_meb_kazanim_bankasi_penceresi(self, tekli_secim=True, varsayilan_filtre=filtre)
        if secilen:
            self.ed_soru_kazanim.setText(secilen[0])

    def _soru_ekle(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        yeni_no = len(detay) + 1
        kalan = max(5, 100 - sum(int(s.get("puan", 0) or 0) for s in detay))
        if kalan > 25:
            kalan = 10
        detay.append({
            "soru_no": yeni_no,
            "puan": kalan,
            "kazanim": f"Kazanım {yeni_no}",
            "metin": "",
            "cevap_satir": 5,
            "gorsel_yolu": "",
            "cevap": "",
            "kitap_referans": "",
            "rubrik": [{"kriter": "Tam ve doğru çözüm", "puan": kalan}],
        })
        self._sinav_kazanimlarini_guncelle(sinav, detay)
        self.ana.veritabanini_kaydet(force=True)
        self.tazele(secili_satir=len(detay) - 1)

    def _soru_sil(self):
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            return
        detay = self._soru_detaylarini_senkronla(sinav)
        if len(detay) <= 1:
            QMessageBox.warning(self, "Uyarı", "Sınavda en az 1 soru bulunmalıdır.")
            return
        detay.pop(row)
        for idx, s in enumerate(detay):
            s["soru_no"] = idx + 1
        self._sinav_kazanimlarini_guncelle(sinav, detay)
        self.ana.veritabanini_kaydet(force=True)
        self.tazele(secili_satir=max(0, row - 1))

    def _soru_gorsel_sec(self):
        sinav = self.ana.aktif_sinav()
        row = self.lst_sorular.currentRow()
        if not sinav or row < 0:
            return
        yol, _ = QFileDialog.getOpenFileName(self, "Soru Görseli Seç", os.path.expanduser("~/Desktop"), "Görseller (*.png *.jpg *.jpeg)")
        if yol:
            detay = self._soru_detaylarini_senkronla(sinav)
            detay[row]["gorsel_yolu"] = yol
            self.ana.veritabanini_kaydet(force=True)
            self._soru_secildi(row)

    def ai_cevap_anahtari_uret(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        ayarlar = gizli_ayarlari_yukle(self.ana.raw_kullanici)
        if not ayarlar.get("gemini_api_key"):
            QMessageBox.information(self, "Gemini API Gerekli 🤖", "Otomatik cevap anahtarı ve rubrik üretimi için önce '⚙️ API Ayarları'ndan ücretsiz Google Gemini API anahtarınızı girin.")
            ac_ayarlar_penceresi(self, self.ana.raw_kullanici)
            ayarlar = gizli_ayarlari_yukle(self.ana.raw_kullanici)
            if not ayarlar.get("gemini_api_key"):
                return

        detay = self._soru_detaylarini_senkronla(sinav)
        kitap_id = self.cmb_kaynak_kitap.currentData() or ""
        kitap_baglami = ""
        pdf_yol = None
        if kitap_id and kitap_id in self.kutuphane.kitaplar:
            sorgu = " ".join((s.get("kazanim", "") + " " + s.get("metin", "")) for s in detay)
            parcalar = self.kutuphane.ilgili_parcalari_bul(kitap_id, sorgu, limit=6)
            kitap_baglami = "\n\n---\n\n".join(parcalar)
            pdf_yol = self.kutuphane.kitaplar[kitap_id].get("dosya_yolu")

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            sonuclar = gemini_cevap_ve_rubrik_uret(
                api_key=ayarlar["gemini_api_key"],
                model=ayarlar.get("gemini_model", "gemini-2.5-flash"),
                ders=sinav.get("ders", "Ders"),
                sinav_adi=sinav.get("sinav_adi", "Sınav"),
                sorular=detay,
                kitap_baglami=kitap_baglami,
                pdf_yolu=pdf_yol,
            )
            harita = {int(r.get("soru_no", idx + 1)): r for idx, r in enumerate(sonuclar)}
            for idx, s in enumerate(detay):
                eslesen = harita.get(s["soru_no"]) or (sonuclar[idx] if idx < len(sonuclar) else None)
                if eslesen:
                    s["cevap"] = str(eslesen.get("cevap", ""))
                    s["kitap_referans"] = str(eslesen.get("kitap_referans", ""))
                    if isinstance(eslesen.get("rubrik"), list) and eslesen["rubrik"]:
                        s["rubrik"] = eslesen["rubrik"]
                    self._soru_liste_satirini_yenile(idx, s)
            self.ana.veritabanini_kaydet(force=True)
            self._soru_secildi(max(0, self.lst_sorular.currentRow()))
            QMessageBox.information(
                self, "AI Cevap Anahtarı Hazır 🤖",
                f"<b>{len(detay)}</b> soru için cevap anahtarı ve puanlama ölçeği üretildi!\n\n"
                "Şimdi '👁️ Baskı Ön İzleme' ile kâğıt düzenini kontrol edebilir, ardından PDF veya Word (.docx) olarak kaydedebilirsiniz."
            )
        except Exception as e:
            QMessageBox.critical(self, "Gemini API Hatası", f"Üretim sırasında hata oluştu:\n{e}")
        finally:
            QApplication.restoreOverrideCursor()

    def baski_onizleme_ac(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        self.ana.veritabanini_kaydet(force=True)
        detay = self._soru_detaylarini_senkronla(sinav)

        def duzen_kaydet(yeni_duzen):
            sinav["baski_duzeni"] = dict(yeni_duzen)
            self.ana.veritabanini_kaydet()

        dlg = BaskiOnizlemePenceresi(
            self,
            kurum=self.ana.kurum,
            sinav=sinav,
            sorular_detay=detay,
            on_duzen_degisti=duzen_kaydet,
            on_pdf_kaydet=self.dortlu_baski_paketi_uret,
            on_word_kaydet=self.word_paketi_uret,
        )
        dlg.exec()

    def word_paketi_uret(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        self.ana.veritabanini_kaydet(force=True)
        detay = self._soru_detaylarini_senkronla(sinav)
        klasor_ad = f"Sinav_Word_Paketi_{dosya_adi_temizle(self.ana.sinav_baslik(sinav))}"
        hedef = os.path.join(os.path.expanduser("~/Desktop"), klasor_ad)
        try:
            sinav_word_paketi_uret(
                self.ana.kurum, sinav, detay, hedef,
                duzen_ayarlari=sinav.get("baski_duzeni"),
            )
            QMessageBox.information(
                self, "Düzenlenebilir Word (.docx) Paketi Hazır 📝",
                f"4 düzenlenebilir Microsoft Word dosyası masaüstünde oluşturuldu:\n\n📁 <b>{klasor_ad}</b>\n\n"
                "• <b>1_Sinav_Soru_Kitapcigi.docx</b> (Her sorunun üstünde soluk renkte kazanım)\n"
                "• <b>2_Cevap_Anahtari.docx</b>\n"
                "• <b>3_Puanlama_Olcegi_Rubrik.docx</b>\n"
                "• <b>4_Mudur_Onay_ve_Uygunluk_Belgesi.docx</b>\n\n"
                "Dosyaları Word, Pages, LibreOffice veya Google Docs ile dilediğiniz gibi düzenleyebilirsiniz."
            )
            _klasor_ac(hedef)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Word paketi üretilemedi: {e}")

    def ab_kitapcigi_uret(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        self.ana.veritabanini_kaydet(force=True)
        detay = self._soru_detaylarini_senkronla(sinav)
        if len(detay) < 2:
            QMessageBox.warning(self, "Uyarı", "A/B kitapçığı oluşturmak için en az 2 soru gerekir.")
            return
        b_sirasi = b_kitapcigi_sirasi_olustur(len(detay), sinav.get("b_kitapcigi_sirasi"))
        sinav["b_kitapcigi_sirasi"] = b_sirasi
        self.ana.veritabanini_kaydet(force=True)
        b_sorular = b_kitapcigi_sorularini_olustur(detay, b_sirasi)

        klasor_ad = f"AB_Kitapcigi_{dosya_adi_temizle(self.ana.sinav_baslik(sinav))}"
        hedef = os.path.join(os.path.expanduser("~/Desktop"), klasor_ad)
        try:
            duzen = sinav.get("baski_duzeni")
            ab_kitapcigi_pdf_paketi_uret(self.ana.kurum, sinav, detay, b_sorular, hedef, duzen_ayarlari=duzen)
            sinav_word_paketi_uret(self.ana.kurum, sinav, detay, hedef, duzen_ayarlari=duzen, kitapcik_tipi="A", dosya_onek="A_Kitapcigi")
            sinav_word_paketi_uret(self.ana.kurum, sinav, b_sorular, hedef, duzen_ayarlari=duzen, kitapcik_tipi="B", dosya_onek="B_Kitapcigi")
            esleme = ", ".join(f"B{i + 1}→A{a_i + 1}" for i, a_i in enumerate(b_sirasi))
            QMessageBox.information(
                self, "A & B Kitapçığı Hazır 🔀",
                f"A ve B kitapçıkları (PDF + Düzenlenebilir Word) masaüstünde oluşturuldu:\n\n📁 <b>{klasor_ad}</b>\n\n"
                f"• <b>Soru Eşleme Haritası:</b> {esleme}\n"
                "• Not Girişi sekmesinde öğrencinin A/B kitapçığı seçildiğinde B sırası otomatik kazanımlara eşlenir!"
            )
            _klasor_ac(hedef)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"A/B kitapçığı üretilemedi: {e}")

    def bep_sinavi_uret(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        self.ana.veritabanini_kaydet(force=True)
        detay = self._soru_detaylarini_senkronla(sinav)
        bep_sorular = bep_sorularini_hazirla(detay, yuze_olcekle=True)
        klasor_ad = f"BEP_Sinavi_{dosya_adi_temizle(self.ana.sinav_baslik(sinav))}"
        hedef = os.path.join(os.path.expanduser("~/Desktop"), klasor_ad)
        try:
            duzen = duzen_ayarlarini_al(sinav.get("baski_duzeni"))
            duzen["yazi_boyutu"] = max(11.0, float(duzen.get("yazi_boyutu", 9.8)))
            duzen["satir_yuksekligi"] = max(24, int(duzen.get("satir_yuksekligi", 21)))
            bep_sinav_pdf_uret(self.ana.kurum, sinav, bep_sorular, hedef, duzen_ayarlari=duzen)
            sinav_word_paketi_uret(self.ana.kurum, sinav, bep_sorular, hedef, duzen_ayarlari=duzen, kitapcik_tipi="BEP", dosya_onek="BEP")
            QMessageBox.information(
                self, "BEP Sınav Kâğıdı Hazır 🧩",
                f"<b>{len(bep_sorular)}</b> sorudan oluşan büyük puntolu ve ferah BEP sınavı (PDF + Word) oluşturuldu:\n\n📁 <b>{klasor_ad}</b>"
            )
            _klasor_ac(hedef)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"BEP sınavı üretilemedi: {e}")

    def dortlu_baski_paketi_uret(self):
        sinav = self.ana.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        self.ana.veritabanini_kaydet(force=True)
        detay = self._soru_detaylarini_senkronla(sinav)
        klasor_ad = f"Sinav_Hazirlik_Paketi_{dosya_adi_temizle(self.ana.sinav_baslik(sinav))}"
        hedef = os.path.join(os.path.expanduser("~/Desktop"), klasor_ad)
        try:
            sinav_hazirlik_paketi_uret(
                self.ana.kurum, sinav, detay, hedef,
                duzen_ayarlari=sinav.get("baski_duzeni"),
            )
            QMessageBox.information(
                self, "4'lü Baskı & Müdür Onay Paketi Hazır 🖨️",
                f"Tüm belgeler düzenli klasörde oluşturuldu:\n\n📁 <b>{klasor_ad}</b>\n\n"
                "• <b>1_Sinav_Soru_Kitapcigi.pdf</b> (Her sorunun üstünde soluk kazanım, okul başlığı, puan kutuları)\n"
                "• <b>2_Cevap_Anahtari.pdf</b>\n"
                "• <b>3_Puanlama_Olcegi_Rubrik.pdf</b>\n"
                "• <b>4_Mudur_Onay_ve_Uygunluk_Belgesi.pdf</b> (Cevap özetli & UYGUNDUR imzalı)"
            )
            _klasor_ac(hedef)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Baskı paketi üretilemedi: {e}")

    def tazele(self, secili_satir=None):
        # Kitap tablosu + combo + soru bankası
        self._banka_combo_tazele()
        self.tablo_kitaplar.setRowCount(len(self.kutuphane.kitaplar))
        self.cmb_kaynak_kitap.clear()
        self.cmb_kaynak_kitap.addItem("— Kitap Seçmeden Genel Müfredat —", "")
        for r, (kid, k) in enumerate(self.kutuphane.kitaplar.items()):
            i0 = QTableWidgetItem(k["ad"]); i0.setData(Qt.ItemDataRole.UserRole, kid)
            self.tablo_kitaplar.setItem(r, 0, i0)
            self.tablo_kitaplar.setItem(r, 1, QTableWidgetItem(k["ders"]))
            self.tablo_kitaplar.setItem(r, 2, QTableWidgetItem(k["uzanti"].upper()))
            self.tablo_kitaplar.setItem(r, 3, QTableWidgetItem(str(k["boyut_kb"])))
            self.tablo_kitaplar.setItem(r, 4, QTableWidgetItem(f"{k['parca_sayisi']} bölüm"))
            self.cmb_kaynak_kitap.addItem(f"📚 {k['ders']} — {k['ad']}", kid)

        # Soru listesi
        sinav = self.ana.aktif_sinav()
        onceki_row = self.lst_sorular.currentRow() if secili_satir is None else secili_satir
        self.lst_sorular.blockSignals(True)
        self.lst_sorular.clear()
        if sinav:
            detay = self._soru_detaylarini_senkronla(sinav)
            for idx, s in enumerate(detay):
                self.lst_sorular.addItem("")
                self._soru_liste_satirini_yenile(idx, s)
            self._toplam_puan_etiketini_guncelle(detay)
        self.lst_sorular.blockSignals(False)
        if self.lst_sorular.count() > 0:
            hedef_row = max(0, min(onceki_row, self.lst_sorular.count() - 1))
            self.lst_sorular.setCurrentRow(hedef_row)
            self._soru_secildi(hedef_row)
