import os
import json
import platform
import subprocess

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QSpinBox, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QTabWidget, QDialog, QTextEdit, QSplitter, QListWidget, QListWidgetItem,
    QFrame, QCheckBox, QComboBox, QFileDialog, QInputDialog, QApplication
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

from core.ayarlar import (
    gizli_ayarlari_yukle, gizli_ayarlari_kaydet, dosya_adi_temizle
)
from core.kelebek_motoru import (
    kelebek_dagit, kelebek_pdf_paketi_uret, VARSAYILAN_PERFORMANS_KRITERLERI
)
from core.meb_kazanim_bankasi import (
    MEB_KAZANIM_BANKASI, kazanim_ara, idare_ozet_gonder
)
from core.kitap_ve_ai import KitapKutuphanesi, gemini_cevap_ve_rubrik_uret
from core.sinav_kagidi_pdf import sinav_hazirlik_paketi_uret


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
# 2. HAZIR MEB KAZANIM BANKASI SEÇİM PENCERESİ
# =====================================================================
def ac_meb_kazanim_bankasi_penceresi(parent):
    """Seçilen MEB kazanım metinlerinin listesini döndürür."""
    d = QDialog(parent)
    d.setWindowTitle("📚 Hazır MEB Kazanım Bankası")
    d.setGeometry(140, 90, 820, 560)
    d.setStyleSheet("""
        QDialog { background-color: #F5F2EB; }
        QLabel { color: #2B2E35; }
        QLineEdit, QComboBox { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 7px; font-weight: 600; }
    """)
    lay = QVBoxLayout(d)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(10)

    ust = QHBoxLayout()
    ust.addWidget(QLabel("<b>Ders / Sınıf:</b>"))
    cmb_ders = QComboBox()
    cmb_ders.addItem("Tümü")
    for k in MEB_KAZANIM_BANKASI.keys():
        cmb_ders.addItem(k)
    ust.addWidget(cmb_ders, 2)

    ed_ara = QLineEdit()
    ed_ara.setPlaceholderText("🔍 Kazanım kodu veya konu ara (örn: üslü, denklem, DNA, özkütle)...")
    ust.addWidget(ed_ara, 3)
    lay.addLayout(ust)

    lst = QListWidget()
    lst.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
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
    btn_ekle = QPushButton("✅ Seçili Kazanımları Aktif Sınava Ekle")
    btn_ekle.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 11px; border-radius: 8px; border: none;")

    def onayla():
        for it in lst.selectedItems():
            secilenler.append(it.data(Qt.ItemDataRole.UserRole))
        if not secilenler:
            QMessageBox.warning(d, "Uyarı", "Listeden en az bir kazanım seçin (birden fazla tıklayabilirsiniz).")
            return
        d.accept()

    btn_ekle.clicked.connect(onayla)
    lay.addWidget(btn_ekle)
    return secilenler if d.exec() == QDialog.DialogCode.Accepted else []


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
        self._is_loading = False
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
        self.tabs.addTab(self._olustur_studyo_sekmesi(), "✍️ Soru Kâğıdı, Gemini AI Cevap Anahtarı && Müdür Onay Paketi")
        self.tabs.addTab(self._olustur_kitap_sekmesi(), "📚 Ders Kitabı Kütüphanesi (AI Bilgi Tabanı)")
        lay.addWidget(self.tabs)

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

    # --- SORU KÂĞIDI, AI CEVAP ANAHTARI & 4'LÜ MÜDÜR ONAY STÜDYOSU ---
    def _olustur_studyo_sekmesi(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        ust_bar = QHBoxLayout()
        ust_bar.setSpacing(8)
        ust_bar.addWidget(QLabel("<b>📚 Ders Kitabı:</b>"))
        self.cmb_kaynak_kitap = QComboBox()
        self.cmb_kaynak_kitap.setMinimumWidth(170)
        ust_bar.addWidget(self.cmb_kaynak_kitap)

        btn_ai = QPushButton("🤖 Gemini AI Cevap && Rubrik Üret")
        btn_ai.setStyleSheet("background-color: #7A6B99; color: #FCFBF8; font-weight: 800; padding: 8px 13px; border-radius: 8px; border: none;")
        btn_ai.clicked.connect(self.ai_cevap_anahtari_uret)
        ust_bar.addWidget(btn_ai)

        btn_ayar = QPushButton("⚙️ API Ayarları")
        btn_ayar.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: bold; padding: 8px 11px; border-radius: 8px;")
        btn_ayar.clicked.connect(lambda: ac_ayarlar_penceresi(self, self.ana.raw_kullanici))
        ust_bar.addWidget(btn_ayar)

        ust_bar.addStretch()

        btn_paket = QPushButton("🖨️ 4'lü Baskı && Müdür Onay Paketi")
        btn_paket.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 9px 15px; border-radius: 8px; border: none;")
        btn_paket.clicked.connect(self.dortlu_baski_paketi_uret)
        ust_bar.addWidget(btn_paket)
        lay.addLayout(ust_bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Sol: Sınav Soruları Listesi
        self.lst_sorular = QListWidget()
        self.lst_sorular.setStyleSheet("""
            QListWidget { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 8px; padding: 4px; font-weight: 700; }
            QListWidget::item { padding: 9px; border-radius: 6px; margin-bottom: 3px; color: #2B2E35; }
            QListWidget::item:selected { background-color: #2F333B; color: #F4E6C3; }
        """)
        self.lst_sorular.currentRowChanged.connect(self._soru_secildi)
        splitter.addWidget(self.lst_sorular)

        # Sağ: Seçili Sorunun Editörü (Metin + Boş Satır + Cevap Anahtarı + Rubrik)
        sag = QFrame()
        sag.setObjectName("studyoSagKart")
        sag.setStyleSheet("""
            QFrame#studyoSagKart { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 10px; }
            QFrame#studyoSagKart QTextEdit, QFrame#studyoSagKart QLineEdit, QFrame#studyoSagKart QSpinBox { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 7px; font-size: 12.5px; }
        """)
        sl = QVBoxLayout(sag)
        sl.setContentsMargins(14, 12, 14, 12)
        sl.setSpacing(7)

        ust_s = QHBoxLayout()
        self.lbl_aktif_soru = QLabel("<b>Soru Editörü</b>")
        self.lbl_aktif_soru.setStyleSheet("color: #74561D; font-size: 13px; border: none; background: transparent;")
        ust_s.addWidget(self.lbl_aktif_soru)
        ust_s.addStretch()

        lbl_sat = QLabel("<b>Cevap Boşluğu (Satır):</b>")
        lbl_sat.setStyleSheet("border: none; background: transparent;")
        ust_s.addWidget(lbl_sat)
        self.sp_cevap_satir = QSpinBox()
        self.sp_cevap_satir.setRange(2, 14)
        self.sp_cevap_satir.setValue(5)
        self.sp_cevap_satir.valueChanged.connect(self._soru_icerigi_degisti)
        ust_s.addWidget(self.sp_cevap_satir)

        btn_gorsel = QPushButton("🖼️ Soru Görseli Ekle")
        btn_gorsel.setStyleSheet("background-color: #E6EEF6; color: #34577D; border: 1px solid #BFD2E6; font-weight: bold; padding: 6px 10px; border-radius: 7px;")
        btn_gorsel.clicked.connect(self._soru_gorsel_sec)
        ust_s.addWidget(btn_gorsel)
        sl.addLayout(ust_s)

        l1 = QLabel("<b>1. Soru Metni (Soru Kitapçığına Basılır):</b>")
        l1.setStyleSheet("border: none; background: transparent;")
        sl.addWidget(l1)
        self.txt_soru_metni = QTextEdit()
        self.txt_soru_metni.setMaximumHeight(110)
        self.txt_soru_metni.setPlaceholderText("Soruyu buraya yazın...")
        self.txt_soru_metni.textChanged.connect(self._soru_icerigi_degisti)
        sl.addWidget(self.txt_soru_metni)

        l2 = QLabel("<b>2. Cevap Anahtarı (AI üretir, öğretmen kontrol edip düzenleyebilir):</b>")
        l2.setStyleSheet("border: none; background: transparent;")
        sl.addWidget(l2)
        self.txt_cevap_metni = QTextEdit()
        self.txt_cevap_metni.setMaximumHeight(110)
        self.txt_cevap_metni.setPlaceholderText("Adım adım çözüm / beklenen cevap...")
        self.txt_cevap_metni.textChanged.connect(self._soru_icerigi_degisti)
        sl.addWidget(self.txt_cevap_metni)

        l3 = QLabel("<b>3. Puanlama Ölçeği / Rubrik (Her satır: Kriter | Puan):</b>")
        l3.setStyleSheet("border: none; background: transparent;")
        sl.addWidget(l3)
        self.txt_rubrik_metni = QTextEdit()
        self.txt_rubrik_metni.setMaximumHeight(95)
        self.txt_rubrik_metni.setPlaceholderText("Örnek:\nFormülü doğru yazma | 5\nİşlemi doğru tamamlama | 5")
        self.txt_rubrik_metni.textChanged.connect(self._soru_icerigi_degisti)
        sl.addWidget(self.txt_rubrik_metni)

        splitter.addWidget(sag)
        splitter.setSizes([250, 720])
        lay.addWidget(splitter)
        return w

    def _soru_detaylarini_senkronla(self, sinav):
        kazanimlar = self.ana.sinav_sube_kazanimlarini_al(sinav)
        detay = sinav.setdefault("soru_detaylari", [])
        yeni = []
        for idx, k in enumerate(kazanimlar):
            eski = detay[idx] if idx < len(detay) else {}
            yeni.append({
                "soru_no": k.get("soru_no", idx + 1),
                "puan": k.get("puan", 10),
                "kazanim": k.get("kazanim", f"Kazanım {idx + 1}"),
                "metin": eski.get("metin", ""),
                "cevap_satir": eski.get("cevap_satir", 5),
                "gorsel_yolu": eski.get("gorsel_yolu", ""),
                "cevap": eski.get("cevap", ""),
                "kitap_referans": eski.get("kitap_referans", ""),
                "rubrik": eski.get("rubrik") or [{"kriter": "Tam ve doğru çözüm", "puan": k.get("puan", 10)}],
            })
        sinav["soru_detaylari"] = yeni
        return yeni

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
            g_etiket = " · 🖼️ Görsel var" if s.get("gorsel_yolu") else ""
            self.lbl_aktif_soru.setText(f"<b>Soru {s['soru_no']} ({s['puan']} Puan){g_etiket}</b> — {s['kazanim'][:65]}")
            self.sp_cevap_satir.setValue(int(s.get("cevap_satir", 5) or 5))
            self.txt_soru_metni.setPlainText(s.get("metin", ""))
            self.txt_cevap_metni.setPlainText(s.get("cevap", ""))
            rub_lines = [f"{r.get('kriter', '')} | {r.get('puan', 0)}" for r in (s.get("rubrik") or [])]
            self.txt_rubrik_metni.setPlainText("\n".join(rub_lines))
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
        self.ana.veritabanini_kaydet()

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
            self.ana.veritabanini_kaydet(force=True)
            self._soru_secildi(max(0, self.lst_sorular.currentRow()))
            QMessageBox.information(
                self, "AI Cevap Anahtarı Hazır 🤖",
                f"<b>{len(detay)}</b> soru için cevap anahtarı ve puanlama ölçeği üretildi!\n\n"
                "Lütfen soruları gözden geçirip gerekirse düzenledikten sonra '🖨️ 4'lü Baskı & Müdür Onay Paketi Üret' butonuna basın."
            )
        except Exception as e:
            QMessageBox.critical(self, "Gemini API Hatası", f"Üretim sırasında hata oluştu:\n{e}")
        finally:
            QApplication.restoreOverrideCursor()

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
            sinav_hazirlik_paketi_uret(self.ana.kurum, sinav, detay, hedef)
            QMessageBox.information(
                self, "4'lü Baskı & Müdür Onay Paketi Hazır 🖨️",
                f"Tüm belgeler düzenli klasörde oluşturuldu:\n\n📁 <b>{klasor_ad}</b>\n\n"
                "• <b>1_Sinav_Soru_Kitapcigi.pdf</b> (Okul başlığı, puan kutuları, öğretmen adı)\n"
                "• <b>2_Cevap_Anahtari.pdf</b>\n"
                "• <b>3_Puanlama_Olcegi_Rubrik.pdf</b>\n"
                "• <b>4_Mudur_Onay_ve_Uygunluk_Belgesi.pdf</b> (Cevap özetli & UYGUNDUR imzalı)"
            )
            _klasor_ac(hedef)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Baskı paketi üretilemedi: {e}")

    def tazele(self):
        # Kitap tablosu + combo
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
        self.lst_sorular.blockSignals(True)
        self.lst_sorular.clear()
        if sinav:
            detay = self._soru_detaylarini_senkronla(sinav)
            for s in detay:
                durum_ikon = "✅" if (s.get("metin") and s.get("cevap")) else ("📝" if s.get("metin") else "⏳")
                self.lst_sorular.addItem(f"{durum_ikon} Soru {s['soru_no']} ({s['puan']}p)")
        self.lst_sorular.blockSignals(False)
        if self.lst_sorular.count() > 0:
            self.lst_sorular.setCurrentRow(0)
            self._soru_secildi(0)
