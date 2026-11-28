import sys
import os
import re
import json
import csv
import io
import ssl
import html as html_mod
import hashlib
import secrets
import urllib.request
import urllib.parse
import platform
import subprocess

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QSpinBox, QTableWidget, 
    QTableWidgetItem, QHeaderView, QMessageBox, QTabWidget, 
    QStackedWidget, QDialog, QTextEdit, QSplitter, 
    QFrame, QButtonGroup, QCheckBox, QScrollArea, QComboBox
)
from PyQt6.QtCore import Qt, QUrl, QTimer
from PyQt6.QtGui import QTextDocument, QPdfWriter, QPageSize, QFont, QPixmap, QDesktopServices, QColor

import openpyxl
from openpyxl.styles import Font as XlsFont, PatternFill, Alignment, Border, Side

# =====================================================================
# SİSTEM ENTEGRASYON BAĞLANTILARI (OYSS SINAV PROGRAMI TAKİP)
# =====================================================================
GOOGLE_SHEET_ID = "1gMF4IbsJ3BddSKxiNBCUXeJj5Ast6wyPSoF4wH7CeVM"
GOOGLE_TABLO_CSV_LINKI = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQHR18JHvCFYZF1yWinW1iilYM4kngTgFqb8enAuEf_PBwFflPGxwT2scB54fnFxfg3OgVcQC8HB9LS/pub?output=csv"
GOOGLE_TABLO_EXPORT_CSV = f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/export?format=csv"
GOOGLE_TABLO_EDIT_LINKI = f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/edit"
GITHUB_MOBIL_LINK = "https://aliemrearslan.github.io/arslanoglu-not/"

VERITABANI_DOSYASI = os.path.expanduser("~/Desktop/aslanoglu_sinav_veritabani.json")
OTURUM_DOSYASI = os.path.expanduser("~/Desktop/.aslanoglu_oturum.json")
_YEREL_LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arslanoglu_logo.png")
_MASAUSTU_LOGO = os.path.join(os.path.expanduser("~/Desktop"), "arslanoglu_logo.png")
LOGO_YOLU = _YEREL_LOGO if os.path.exists(_YEREL_LOGO) else _MASAUSTU_LOGO


def normalize_tr_lower(metin):
    return str(metin or "").replace("İ", "i").replace("I", "ı").lower().strip()


def sanitize_topic_part(metin):
    ceviri = str.maketrans("İIıĞğÜüŞşÖöÇç", "iiigguussoocc")
    temiz = str(metin or "").translate(ceviri).lower()
    return re.sub(r'[^a-z0-9]', '', temiz)


def hash_kimlik(kullanici, sifre):
    ham = f"ars_v2:{normalize_tr_lower(kullanici)}:{sifre.strip()}".encode("utf-8")
    return hashlib.sha256(ham).hexdigest()


# ---------------------------------------------------------------------
# 1. GİRİŞ EKRANI
# ---------------------------------------------------------------------
class GirisPenceresi(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ARSLANOĞLU GROUP - Kullanıcı Doğrulama")
        self.setFixedSize(450, 600)
        self.setWindowFlags(
            Qt.WindowType.Window | 
            Qt.WindowType.CustomizeWindowHint | 
            Qt.WindowType.WindowTitleHint | 
            Qt.WindowType.WindowCloseButtonHint
        )
        self.giris_yapan_ad = ""
        self.giris_yapan_kullanici = "arslanoglu"
        self.giris_oda_kodu = ""
        self._kayitli_hashler = {}
        self.init_ui()
        self.kayitli_oturum_kontrol()

    def init_ui(self):
        self.setStyleSheet("""
            QDialog { background-color: #F5F2EB; }
            QLabel { color: #2B2E35; }
            QLineEdit { 
                background-color: #FCFBF8; 
                color: #2B2E35; 
                font-weight: 600;
                border: 1.5px solid #DDD6C7; 
                border-radius: 10px; 
                padding: 12px; 
                font-size: 13px; 
            }
            QLineEdit:focus { 
                background-color: #FFFFFF; 
                border: 2px solid #A8833D; 
                color: #1F2228;
            }
            QPushButton { 
                background-color: #2F333B; 
                color: #F4E6C3; 
                font-weight: 800; 
                font-size: 13.5px; 
                padding: 13px; 
                border-radius: 10px; 
                border: 1px solid #23262D; 
            }
            QPushButton:hover { 
                background-color: #3D424D; 
            }
            QCheckBox { color: #686E7A; font-size: 12px; font-weight: 600; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 26, 36, 28)
        layout.setSpacing(11)

        lbl_logo = QLabel()
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if os.path.exists(LOGO_YOLU):
            pix = QPixmap(LOGO_YOLU).scaled(220, 165, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pix)
            lbl_logo.setStyleSheet("background-color: #141518; border: 1.5px solid #DCC89B; border-radius: 14px; padding: 6px;")
        else:
            lbl_logo.setText("ARSLANOĞLU GROUP")
            lbl_logo.setStyleSheet("color: #74561D; font-size: 20px; font-weight: 900; text-align: center;")
        layout.addWidget(lbl_logo, alignment=Qt.AlignmentFlag.AlignCenter)

        lbl_alt = QLabel("YÖNETİM VE ÖĞRETMEN GİRİŞ PANELİ")
        lbl_alt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_alt.setStyleSheet("color: #686E7A; font-size: 10.5px; font-weight: bold; letter-spacing: 1.6px; margin-top: 4px; margin-bottom: 6px;")
        layout.addWidget(lbl_alt)

        layout.addWidget(QLabel("<b>Kullanıcı Adı / E-Posta:</b>"))
        self.txt_kullanici = QLineEdit()
        self.txt_kullanici.setPlaceholderText("Kullanıcı adınız...")
        layout.addWidget(self.txt_kullanici)

        layout.addWidget(QLabel("<b>Şifre:</b>"))
        self.txt_sifre = QLineEdit()
        self.txt_sifre.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_sifre.setPlaceholderText("••••••••")
        layout.addWidget(self.txt_sifre)

        self.chk_hatirla = QCheckBox("Beni Hatırla (Oturumu Koru)")
        self.chk_hatirla.setChecked(True)
        layout.addWidget(self.chk_hatirla)

        layout.addSpacing(8)
        self.btn_giris = QPushButton("SİSTEME GİRİŞ YAP ➔")
        self.btn_giris.clicked.connect(self.girisi_dogrula)
        layout.addWidget(self.btn_giris)

        self.lbl_durum = QLabel("")
        self.lbl_durum.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_durum.setStyleSheet("font-size: 11px; color: #8F3D3D; font-weight: bold;")
        layout.addWidget(self.lbl_durum)
        layout.addStretch()

    def kayitli_oturum_kontrol(self):
        if os.path.exists(OTURUM_DOSYASI):
            try:
                with open(OTURUM_DOSYASI, "r", encoding="utf-8") as f:
                    veri = json.load(f)
                    self.txt_kullanici.setText(veri.get("kullanici", ""))
                    self.txt_sifre.setText(veri.get("sifre", ""))
                    self._kayitli_hashler = veri.get("offline_cache", {})
            except Exception:
                pass

    def _google_csv_indir(self):
        ctx = ssl._create_unverified_context()
        son_hata = None
        for url in [GOOGLE_TABLO_CSV_LINKI, GOOGLE_TABLO_EXPORT_CSV]:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=7, context=ctx) as response:
                    metin = response.read().decode('utf-8-sig')
                if metin and "," in metin and not metin.lstrip().startswith("<!DOCTYPE"):
                    return metin
            except Exception as e:
                son_hata = e
        raise son_hata or RuntimeError("Google E-Tablo okunamadı")

    def girisi_dogrula(self):
        kullanici = self.txt_kullanici.text().strip()
        sifre = self.txt_sifre.text().strip()

        if not kullanici or not sifre:
            self.lbl_durum.setText("Lütfen kullanıcı adı ve şifre yazınız!")
            return

        self.btn_giris.setEnabled(False)
        self.btn_giris.setText("DOĞRULANIYOR... ⏳")
        QApplication.processEvents()

        norm_user = normalize_tr_lower(kullanici)
        kimlik_hash = hash_kimlik(kullanici, sifre)

        try:
            csv_metin = self._google_csv_indir()
            okuyucu = csv.DictReader(io.StringIO(csv_metin))
            giris_onay = False
            isim = kullanici
            sheet_oda = ""

            for satir in okuyucu:
                temiz = {normalize_tr_lower(k): str(v or "").strip() for k, v in satir.items() if k}
                row_user = normalize_tr_lower(temiz.get('kullanici_adi') or temiz.get('kullanıcı_adı') or '')
                row_pass = temiz.get('sifre') or temiz.get('şifre') or ''
                if row_user == norm_user and row_pass == sifre:
                    durum = normalize_tr_lower(temiz.get('durum', 'aktif'))
                    if durum in ('aktif', 'active', '1'):
                        giris_onay = True
                        isim = temiz.get('ad_soyad') or temiz.get('ad soyad') or kullanici
                        sheet_oda = sanitize_topic_part(temiz.get('oda_kodu') or temiz.get('senkron_kodu') or '')
                        break
                    else:
                        self.lbl_durum.setText("Üyeliğiniz pasif durumdadır!")
                        self.btn_giris.setEnabled(True)
                        self.btn_giris.setText("SİSTEME GİRİŞ YAP ➔")
                        return

            if giris_onay:
                self._kayitli_hashler[norm_user] = {"hash": kimlik_hash, "ad": isim, "oda": sheet_oda}
                self.oturum_basarili(isim, kullanici, sheet_oda)
            else:
                self.lbl_durum.setText("Kullanıcı adı veya şifre hatalı!")
                self.btn_giris.setEnabled(True)
                self.btn_giris.setText("SİSTEME GİRİŞ YAP ➔")

        except Exception:
            # Çevrimdışı güvenli önbellek doğrulaması (yalnızca daha önce Google Tablodan onaylanan hesaplar)
            kayit = self._kayitli_hashler.get(norm_user)
            if isinstance(kayit, dict) and kayit.get("hash") == kimlik_hash:
                self.oturum_basarili(kayit.get("ad", kullanici), kullanici, kayit.get("oda", ""))
                return

            self.lbl_durum.setText("Bağlantı Hatası: OYSS Google E-Tablo okunamadı!")
            self.btn_giris.setEnabled(True)
            self.btn_giris.setText("SİSTEME GİRİŞ YAP ➔")

    def oturum_basarili(self, isim, raw_user, oda_kodu=""):
        self.giris_yapan_ad = isim
        self.giris_yapan_kullanici = raw_user
        self.giris_oda_kodu = sanitize_topic_part(oda_kodu)
        try:
            kayit_veri = {"offline_cache": self._kayitli_hashler}
            if self.chk_hatirla.isChecked():
                kayit_veri["kullanici"] = self.txt_kullanici.text()
                kayit_veri["sifre"] = self.txt_sifre.text()
            with open(OTURUM_DOSYASI, "w", encoding="utf-8") as f:
                json.dump(kayit_veri, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        self.accept()


# -------------------------------------------------------------
# 2. HIZLI NOT KUTUCUĞU
# -------------------------------------------------------------
class HizliNotKutusu(QLineEdit):
    def __init__(self, satir, sutun, toplam_satir, ilk_soru_sutun, son_soru_sutun, tablo, hesapla_callback, max_puan=100):
        super().__init__()
        self.satir = satir
        self.sutun = sutun
        self.toplam_satir = toplam_satir
        self.ilk_soru_sutun = ilk_soru_sutun
        self.son_soru_sutun = son_soru_sutun
        self.tablo = tablo
        self.hesapla_callback = hesapla_callback
        self.max_puan = max(1, int(max_puan)) if str(max_puan).isdigit() else 100

        self.setMaxLength(3)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setText("")
        self.setToolTip(f"Maksimum Puan: {self.max_puan}")

        self._normal_stil = """
            QLineEdit {
                background-color: #FCFBF8;
                color: #2B2E35;
                font-weight: 800;
                font-size: 13.5px;
                border: 1.5px solid #DDD6C7;
                border-radius: 6px;
                padding: 2px;
            }
            QLineEdit:focus {
                background-color: #FFFFFF;
                border: 2px solid #A8833D;
                color: #1F2228;
            }
            QLineEdit:disabled {
                background-color: #EBE6DC;
                color: #9A958A;
                border: 1px solid #DDD6C7;
            }
        """
        self.setStyleSheet(self._normal_stil)
        self.textEdited.connect(self.karakter_kontrol)

    def karakter_kontrol(self, metin):
        temiz = re.sub(r'[^0-9]', '', metin)
        if temiz != metin:
            self.blockSignals(True)
            self.setText(temiz)
            self.blockSignals(False)
            metin = temiz

        if metin.isdigit():
            val = int(metin)
            if val > self.max_puan:
                val = self.max_puan
                metin = str(val)
                self.blockSignals(True)
                self.setText(metin)
                self.blockSignals(False)
                self.setStyleSheet("QLineEdit { background-color: #fee2e2; color: #991b1b; font-weight: 800; font-size: 13.5px; border: 2px solid #ef4444; border-radius: 4px; padding: 2px; }")
                QTimer.singleShot(350, lambda: self.setStyleSheet(self._normal_stil))

            if self.hesapla_callback:
                self.hesapla_callback()

            # Tek puan (100) modunda "10" yazıldığında 3. rakam (100) beklenir; 11..99 veya 100 olunca geçer
            if self.max_puan >= 100:
                if len(metin) >= 3 or val == 100 or (len(metin) == 2 and val > 10):
                    self.sonraki_kutucuga_gec()
            else:
                max_hane = len(str(self.max_puan))
                if len(metin) >= max_hane or val == self.max_puan or (val > 0 and val * 10 > self.max_puan):
                    self.sonraki_kutucuga_gec()
        else:
            if self.hesapla_callback:
                self.hesapla_callback()

    def sonraki_kutucuga_gec(self):
        hedef_satir = self.satir
        hedef_sutun = self.sutun + 1
        
        # Eğer tek sütunlu sınavdaysak doğrudan alt öğrenciye geç
        if self.ilk_soru_sutun == self.son_soru_sutun:
            hedef_satir = self.satir + 1
            hedef_sutun = self.ilk_soru_sutun
        elif hedef_sutun > self.son_soru_sutun:
            hedef_sutun = self.ilk_soru_sutun
            hedef_satir = self.satir + 1

        if hedef_satir < self.toplam_satir:
            kutu = self.tablo.cellWidget(hedef_satir, hedef_sutun)
            if kutu and kutu.isEnabled():
                kutu.setFocus()
                kutu.selectAll()

    def onceki_kutucuga_gec(self):
        hedef_satir = self.satir
        hedef_sutun = self.sutun - 1
        if self.ilk_soru_sutun == self.son_soru_sutun:
            hedef_satir = self.satir - 1
            hedef_sutun = self.ilk_soru_sutun
        elif hedef_sutun < self.ilk_soru_sutun:
            hedef_sutun = self.son_soru_sutun
            hedef_satir = self.satir - 1

        if hedef_satir >= 0:
            kutu = self.tablo.cellWidget(hedef_satir, hedef_sutun)
            if kutu and kutu.isEnabled():
                kutu.setFocus()
                kutu.selectAll()

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Right):
            self.sonraki_kutucuga_gec()
        elif key == Qt.Key.Key_Left:
            self.onceki_kutucuga_gec()
        elif key == Qt.Key.Key_Down:
            if self.satir + 1 < self.toplam_satir:
                kutu = self.tablo.cellWidget(self.satir + 1, self.sutun)
                if kutu and kutu.isEnabled():
                    kutu.setFocus(); kutu.selectAll()
        elif key == Qt.Key.Key_Up:
            if self.satir - 1 >= 0:
                kutu = self.tablo.cellWidget(self.satir - 1, self.sutun)
                if kutu and kutu.isEnabled():
                    kutu.setFocus(); kutu.selectAll()
        else:
            super().keyPressEvent(event)


# -------------------------------------------------------------
# 3. ANA YÖNETİM PROGRAMI (ÇİFT MODLU: SORU BAZLI & TEK PUANLI)
# -------------------------------------------------------------
class OrtakSinavUygulamasi(QMainWindow):
    def __init__(self, kullanici_adi="Yönetici", raw_kullanici="arslanoglu", oda_kodu=""):
        super().__init__()
        self.is_initializing = True
        self._is_rebuilding = False
        self.tab_siniflar = None

        self.kullanici_adi = kullanici_adi
        self.raw_kullanici = sanitize_topic_part(raw_kullanici) or "arslanoglu"
        self.oda_kodu = sanitize_topic_part(oda_kodu)
        self.mobil_link = GITHUB_MOBIL_LINK

        # Büyük sınıflarda tuş vuruşu başına disk yazımını engelleyen gecikmeli kayıt zamanlayıcısı
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(500)
        self.save_timer.timeout.connect(lambda: self.veritabanini_kaydet(force=True))
        
        self.setWindowTitle("ARSLANOĞLU GROUP - MEB Ortak Sınav & e-Okul Entegrasyon Merkezi")
        self.setGeometry(50, 30, 1340, 880)
        
        self.sinav_bilgileri = {}
        self.siniflar = {}          # {"9-A": [{"no": "101", "ad_soyad": "Ali"}]}
        self.not_verileri = {}      # {"Matematik": {"formati": "soru_bazli", "9-A": {"101": ...}}}
        self.sube_kazanimlari = {}  # {"9-A": [{"soru_no": 1, "puan": 10, "kazanim": "..."}]}
        self.genel_kazanimlar = []
        self.sinav_formati = "soru_bazli" # "soru_bazli" veya "tek_puan"

        self.init_ui()
        self.veritabanini_yukle()
        if not self.oda_kodu:
            self.oda_kodu = secrets.token_hex(3)
        if hasattr(self, "txt_oda_kodu"):
            self.txt_oda_kodu.setText(self.oda_kodu)
        self.karekod_guncelle()
        self.is_initializing = False
        self.veritabanini_kaydet(force=True)

    def build_topic(self, prefix):
        if self.oda_kodu:
            return f"arslanoglu_{prefix}_{self.raw_kullanici}_{self.oda_kodu}"
        return f"arslanoglu_{prefix}_{self.raw_kullanici}"

    def guncel_mobil_link(self):
        params = {}
        if self.oda_kodu:
            params["oda"] = self.oda_kodu
        if self.raw_kullanici:
            params["u"] = self.raw_kullanici
        if params:
            return f"{GITHUB_MOBIL_LINK}?{urllib.parse.urlencode(params)}"
        return GITHUB_MOBIL_LINK

    def closeEvent(self, event):
        self.save_timer.stop()
        self.veritabanini_kaydet(force=True)
        super().closeEvent(event)

    def sube_kazanimlarini_al(self, sube_adi):
        if sube_adi in self.sube_kazanimlari and self.sube_kazanimlari[sube_adi]:
            return self.sube_kazanimlari[sube_adi]
        if self.genel_kazanimlar:
            return self.genel_kazanimlar
        return [{"soru_no": i+1, "puan": 10, "kazanim": f"Kazanım {i+1}"} for i in range(8)]

    def sube_secici_guncelle(self):
        mevcut = self.cmb_aktif_sube.currentText()
        self.cmb_aktif_sube.blockSignals(True)
        self.cmb_aktif_sube.clear()
        self.cmb_aktif_sube.addItem("Genel Şablon (Varsayılan)")
        for s in sorted(self.siniflar.keys()):
            self.cmb_aktif_sube.addItem(s)
        
        idx = self.cmb_aktif_sube.findText(mevcut)
        if idx != -1:
            self.cmb_aktif_sube.setCurrentIndex(idx)
        else:
            self.cmb_aktif_sube.setCurrentIndex(0)
        self.cmb_aktif_sube.blockSignals(False)

    def veritabanini_kaydet(self, force=False):
        if getattr(self, 'is_initializing', True) or getattr(self, '_is_rebuilding', False) or not hasattr(self, 'tab_siniflar') or self.tab_siniflar is None:
            return

        if not force:
            self.save_timer.start()
            return
        self.save_timer.stop()

        ders = self.txt_ders.text().strip() or "Genel"
        if ders not in self.not_verileri: 
            self.not_verileri[ders] = {}
        
        # Formatı ders bazlı kaydet (Karışmayı önleyen kilit)
        self.not_verileri[ders]["formati"] = self.sinav_formati

        for i in range(self.tab_siniflar.count()):
            sinif_adi = self.tab_siniflar.tabText(i)
            tablo = self.tab_siniflar.widget(i).tablo
            ogr_sayisi = len(self.siniflar.get(sinif_adi, []))

            if sinif_adi not in self.not_verileri[ders]:
                self.not_verileri[ders][sinif_adi] = {}

            if self.sinav_formati == "soru_bazli":
                soru_listesi = self.sube_kazanimlarini_al(sinif_adi)
                soru_sayisi = len(soru_listesi)

                for r in range(ogr_sayisi):
                    no = tablo.item(r, 0).text()
                    cmb_d = tablo.cellWidget(r, 2)
                    durum_str = cmb_d.currentText() if cmb_d else "Girdi"
                    
                    notlar = []
                    for s in range(soru_sayisi):
                        kutu = tablo.cellWidget(r, 3 + s)
                        notlar.append(kutu.text() if kutu else "")

                    self.not_verileri[ders][sinif_adi][no] = {
                        "scores": notlar,
                        "durum": durum_str
                    }
            else:
                # TEK PUANLI SİSTEM KAYDI
                for r in range(ogr_sayisi):
                    no = tablo.item(r, 0).text()
                    cmb_d = tablo.cellWidget(r, 2)
                    durum_str = cmb_d.currentText() if cmb_d else "Girdi"
                    
                    kutu = tablo.cellWidget(r, 3)
                    tek_not = kutu.text() if kutu else ""

                    self.not_verileri[ders][sinif_adi][no] = {
                        "tek_not": tek_not,
                        "durum": durum_str
                    }

        veri = {
            "oda_kodu": self.oda_kodu,
            "sinav_bilgileri": self.sinav_bilgileri,
            "sube_kazanimlari": self.sube_kazanimlari,
            "genel_kazanimlar": self.genel_kazanimlar,
            "siniflar": self.siniflar,
            "not_verileri": self.not_verileri
        }
        try:
            tmp_dosya = VERITABANI_DOSYASI + ".tmp"
            with open(tmp_dosya, "w", encoding="utf-8") as f:
                json.dump(veri, f, ensure_ascii=False, indent=2)
            os.replace(tmp_dosya, VERITABANI_DOSYASI)
        except Exception:
            pass

    def veritabanini_yukle(self):
        if not os.path.exists(VERITABANI_DOSYASI): 
            return
        try:
            with open(VERITABANI_DOSYASI, "r", encoding="utf-8") as f:
                veri = json.load(f)

            if not self.oda_kodu and veri.get("oda_kodu"):
                self.oda_kodu = sanitize_topic_part(veri.get("oda_kodu"))

            self.sinav_bilgileri = veri.get("sinav_bilgileri", {})
            self.sube_kazanimlari = veri.get("sube_kazanimlari", {})
            self.genel_kazanimlar = veri.get("genel_kazanimlar", [])
            self.siniflar = veri.get("siniflar", {})
            self.not_verileri = veri.get("not_verileri", {})

            if "kazanim_verileri" in veri and not self.genel_kazanimlar:
                self.genel_kazanimlar = veri.get("kazanim_verileri", [])

            if self.sinav_bilgileri:
                self.txt_okul.setText(self.sinav_bilgileri.get("okul", ""))
                self.txt_ogretmen.setText(self.sinav_bilgileri.get("ogretmen", self.kullanici_adi))
                self.txt_mudur.setText(self.sinav_bilgileri.get("mudur", ""))
                self.txt_ders.setText(self.sinav_bilgileri.get("ders", "Matematik"))
                self.txt_sinav.setText(self.sinav_bilgileri.get("sinav", "1. Dönem 1. Ortak Yazılı"))

            ders = self.txt_ders.text().strip() or "Genel"
            ders_bilgisi = self.not_verileri.get(ders, {})
            self.sinav_formati = ders_bilgisi.get("formati", "soru_bazli")
            self.cmb_sinav_formati.blockSignals(True)
            self.cmb_sinav_formati.setCurrentIndex(0 if self.sinav_formati == "soru_bazli" else 1)
            self.cmb_sinav_formati.blockSignals(False)

            self.sube_secici_guncelle()
            self.soru_tablosunu_kur()
            self.tum_tablolari_yeniden_ciz()

        except Exception as e:
            print("Yükleme hatası:", e)

    def init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_h_layout = QHBoxLayout(self.central_widget)
        self.main_h_layout.setContentsMargins(0, 0, 0, 0)
        self.main_h_layout.setSpacing(0)

        # SOL SIDEBAR (PASTEL & MAT TAŞ TONU)
        self.sidebar = QFrame()
        self.sidebar.setFixedWidth(295)
        self.sidebar.setStyleSheet("""
            QFrame { background-color: #ECE7DD; border-right: 1px solid #DDD6C7; }
            QPushButton.menu-btn { 
                background-color: transparent; 
                color: #5C626E; 
                font-weight: 700; 
                font-size: 12.5px; 
                text-align: left; 
                padding: 12px 18px; 
                border: none; 
                border-left: 4px solid transparent; 
            }
            QPushButton.menu-btn:hover { background-color: #E3DDD0; color: #2B2E35; }
            QPushButton.menu-btn:checked { 
                background-color: #FCFBF8; 
                color: #74561D; 
                border-left: 4px solid #A8833D; 
                font-weight: 800; 
            }
        """)
        
        sidebar_scroll = QScrollArea()
        sidebar_scroll.setWidgetResizable(True)
        sidebar_scroll.setFrameShape(QFrame.Shape.NoFrame)
        sidebar_scroll.setStyleSheet("background: transparent;")
        
        sidebar_content = QWidget()
        sidebar_layout = QVBoxLayout(sidebar_content)
        sidebar_layout.setContentsMargins(0, 14, 0, 18)

        # Logo (Yeni Kurumsal Arma)
        logo_kutu = QVBoxLayout()
        logo_kutu.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_logo = QLabel()
        if os.path.exists(LOGO_YOLU):
            pixmap = QPixmap(LOGO_YOLU).scaled(190, 128, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pixmap)
            lbl_logo.setStyleSheet("background-color: #141518; border: 1.5px solid #DCC89B; border-radius: 12px; padding: 5px;")
        else:
            lbl_logo.setText("ARSLANOĞLU GROUP")
            lbl_logo.setStyleSheet("color: #74561D; font-size: 16px; font-weight: 900; text-align: center;")
        logo_kutu.addWidget(lbl_logo, alignment=Qt.AlignmentFlag.AlignCenter)
        sidebar_layout.addLayout(logo_kutu)

        sidebar_layout.addSpacing(10)

        # 4 AŞAMA BUTONU
        self.btn_grup = QButtonGroup(self)
        self.btn_grup.setExclusive(True)

        self.btn_modul_temel = QPushButton("  1️⃣  Temel Bilgiler && Format")
        self.btn_modul_not = QPushButton("  2️⃣  Puan Tabloları (Merkez)")
        self.btn_modul_eokul = QPushButton("  3️⃣  e-Okul Not İşlemleri")
        self.btn_modul_rapor = QPushButton("  4️⃣  Raporlar && Analiz")

        for i, btn in enumerate([self.btn_modul_temel, self.btn_modul_not, self.btn_modul_eokul, self.btn_modul_rapor]):
            btn.setProperty("class", "menu-btn")
            btn.setCheckable(True)
            self.btn_grup.addButton(btn, i)
            sidebar_layout.addWidget(btn)

        self.btn_modul_temel.setChecked(True)
        sidebar_layout.addSpacing(10)

        # KAREKOD PANELİ
        qr_cerceve = QFrame()
        qr_cerceve.setStyleSheet("background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 12px; margin: 0 10px; padding: 8px;")
        qr_layout = QVBoxLayout(qr_cerceve)
        qr_layout.setContentsMargins(6, 6, 6, 6)

        lbl_qr_baslik = QLabel("📱 <b>MOBİL NOT MASASI</b>")
        lbl_qr_baslik.setStyleSheet("color: #74561D; font-size: 11px; letter-spacing: 0.8px; border: none;")
        lbl_qr_baslik.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr_layout.addWidget(lbl_qr_baslik)

        self.lbl_qr_gorsel = QLabel()
        self.lbl_qr_gorsel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_qr_gorsel.setFixedSize(130, 130)
        self.lbl_qr_gorsel.setStyleSheet("background-color: #FFFFFF; border: 1px solid #E5DFD2; border-radius: 8px; padding: 3px;")
        qr_layout.addWidget(self.lbl_qr_gorsel, alignment=Qt.AlignmentFlag.AlignCenter)

        btn_ac_link = QPushButton("🔗 Tarayıcıda Aç")
        btn_ac_link.setStyleSheet("""
            QPushButton {
                background-color: #F3EAD6;
                color: #74561D;
                font-weight: bold;
                font-size: 10.5px;
                padding: 6px;
                border-radius: 7px;
                border: 1px solid #DCC89B;
            }
            QPushButton:hover { background-color: #EAE0C5; }
        """)
        btn_ac_link.clicked.connect(self.mobil_sayfayi_tarayicida_ac)
        qr_layout.addWidget(btn_ac_link)

        # ÖZEL SENKRONİZASYON ODA KODU
        oda_row = QHBoxLayout()
        oda_row.setSpacing(4)
        self.txt_oda_kodu = QLineEdit(self.oda_kodu)
        self.txt_oda_kodu.setPlaceholderText("Oda Kodu (Örn: a7k9m2)")
        self.txt_oda_kodu.setStyleSheet("background-color: #F5F2EB; color: #34577D; border: 1px solid #D5CEC0; border-radius: 6px; padding: 4px 6px; font-size: 10.5px; font-weight: bold;")
        oda_row.addWidget(self.txt_oda_kodu)

        btn_oda_uygula = QPushButton("🔒 Uygula")
        btn_oda_uygula.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; font-size: 10px; padding: 5px 8px; border-radius: 6px; border: none;")
        btn_oda_uygula.clicked.connect(self.oda_kodunu_guncelle)
        oda_row.addWidget(btn_oda_uygula)
        qr_layout.addLayout(oda_row)

        btn_sheet_ac = QPushButton("📊 OYSS Google Tablosunu Aç")
        btn_sheet_ac.setStyleSheet("""
            QPushButton {
                background-color: #E5F0EA;
                color: #2D6246;
                font-weight: bold;
                font-size: 10px;
                padding: 6px;
                border-radius: 7px;
                border: 1px solid #B9D4C5;
            }
            QPushButton:hover { background-color: #D7E8DF; }
        """)
        btn_sheet_ac.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GOOGLE_TABLO_EDIT_LINKI)))
        qr_layout.addWidget(btn_sheet_ac)

        lbl_talimatlar = QLabel(
            "<b>📋 TELEFON HIZLI KURULUM:</b><br>"
            "• <b>Okutun:</b> Karekodu kameraya tutun (Oda kodu otomatik tanımlanır).<br>"
            "• <b>Ana Ekrana Ekleyin:</b><br>"
            "  - <i>Apple:</i> Safari > Paylaş ➔ Ana Ekrana Ekle<br>"
            "  - <i>Android:</i> Chrome > Üç Nokta ➔ Uygulamayı Yükle<br>"
            "• <b>Notları Girin:</b> Okulda okuyup girin.<br>"
            "• <b>Buluta Aktarın:</b> Sağ üstteki <b>'☁️ Bulut'</b> butonuna basın!"
        )
        lbl_talimatlar.setStyleSheet("color: #686E7A; font-size: 9.5px; line-height: 1.4; background-color: #F5F2EB; padding: 8px; border-radius: 8px; border: 1px dashed #D5CEC0;")
        lbl_talimatlar.setWordWrap(True)
        qr_layout.addWidget(lbl_talimatlar)

        sidebar_layout.addWidget(qr_cerceve)
        sidebar_layout.addSpacing(10)

        # Durum Göstergesi
        status_box = QFrame()
        status_box.setStyleSheet("background: transparent; border: none; padding-left: 14px;")
        sb_layout = QVBoxLayout(status_box)
        sb_layout.setContentsMargins(0, 0, 0, 0)
        sb_layout.setSpacing(3)

        lbl_user = QLabel(f"👤 Aktif Kullanıcı: <b>{self.kullanici_adi}</b>")
        lbl_user.setStyleSheet("color: #74561D; font-size: 11px; border: none;")
        lbl_db = QLabel("● Çevrimdışı Veritabanı Aktif")
        lbl_db.setStyleSheet("color: #2D6246; font-size: 10px; font-weight: bold; border: none;")
        lbl_cloud = QLabel("● Sınırsız Bulut Paketi Hazır")
        lbl_cloud.setStyleSheet("color: #34577D; font-size: 10px; font-weight: bold; border: none;")

        sb_layout.addWidget(lbl_user)
        sb_layout.addWidget(lbl_db)
        sb_layout.addWidget(lbl_cloud)
        sidebar_layout.addWidget(status_box)

        sidebar_scroll.setWidget(sidebar_content)
        sb_outer_layout = QVBoxLayout(self.sidebar)
        sb_outer_layout.setContentsMargins(0, 0, 0, 0)
        sb_outer_layout.addWidget(sidebar_scroll)

        self.main_h_layout.addWidget(self.sidebar)

        # SAĞ İÇERİK ALANI (PASTEL & MAT KAĞIT TONU)
        self.sag_alan = QWidget()
        self.sag_alan.setStyleSheet("""
            QWidget { background-color: #F5F2EB; }
            QLabel { color: #2B2E35; }
            QTableWidget {
                background-color: #FCFBF8;
                border: 1px solid #DDD6C7;
                border-radius: 10px;
                gridline-color: #E5DFD2;
                color: #2B2E35;
            }
            QHeaderView::section {
                background-color: #ECE7DD;
                color: #4A4E57;
                font-weight: bold;
                border: 1px solid #DDD6C7;
                padding: 7px;
                font-size: 12px;
            }
        """)
        self.sag_alan_layout = QVBoxLayout(self.sag_alan)
        self.sag_alan_layout.setContentsMargins(24, 14, 24, 14)

        self.stacked_pages = QStackedWidget()
        self.sag_alan_layout.addWidget(self.stacked_pages)

        self.sayfa_temel = self.olustur_temel_bilgiler_modulu()
        self.sayfa_notlar = self.olustur_not_islemleri_modulu()
        self.sayfa_eokul = self.olustur_eokul_modulu()
        self.sayfa_raporlar = self.olustur_raporlar_modulu()

        self.stacked_pages.addWidget(self.sayfa_temel)
        self.stacked_pages.addWidget(self.sayfa_notlar)
        self.stacked_pages.addWidget(self.sayfa_eokul)
        self.stacked_pages.addWidget(self.sayfa_raporlar)

        self.main_h_layout.addWidget(self.sag_alan)
        self.btn_grup.idClicked.connect(self.modul_degistir)

        self.karekod_guncelle()

    def olustur_ince_durum_seridi(self, asama_no, baslik, kisa_ipucu):
        serit = QFrame()
        serit.setFixedHeight(38)
        serit.setStyleSheet("""
            QFrame {
                background-color: #FCFBF8;
                border: 1px solid #DDD6C7;
                border-left: 4px solid #A8833D;
                border-radius: 8px;
                padding: 2px 12px;
            }
        """)
        s_layout = QHBoxLayout(serit)
        s_layout.setContentsMargins(5, 0, 10, 0)

        lbl_asama = QLabel(f"<b>AŞAMA {asama_no}: {baslik.upper()}</b>")
        lbl_asama.setStyleSheet("color: #74561D; font-size: 12px; font-weight: bold; border: none;")
        s_layout.addWidget(lbl_asama)

        s_layout.addStretch()

        lbl_ipucu = QLabel(f"💡 {kisa_ipucu}")
        lbl_ipucu.setStyleSheet("color: #686E7A; font-size: 11px; border: none;")
        s_layout.addWidget(lbl_ipucu)

        return serit

    def olustur_rehber_banneri(self, asama_no, baslik, aciklama, adimlar=None):
        return self.olustur_ince_durum_seridi(asama_no, baslik, aciklama)

    def oda_kodunu_guncelle(self):
        yeni_kod = sanitize_topic_part(self.txt_oda_kodu.text())
        self.oda_kodu = yeni_kod
        self.txt_oda_kodu.setText(yeni_kod)
        self.veritabanini_kaydet(force=True)
        self.karekod_guncelle()
        QMessageBox.information(
            self, "Oda Kodu Güncellendi 🔒",
            f"Özel senkronizasyon kanalı güncellendi.\n\n"
            f"Kurulum Kanalı: <b>{self.build_topic('setup')}</b>\n"
            f"Not Kanalı: <b>{self.build_topic('sync')}</b>\n\n"
            "Karekod yeni oda kodunuzla yenilendi."
        )

    def mobil_sayfayi_tarayicida_ac(self):
        QDesktopServices.openUrl(QUrl(self.guncel_mobil_link()))

    def karekod_guncelle(self):
        hedef_link = self.guncel_mobil_link()
        try:
            import qrcode
            qr = qrcode.QRCode(version=1, box_size=3, border=1)
            qr.add_data(hedef_link)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            pix = QPixmap()
            pix.loadFromData(buf.getvalue())
            if not pix.isNull():
                self.lbl_qr_gorsel.setPixmap(pix)
                return
        except Exception:
            pass

        encoded_link = urllib.parse.quote(hedef_link, safe='')
        sunucular = [
            f"https://quickchart.io/qr?size=130&text={encoded_link}",
            f"https://api.qrserver.com/v1/create-qr-code/?size=130x130&margin=2&data={encoded_link}"
        ]

        ctx = ssl._create_unverified_context()
        for url in sunucular:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=4, context=ctx) as response:
                    qr_bytes = response.read()

                pix = QPixmap()
                pix.loadFromData(qr_bytes)
                if not pix.isNull():
                    self.lbl_qr_gorsel.setPixmap(pix)
                    return
            except Exception:
                continue

        self.lbl_qr_gorsel.setStyleSheet("background-color: #21262d; color: #d4af37; border-radius: 6px; padding: 5px;")
        self.lbl_qr_gorsel.setText("🌐\nLİNKE GİT")

    def modul_degistir(self, modul_id):
        self.veritabanini_kaydet(force=True)
        if modul_id == 0:
            self.sube_secici_guncelle()
            
        if modul_id in [1, 2, 3]:
            self.sinav_bilgileri = {
                "okul": self.txt_okul.text(),
                "ogretmen": self.txt_ogretmen.text(),
                "mudur": self.txt_mudur.text(),
                "ders": self.txt_ders.text(),
                "sinav": self.txt_sinav.text()
            }
        self.stacked_pages.setCurrentIndex(modul_id)

    # -----------------------------------------------------------------
    # 1. AŞAMA: TEMEL BİLGİLER VE FORMAT SEÇİMİ
    # -----------------------------------------------------------------
    def olustur_temel_bilgiler_modulu(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)

        serit = self.olustur_ince_durum_seridi("1", "Sınav Formatı ve Kurum Masası", "Sınav formatınızı (Ortak Yazılı veya Seçmeli Tek Puan) belirleyip şube ayarlarını yapabilirsiniz.")
        layout.addWidget(serit)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # SOL PANEL: SABİT BİLGİLER + FORMAT SEÇİCİ
        sol_panel = QFrame()
        sol_panel.setStyleSheet("""
            QFrame { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; padding: 12px; }
            QLabel { border: none; padding: 0px; background: transparent; color: #2B2E35; }
            QLineEdit, QComboBox {
                background-color: #F5F2EB;
                color: #2B2E35;
                font-weight: 700;
                border: 1.5px solid #DDD6C7;
                border-radius: 8px;
                padding: 8px 10px;
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus {
                background-color: #FFFFFF;
                color: #1F2228;
                border: 2px solid #A8833D;
            }
        """)
        sol_layout = QVBoxLayout(sol_panel)

        sol_baslik = QLabel("<b>📌 SABİT KURUM VE DERS BİLGİLERİ</b>")
        sol_baslik.setStyleSheet("color: #74561D; font-size: 12px; margin-bottom: 5px;")
        sol_layout.addWidget(sol_baslik)

        self.txt_okul = QLineEdit("Atatürk Anadolu Lisesi")
        self.txt_ogretmen = QLineEdit(self.kullanici_adi)
        self.txt_mudur = QLineEdit("Mehmet Demir")
        self.txt_ders = QLineEdit("Matematik")
        self.txt_sinav = QLineEdit("1. Dönem 1. Ortak Yazılı")

        # 🔴 SINAV FORMATI SEÇİCİ
        self.cmb_sinav_formati = QComboBox()
        self.cmb_sinav_formati.addItems([
            "📊 Soru Bazlı Ortak Sınav (Kazanım Analizli)",
            "🎯 Tek Puanlı Klasik Sınav (Seçmeli Dersler / 100 Üzerinden)"
        ])
        self.cmb_sinav_formati.currentIndexChanged.connect(self.sinav_formati_degisti)

        for l_text, ed in [("Sınav Formatı:", self.cmb_sinav_formati),
                           ("Okul Adı:", self.txt_okul), ("Ders Öğretmeni:", self.txt_ogretmen),
                           ("Okul Müdürü:", self.txt_mudur), ("Ders Adı:", self.txt_ders),
                           ("Sınav Adı / Dönemi:", self.txt_sinav)]:
            sol_layout.addWidget(QLabel(f"<b>{l_text}</b>"))
            sol_layout.addWidget(ed)

        sol_layout.addStretch()
        splitter.addWidget(sol_panel)

        # SAĞ PANEL: KAZANIM MASASI
        self.sag_panel = QFrame()
        self.sag_panel.setObjectName("sagPanel")
        self.sag_panel.setStyleSheet("""
            QFrame#sagPanel { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }
            QLabel { border: none; padding: 0px; background: transparent; color: #2B2E35; }
            QLineEdit, QSpinBox, QComboBox {
                background-color: #F5F2EB;
                color: #2B2E35;
                font-weight: 700;
                border: 1.5px solid #DDD6C7;
                border-radius: 7px;
                padding: 6px 10px;
                font-size: 12.5px;
            }
            QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
                background-color: #FFFFFF;
                color: #1F2228;
                border: 2px solid #A8833D;
            }
        """)
        self.sag_layout = QVBoxLayout(self.sag_panel)
        self.sag_layout.setContentsMargins(14, 14, 14, 14)

        sag_ust_bar = QHBoxLayout()
        self.lbl_kazanim_baslik = QLabel("<b>Soru Puanları ve MEB Kazanım Eşleştirmesi:</b>")
        sag_ust_bar.addWidget(self.lbl_kazanim_baslik)
        sag_ust_bar.addStretch()

        self.btn_eda_cek = QPushButton("📋 EDA'dan Kazanımları Çek")
        self.btn_eda_cek.setStyleSheet("background-color: #5278A3; color: #FCFBF8; font-weight: bold; padding: 7px 12px; border-radius: 7px; border: none;")
        self.btn_eda_cek.clicked.connect(self.ac_eda_kazanim_sihirbazi)
        sag_ust_bar.addWidget(self.btn_eda_cek)

        btn_subeleri_tazele = QPushButton("🔄 Şubeleri Çek")
        btn_subeleri_tazele.setStyleSheet("background-color: #E6EEF6; color: #34577D; font-weight: bold; padding: 7px 12px; border-radius: 7px; border: 1px solid #BFD2E6;")
        btn_subeleri_tazele.clicked.connect(self.sube_secici_guncelle)
        sag_ust_bar.addWidget(btn_subeleri_tazele)
        self.sag_layout.addLayout(sag_ust_bar)
        
        self.tablo_kazanim = QTableWidget()
        self.tablo_kazanim.setColumnCount(3)
        self.tablo_kazanim.setHorizontalHeaderLabels(["Soru No", "Puan", "MEB Kazanım Kodu ve Açıklaması"])
        self.tablo_kazanim.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tablo_kazanim.setColumnWidth(0, 80)
        self.tablo_kazanim.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tablo_kazanim.setColumnWidth(1, 90)
        self.tablo_kazanim.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tablo_kazanim.verticalHeader().setDefaultSectionSize(44)
        self.tablo_kazanim.verticalHeader().setVisible(False)
        self.sag_layout.addWidget(self.tablo_kazanim)

        self.lbl_toplam_puan = QLabel("<b>Toplam Sınav Puanı: 0 / 100</b>")
        self.sag_layout.addWidget(self.lbl_toplam_puan)

        # ALT KONTROL KUTUSU
        self.alt_kontrol_kutu = QFrame()
        self.alt_kontrol_kutu.setStyleSheet("""
            QFrame {
                background-color: #F5F2EB;
                border: 1px solid #DDD6C7;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        alt_layout = QVBoxLayout(self.alt_kontrol_kutu)
        alt_layout.setSpacing(8)

        satir1 = QHBoxLayout()
        satir1.addWidget(QLabel("<b>Şube Seç:</b>"))
        
        self.cmb_aktif_sube = QComboBox()
        self.cmb_aktif_sube.setMinimumWidth(180)
        self.cmb_aktif_sube.addItem("Genel Şablon (Varsayılan)")
        self.cmb_aktif_sube.currentIndexChanged.connect(self.aktif_sube_degisti)
        satir1.addWidget(self.cmb_aktif_sube)

        satir1.addSpacing(15)
        self.lbl_soru_sayisi_etiket = QLabel("<b>Soru Sayısı:</b>")
        satir1.addWidget(self.lbl_soru_sayisi_etiket)
        
        self.spin_soru_sayisi = QSpinBox()
        self.spin_soru_sayisi.setRange(1, 30)
        self.spin_soru_sayisi.setValue(8)
        satir1.addWidget(self.spin_soru_sayisi)

        self.btn_tablo_kur = QPushButton("🔄 Tabloyu Kur")
        self.btn_tablo_kur.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; padding: 6px 12px; font-weight: bold; border-radius: 7px;")
        self.btn_tablo_kur.clicked.connect(self.soru_tablosunu_kur)
        satir1.addWidget(self.btn_tablo_kur)
        satir1.addStretch()
        alt_layout.addLayout(satir1)

        satir2 = QHBoxLayout()
        self.btn_sube_kaydet = QPushButton("💾 Bu Şubenin Kazanımlarını Kaydet")
        self.btn_sube_kaydet.setStyleSheet("background-color: #4E8568; color: #FCFBF8; padding: 9px 16px; font-weight: 800; border-radius: 7px; font-size: 12.5px; border: none;")
        self.btn_sube_kaydet.clicked.connect(self.aktif_subenin_kazanimlarini_kaydet)
        satir2.addWidget(self.btn_sube_kaydet)

        self.btn_kopyala_tum = QPushButton("📋 Bu Kazanımları Tüm Şubelere Kopyala")
        self.btn_kopyala_tum.setStyleSheet("background-color: #7A6B99; color: #FCFBF8; padding: 9px 16px; font-weight: bold; border-radius: 7px; font-size: 12px; border: none;")
        self.btn_kopyala_tum.clicked.connect(self.kazanimlari_tum_subelere_kopyala)
        satir2.addWidget(self.btn_kopyala_tum)
        satir2.addStretch()
        alt_layout.addLayout(satir2)

        self.sag_layout.addWidget(self.alt_kontrol_kutu)

        splitter.addWidget(self.sag_panel)
        splitter.setSizes([330, 670])
        layout.addWidget(splitter)

        self.soru_tablosunu_kur()
        return widget

    # 🔴 FORMAT DEĞİŞİKLİĞİNDE ARAYÜZÜ İZOLE EDEN VE GÜNCELLEYEN MOTOR
    def sinav_formati_degisti(self, index):
        self.sinav_formati = "tek_puan" if index == 1 else "soru_bazli"
        
        # Tek puanlı sistemde sağ panel sadeleşir
        if self.sinav_formati == "tek_puan":
            self.lbl_kazanim_baslik.setText("<b>🎯 Seçmeli Ders Formatı: 100 Üzerinden Tek Not Girişi Aktif</b>")
            self.tablo_kazanim.setVisible(False)
            self.lbl_toplam_puan.setVisible(False)
            self.btn_eda_cek.setVisible(False)
            self.lbl_soru_sayisi_etiket.setVisible(False)
            self.spin_soru_sayisi.setVisible(False)
            self.btn_tablo_kur.setVisible(False)
            self.btn_sube_kaydet.setVisible(False)
            self.btn_kopyala_tum.setVisible(False)
        else:
            self.lbl_kazanim_baslik.setText("<b>Soru Puanları ve MEB Kazanım Eşleştirmesi:</b>")
            self.tablo_kazanim.setVisible(True)
            self.lbl_toplam_puan.setVisible(True)
            self.btn_eda_cek.setVisible(True)
            self.lbl_soru_sayisi_etiket.setVisible(True)
            self.spin_soru_sayisi.setVisible(True)
            self.btn_tablo_kur.setVisible(True)
            self.btn_sube_kaydet.setVisible(True)
            self.btn_kopyala_tum.setVisible(True)
            self.soru_tablosunu_kur()

        # Tabloları bu formata göre yeniden çiz
        self.tum_tablolari_yeniden_ciz()
        self.veritabanini_kaydet()

    def aktif_sube_degisti(self, index):
        sube = self.cmb_aktif_sube.currentText()
        if sube == "Genel Şablon (Varsayılan)":
            self.lbl_kazanim_baslik.setText("<b>Soru Puanları ve MEB Kazanım Eşleştirmesi (Genel Şablon):</b>")
        else:
            self.lbl_kazanim_baslik.setText(f"<b>{sube} Şubesi Özel Soru Puanları ve Kazanımları:</b>")
        
        mevcut_kazanimlar = self.sube_kazanimlarini_al(sube)
        self.spin_soru_sayisi.setValue(len(mevcut_kazanimlar))
        self.soru_tablosunu_kur()

    def aktif_subenin_kazanimlarini_kaydet(self):
        self.veritabanini_kaydet(force=True)
        self.guncelle_toplam_puan()
        aktif_sube = self.cmb_aktif_sube.currentText()
        
        if aktif_sube in self.siniflar:
            self.sinif_sekmesini_guncelle(aktif_sube)

        self.veritabanini_kaydet(force=True)
        QMessageBox.information(self, "Kaydedildi 🎉", f"<b>{aktif_sube}</b> şubesinin soru sayısı, puanları ve kazanımları başarıyla kaydedildi! (Mevcut notlar korundu)")

    def sinif_sekmesini_guncelle(self, sinif_adi):
        # Mevcut notları kaybetmeden sekmeyi yeniden oluştur (Bug #3 düzeltmesi)
        self.veritabanini_kaydet(force=True)
        ders = self.txt_ders.text().strip() or "Genel"
        not_haritasi = self.not_verileri.get(ders, {}).get(sinif_adi, {})

        self._is_rebuilding = True
        try:
            for i in range(self.tab_siniflar.count()):
                if self.tab_siniflar.tabText(i) == sinif_adi:
                    ogrenciler = self.siniflar[sinif_adi]
                    self.tab_siniflar.removeTab(i)
                    self.sinif_sekmesi_olustur(sinif_adi, ogrenciler)
                    yeni_widget = self.tab_siniflar.widget(self.tab_siniflar.count() - 1)
                    self.tab_siniflar.insertTab(i, yeni_widget, sinif_adi)
                    self._tabloyu_notlarla_doldur(yeni_widget.tablo, sinif_adi, ogrenciler, not_haritasi)
                    break
        finally:
            self._is_rebuilding = False

    def kazanimlari_tum_subelere_kopyala(self):
        aktif_sube = self.cmb_aktif_sube.currentText()
        kaynak_kazanimlar = self.sube_kazanimlarini_al(aktif_sube)

        if not self.siniflar:
            QMessageBox.information(self, "Bilgi", "Henüz 2. Aşamadan şube eklenmemiş. Kazanımlar genel şablona kaydedildi.")
            self.genel_kazanimlar = [dict(k) for k in kaynak_kazanimlar]
            self.veritabanini_kaydet()
            return

        cevap = QMessageBox.question(
            self, "Tüm Şubelere Kopyala",
            f"<b>{aktif_sube}</b> soru sayısı ve kazanım dağılımı mevcut tüm şubelere ({', '.join(self.siniflar.keys())}) kopyalansın mı?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if cevap == QMessageBox.StandardButton.Yes:
            self.genel_kazanimlar = [dict(k) for k in kaynak_kazanimlar]
            for s in self.siniflar.keys():
                self.sube_kazanimlari[s] = [dict(k) for k in kaynak_kazanimlar]
            
            self.veritabanini_kaydet()
            self.tum_tablolari_yeniden_ciz()
            QMessageBox.information(self, "Başarılı 🎉", "Kazanım şablonu tüm şubelere başarıyla uygulandı!")

    def soru_tablosunu_kur(self):
        if self.sinav_formati == "tek_puan":
            return

        soru_sayisi = self.spin_soru_sayisi.value()
        self.tablo_kazanim.setRowCount(soru_sayisi)
        varsayilan_puan = str(100 // soru_sayisi)

        aktif_sube = self.cmb_aktif_sube.currentText()
        mevcut_kazanimlar = self.sube_kazanimlarini_al(aktif_sube)

        stil_puan = "background-color: #FCFBF8; color: #2B2E35; font-weight: 800; font-size: 13.5px; border: 1.5px solid #DDD6C7; border-radius: 6px; padding: 4px;"
        stil_kazanim = "background-color: #FCFBF8; color: #2B2E35; font-weight: 600; font-size: 13px; border: 1.5px solid #DDD6C7; border-radius: 6px; padding: 6px 10px;"

        for i in range(soru_sayisi):
            item_no = QTableWidgetItem(f"Soru {i+1}")
            item_no.setFlags(Qt.ItemFlag.ItemIsEnabled)
            item_no.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_no.setForeground(QColor("#74561D"))
            item_no.setBackground(QColor("#F5F2EB"))
            font_no = QFont(); font_no.setBold(True)
            item_no.setFont(font_no)
            self.tablo_kazanim.setItem(i, 0, item_no)

            eski_puan = str(mevcut_kazanimlar[i]["puan"]) if i < len(mevcut_kazanimlar) else varsayilan_puan
            item_puan = QLineEdit(eski_puan)
            item_puan.setAlignment(Qt.AlignmentFlag.AlignCenter)
            item_puan.setMaxLength(3)
            item_puan.setStyleSheet(stil_puan)
            item_puan.textChanged.connect(self.guncelle_toplam_puan)
            self.tablo_kazanim.setCellWidget(i, 1, item_puan)

            eski_metin = mevcut_kazanimlar[i]["kazanim"] if i < len(mevcut_kazanimlar) else f"Kazanım {i+1}: Temel kavram ve becerileri açıklar."
            item_kazanim = QLineEdit(eski_metin)
            item_kazanim.setStyleSheet(stil_kazanim)
            item_kazanim.textChanged.connect(self.guncelle_toplam_puan)
            self.tablo_kazanim.setCellWidget(i, 2, item_kazanim)

        self.guncelle_toplam_puan()

    def guncelle_toplam_puan(self):
        if self.sinav_formati == "tek_puan":
            return

        toplam = 0
        guncel_liste = []
        
        for i in range(self.tablo_kazanim.rowCount()):
            p_widget = self.tablo_kazanim.cellWidget(i, 1)
            p_text = p_widget.text().strip() if p_widget else "0"
            puan = int(p_text) if p_text.isdigit() else 0
            toplam += puan

            k_widget = self.tablo_kazanim.cellWidget(i, 2)
            metin = k_widget.text().strip() if k_widget else f"Kazanım {i+1}"
            guncel_liste.append({"soru_no": i + 1, "puan": puan, "kazanim": metin})

        aktif_sube = self.cmb_aktif_sube.currentText()
        if aktif_sube == "Genel Şablon (Varsayılan)":
            self.genel_kazanimlar = guncel_liste
        else:
            self.sube_kazanimlari[aktif_sube] = guncel_liste

        renk = "#2D6246" if toplam == 100 else "#8F3D3D"
        self.lbl_toplam_puan.setText(f"<b style='color:{renk}; font-size:14px;'>Toplam Puan: {toplam} / 100</b>")
        self.veritabanini_kaydet()

    def ac_eda_kazanim_sihirbazi(self):
        d = QDialog(self)
        d.setWindowTitle("EDA / Müfredat Soru Dağılım Sihirbazı")
        d.setGeometry(150, 100, 720, 540)
        d_layout = QVBoxLayout(d)

        d_layout.addWidget(QLabel("<b>EDA / Senaryo Tablosundan Kopyaladığınız Metni Yapıştırın:</b>"))
        txt_eda = QTextEdit()
        txt_eda.setStyleSheet("background-color: #f8fafc; color: #0f172a; font-size: 13px; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 8px;")
        txt_eda.setPlaceholderText(
            "EDA veya senaryo tablosundan kopyaladığınız metni buraya yapıştırın...\n\n"
            "Örnek format:\n"
            "1. Soru  MAT.9.1.1. Önermeleri açıklar  10 Puan\n"
            "2. Soru  MAT.9.1.2. Bileşik önermeleri kurar  15 Puan\n"
            "veya sadece satır satır kazanım listesi..."
        )
        d_layout.addWidget(txt_eda)

        btn_cozumle = QPushButton("⚡ Kazanımları Ayıkla ve Tabloya Doldur")
        btn_cozumle.setStyleSheet("background-color: #0969da; color: white; font-weight: bold; padding: 12px; font-size: 13px; border-radius: 6px;")
        
        def eda_cozumle():
            metin = txt_eda.toPlainText().strip()
            if not metin:
                QMessageBox.warning(d, "Uyarı", "Lütfen metin yapıştırınız!")
                return

            satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
            yeni_kazanimlar = []

            for sat in satirlar:
                if any(b in sat.upper() for b in ["KONU SORU", "SENARYO", "KAZANIM TABLOSU"]):
                    continue

                sayilar = re.findall(r'\b\d{1,3}\b', sat)
                puan = 10
                if sayilar:
                    puan_aday = int(sayilar[-1])
                    if 1 <= puan_aday <= 100:
                        puan = puan_aday

                temiz_metin = re.sub(r'^(?:Soru\s*\d+|\d+\s*[\.\-\)]|\d+\.\s*Soru)', '', sat, flags=re.IGNORECASE).strip()
                temiz_metin = re.sub(r'\b\d{1,3}\s*(?:Puan|p)?\b', '', temiz_metin, flags=re.IGNORECASE).strip()

                if len(temiz_metin) >= 3:
                    s_no = len(yeni_kazanimlar) + 1
                    yeni_kazanimlar.append({"soru_no": s_no, "puan": puan, "kazanim": temiz_metin})

            if yeni_kazanimlar:
                self.spin_soru_sayisi.setValue(len(yeni_kazanimlar))
                aktif_sube = self.cmb_aktif_sube.currentText()
                if aktif_sube == "Genel Şablon (Varsayılan)":
                    self.genel_kazanimlar = yeni_kazanimlar
                else:
                    self.sube_kazanimlari[aktif_sube] = yeni_kazanimlar

                self.soru_tablosunu_kur()
                QMessageBox.information(d, "Başarılı 🎉", f"Toplam <b>{len(yeni_kazanimlar)}</b> sorunun kazanımı başarıyla aktarıldı!")
                d.accept()
            else:
                QMessageBox.warning(d, "Bulunamadı", "Metin içinden geçerli kazanım satırları ayıklanamadı.")

        btn_cozumle.clicked.connect(eda_cozumle)
        d_layout.addWidget(btn_cozumle)
        d.exec()

    # -------------------------------------------------------------
    # 2. AŞAMA: MERKEZİ PUAN TABLOLARI
    # -------------------------------------------------------------
    def olustur_not_islemleri_modulu(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)

        serit = self.olustur_ince_durum_seridi("2", "Merkezi Puan Tabloları & Not Masası", "e-Okul'dan sınıfları çekebilir veya telefondaki notları tek tıkla buraya aktarabilirsiniz.")
        layout.addWidget(serit)

        ust_bar = QHBoxLayout()
        
        btn_ekle = QPushButton("➕ e-Okul'dan Şube Çek")
        btn_ekle.setStyleSheet("background-color: #7A6B99; color: #FCFBF8; font-weight: bold; padding: 9px 16px; border-radius: 8px; border: none;")
        btn_ekle.clicked.connect(self.ac_akilli_ekleme_sihirbazi)
        ust_bar.addWidget(btn_ekle)

        btn_sil = QPushButton("🗑️ Bu Şubeyi Sil")
        btn_sil.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; font-weight: bold; padding: 9px 14px; border-radius: 8px; border: 1px solid #DFBABA;")
        btn_sil.clicked.connect(self.aktif_subeyi_sil)
        ust_bar.addWidget(btn_sil)

        btn_telefona_gonder = QPushButton("📲 Sınavı && Sınıfları Telefona Gönder")
        btn_telefona_gonder.setStyleSheet("background-color: #5278A3; color: #FCFBF8; font-weight: bold; padding: 9px 16px; border-radius: 8px; border: none;")
        btn_telefona_gonder.clicked.connect(self.sinavi_telefona_gonder)
        ust_bar.addWidget(btn_telefona_gonder)

        btn_buluttan_cek = QPushButton("☁️ Telefondaki Notları Buluttan Çek")
        btn_buluttan_cek.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 9px 18px; border-radius: 8px; font-size: 13px; border: none;")
        btn_buluttan_cek.clicked.connect(self.buluttan_notlari_otomatik_cek)
        ust_bar.addWidget(btn_buluttan_cek)

        ust_bar.addStretch()
        layout.addLayout(ust_bar)

        self.tab_siniflar = QTabWidget()
        self.tab_siniflar.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #DDD6C7; background-color: #FCFBF8; border-radius: 10px; }
            QTabBar::tab { background-color: #ECE7DD; color: #686E7A; font-weight: bold; padding: 8px 18px; font-size: 12px; border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 3px; border: 1px solid #DDD6C7; border-bottom: none; }
            QTabBar::tab:selected { background-color: #FCFBF8; color: #74561D; border-top: 2.5px solid #A8833D; }
        """)
        layout.addWidget(self.tab_siniflar)

        return widget

    def aktif_subeyi_sil(self):
        if not self.tab_siniflar or self.tab_siniflar.count() == 0:
            QMessageBox.warning(self, "Uyarı", "Silinecek herhangi bir şube bulunmuyor!")
            return

        aktif_idx = self.tab_siniflar.currentIndex()
        sinif_adi = self.tab_siniflar.tabText(aktif_idx)

        cevap = QMessageBox.question(
            self, "Şube Silme Onayı", 
            f"<b>{sinif_adi}</b> şubesini ve bu şubeye girilen tüm notları tamamen silmek istediğinize emin misiniz?\n\nBu işlem geri alınamaz!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if cevap == QMessageBox.StandardButton.Yes:
            self.tab_siniflar.removeTab(aktif_idx)
            if sinif_adi in self.siniflar:
                del self.siniflar[sinif_adi]
            if sinif_adi in self.sube_kazanimlari:
                del self.sube_kazanimlari[sinif_adi]

            ders = self.txt_ders.text().strip() or "Genel"
            if ders in self.not_verileri and sinif_adi in self.not_verileri[ders]:
                del self.not_verileri[ders][sinif_adi]

            self.sube_secici_guncelle()
            self.veritabanini_kaydet()
            QMessageBox.information(self, "Silindi 🎉", f"<b>{sinif_adi}</b> şubesi kalıcı olarak silindi!")

    def _tabloyu_notlarla_doldur(self, tablo, sinif_adi, ogrenciler, not_haritasi):
        if self.sinav_formati == "soru_bazli":
            s_sayisi = len(self.sube_kazanimlarini_al(sinif_adi))
            for r, ogr in enumerate(ogrenciler):
                no = ogr["no"]
                if no in not_haritasi:
                    kayit = not_haritasi[no]
                    p_list = kayit.get("scores", []) if isinstance(kayit, dict) else kayit
                    durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"

                    cmb = tablo.cellWidget(r, 2)
                    if cmb:
                        cmb.blockSignals(True)
                        cmb.setCurrentText(durum)
                        cmb.blockSignals(False)

                    for s in range(s_sayisi):
                        k = tablo.cellWidget(r, 3 + s)
                        if k:
                            k.blockSignals(True)
                            if durum == "Girmedi":
                                k.setText("")
                                k.setEnabled(False)
                            else:
                                k.setEnabled(True)
                                if s < len(p_list):
                                    val_str = str(p_list[s]).strip()
                                    k.setText(val_str)
                            k.blockSignals(False)
            self.canli_tablo_hesapla(tablo, len(ogrenciler), s_sayisi, sinif_adi)
        else:
            for r, ogr in enumerate(ogrenciler):
                no = ogr["no"]
                if no in not_haritasi:
                    kayit = not_haritasi[no]
                    tek_not = kayit.get("tek_not", "") if isinstance(kayit, dict) else ""
                    durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"

                    cmb = tablo.cellWidget(r, 2)
                    if cmb:
                        cmb.blockSignals(True)
                        cmb.setCurrentText(durum)
                        cmb.blockSignals(False)

                    k = tablo.cellWidget(r, 3)
                    if k:
                        k.blockSignals(True)
                        if durum == "Girmedi":
                            k.setText("")
                            k.setEnabled(False)
                        else:
                            k.setEnabled(True)
                            k.setText(str(tek_not).strip())
                        k.blockSignals(False)
            self.canli_tablo_hesapla(tablo, len(ogrenciler), 1, sinif_adi)

    def tum_tablolari_yeniden_ciz(self):
        if not hasattr(self, 'tab_siniflar') or self.tab_siniflar is None:
            return

        self._is_rebuilding = True
        try:
            self.tab_siniflar.clear()
            ders = self.txt_ders.text().strip() or "Genel"
            ders_notlari = self.not_verileri.get(ders, {})

            for sinif_adi, ogrenciler in self.siniflar.items():
                self.sinif_sekmesi_olustur(sinif_adi, ogrenciler)
                idx = self.tab_siniflar.count() - 1
                tablo = self.tab_siniflar.widget(idx).tablo
                not_haritasi = ders_notlari.get(sinif_adi, {})
                self._tabloyu_notlarla_doldur(tablo, sinif_adi, ogrenciler, not_haritasi)
        finally:
            self._is_rebuilding = False

    def sinavi_telefona_gonder(self):
        if not self.siniflar:
            QMessageBox.warning(self, "Uyarı", "Telefona göndermek için önce en az bir şube eklemelisiniz!")
            return

        self.veritabanini_kaydet(force=True)
        ders = self.txt_ders.text().strip() or "Genel"
        ders_notlari = self.not_verileri.get(ders, {})

        subeler_paketi = {}
        for s_adi, ogr_list in self.siniflar.items():
            s_notlari = ders_notlari.get(s_adi, {})
            ogrenciler_detay = []

            # Mobil (no/max) ve masaüstü (soru_no/puan) çift uyumlu soru şeması (Bug #1 düzeltmesi)
            if self.sinav_formati == "soru_bazli":
                ham_k = self.sube_kazanimlarini_al(s_adi)
                s_kazanimlar = [
                    {
                        "no": k.get("soru_no", idx + 1),
                        "soru_no": k.get("soru_no", idx + 1),
                        "max": k.get("puan", 10),
                        "puan": k.get("puan", 10),
                        "kazanim": k.get("kazanim", "")
                    }
                    for idx, k in enumerate(ham_k)
                ]
            else:
                s_kazanimlar = [{"no": 1, "soru_no": 1, "max": 100, "puan": 100, "kazanim": "100 Üzerinden Tek Not"}]
            s_sayisi = len(s_kazanimlar)

            for o in ogr_list:
                no = o["no"]
                kayit = s_notlari.get(no, {})
                durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"
                if self.sinav_formati == "soru_bazli":
                    scores = kayit.get("scores", []) if isinstance(kayit, dict) else []
                    has_any = any(str(p).strip().isdigit() for p in scores)
                    scores_clean = [int(p) if str(p).strip().isdigit() else 0 for p in scores]
                    while len(scores_clean) < s_sayisi:
                        scores_clean.append(0)
                else:
                    t_not = str(kayit.get("tek_not", "")).strip() if isinstance(kayit, dict) else ""
                    has_any = t_not.isdigit()
                    scores_clean = [int(t_not)] if t_not.isdigit() else [0]

                ogrenciler_detay.append({
                    "no": no,
                    "name": o.get("ad_soyad") or o.get("name"),
                    "scores": scores_clean,
                    "durum": durum,
                    "graded": (durum == "Girmedi") or has_any
                })

            subeler_paketi[s_adi] = {
                "ogrenciler": ogrenciler_detay,
                "questions": s_kazanimlar
            }

        payload = {
            "type": "setup",
            "version": 2,
            "ders": self.txt_ders.text().strip() or "Matematik",
            "sinav": self.txt_sinav.text().strip() or "1. Ortak Yazılı",
            "formati": self.sinav_formati,
            "subeler": subeler_paketi
        }

        topic = self.build_topic("setup")
        try:
            req = urllib.request.Request(
                f"https://ntfy.sh/{topic}",
                data=json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                headers={
                    'Title': f"{self.txt_ders.text()} Sinav Kurulumu",
                    'Filename': 'setup.json'
                },
                method='PUT'
            )
            ctx = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=10, context=ctx) as response:
                pass

            QMessageBox.information(
                self, "Telefona İletildi! 🚀", 
                f"<b>{self.txt_ders.text()}</b> sınavı ({'TEK PUANLI' if self.sinav_formati == 'tek_puan' else 'SORU BAZLI'}) telefona aktarıldı!\n"
                f"🔒 Kanal: <b>{topic}</b>\n"
                f"🏫 Şubeler: <b>{', '.join(subeler_paketi.keys())}</b>\n\n"
                "Şimdi telefonunuzdan '📥 İndir' butonuna basabilirsiniz."
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Buluta aktarılamadı: {str(e)}")

    def _tek_sube_bulut_uygula(self, gelen_sube, ogrenciler, gelen_format):
        if not ogrenciler:
            return 0

        if gelen_sube not in self.siniflar:
            self.siniflar[gelen_sube] = [{"no": str(o.get("no", "")).strip(), "ad_soyad": o.get("name", "")} for o in ogrenciler]
            self.sinif_sekmesi_olustur(gelen_sube, self.siniflar[gelen_sube])

        hedef_tablo = None
        for i in range(self.tab_siniflar.count()):
            if self.tab_siniflar.tabText(i) == gelen_sube:
                hedef_tablo = self.tab_siniflar.widget(i).tablo
                self.tab_siniflar.setCurrentIndex(i)
                break

        if not hedef_tablo:
            return 0

        aktarilan = 0
        ogr_sayisi = hedef_tablo.rowCount() - 1
        satir_haritasi = {hedef_tablo.item(r, 0).text().strip(): r for r in range(ogr_sayisi) if hedef_tablo.item(r, 0)}

        if self.sinav_formati == "soru_bazli":
            s_sayisi = len(self.sube_kazanimlarini_al(gelen_sube))
            for mob_ogr in ogrenciler:
                m_no = str(mob_ogr.get("no", "")).strip()
                r = satir_haritasi.get(m_no)
                if r is None:
                    continue

                scores = mob_ogr.get("scores", [])
                explicit_durum = mob_ogr.get("durum")
                explicit_graded = mob_ogr.get("graded")
                toplam_skor = sum([int(p) if str(p).isdigit() else 0 for p in scores])

                if explicit_durum == "Girmedi":
                    durum = "Girmedi"
                elif explicit_durum == "Girdi":
                    durum = "Girdi"
                else:
                    # Eski v1 paketlerle geriye uyumluluk
                    durum = "Girmedi" if toplam_skor == 0 else "Girdi"

                cmb = hedef_tablo.cellWidget(r, 2)
                if cmb:
                    cmb.blockSignals(True)
                    cmb.setCurrentText(durum)
                    cmb.blockSignals(False)

                for s in range(s_sayisi):
                    k = hedef_tablo.cellWidget(r, 3 + s)
                    if not k:
                        continue
                    k.blockSignals(True)
                    if durum == "Girmedi":
                        k.setText("")
                        k.setEnabled(False)
                    else:
                        k.setEnabled(True)
                        if s < len(scores):
                            val = str(scores[s]).strip()
                            # 0 puan bilinçli girildiyse "0" yaz; henüz hiç girilmediyse boş bırak
                            if explicit_graded is True or toplam_skor > 0:
                                k.setText(val if val != "" else "0")
                            else:
                                k.setText("" if val == "0" else val)
                    k.blockSignals(False)
                aktarilan += 1
            self.canli_tablo_hesapla(hedef_tablo, ogr_sayisi, s_sayisi, gelen_sube)
        else:
            for mob_ogr in ogrenciler:
                m_no = str(mob_ogr.get("no", "")).strip()
                r = satir_haritasi.get(m_no)
                if r is None:
                    continue

                scores = mob_ogr.get("scores", [])
                tek_val = str(scores[0]).strip() if scores else ""
                explicit_durum = mob_ogr.get("durum")
                explicit_graded = mob_ogr.get("graded")

                if explicit_durum == "Girmedi":
                    durum = "Girmedi"
                elif explicit_durum == "Girdi":
                    durum = "Girdi"
                else:
                    durum = "Girmedi" if (not tek_val or tek_val == "0") else "Girdi"

                cmb = hedef_tablo.cellWidget(r, 2)
                if cmb:
                    cmb.blockSignals(True)
                    cmb.setCurrentText(durum)
                    cmb.blockSignals(False)

                k = hedef_tablo.cellWidget(r, 3)
                if k:
                    k.blockSignals(True)
                    if durum == "Girmedi":
                        k.setText("")
                        k.setEnabled(False)
                    else:
                        k.setEnabled(True)
                        if explicit_graded is True:
                            k.setText(tek_val if tek_val != "" else "0")
                        else:
                            k.setText("" if tek_val == "0" else tek_val)
                    k.blockSignals(False)
                aktarilan += 1
            self.canli_tablo_hesapla(hedef_tablo, ogr_sayisi, 1, gelen_sube)

        return aktarilan

    def buluttan_notlari_otomatik_cek(self):
        cloud_topic = self.build_topic("sync")
        url = f"https://ntfy.sh/{cloud_topic}/json?poll=1"

        try:
            ctx = ssl._create_unverified_context()
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=8, context=ctx) as response:
                satirlar = [s for s in response.read().decode('utf-8').strip().split("\n") if s.strip()]

            if not satirlar:
                QMessageBox.warning(
                    self, "Bulut Boş",
                    f"Telefondan henüz not gönderilmemiş!\n🔒 Kanal: <b>{cloud_topic}</b>\n\n"
                    "Lütfen telefondan '☁️ Bulut' butonuna basınız."
                )
                return

            # Hem dosya eki (PUT sync.json - boyut sınırsız) hem de eski message formatını destekle (Bug #7 düzeltmesi)
            veri = None
            for raw_line in reversed(satirlar):
                try:
                    msg = json.loads(raw_line)
                    if msg.get("attachment") and msg["attachment"].get("url"):
                        att_req = urllib.request.Request(msg["attachment"]["url"], headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(att_req, timeout=10, context=ctx) as att_res:
                            veri = json.loads(att_res.read().decode('utf-8'))
                        break
                    elif msg.get("message"):
                        candidate = json.loads(msg["message"])
                        if isinstance(candidate, dict) and ("students" in candidate or "branches" in candidate):
                            veri = candidate
                            break
                except Exception:
                    continue

            if not isinstance(veri, dict):
                QMessageBox.warning(self, "Hata", "Bulutta geçerli bir not paketi bulunamadı!")
                return

            gelen_ders = veri.get("ders", self.txt_ders.text())
            gelen_sinav = veri.get("sinav", self.txt_sinav.text())
            gelen_format = veri.get("formati", self.sinav_formati)

            self.txt_ders.setText(gelen_ders)
            self.txt_sinav.setText(gelen_sinav)

            if self.sinav_formati != gelen_format:
                self.sinav_formati = gelen_format
                self.cmb_sinav_formati.setCurrentIndex(1 if gelen_format == "tek_puan" else 0)

            self._is_rebuilding = True
            toplam_aktarilan = 0
            aktarilan_subeler = []
            try:
                branches = veri.get("branches")
                if isinstance(branches, dict) and branches:
                    for b_adi, b_cfg in branches.items():
                        b_ogrenciler = b_cfg.get("students", []) if isinstance(b_cfg, dict) else []
                        say = self._tek_sube_bulut_uygula(b_adi, b_ogrenciler, gelen_format)
                        if say > 0:
                            toplam_aktarilan += say
                            aktarilan_subeler.append(f"{b_adi} ({say})")
                else:
                    gelen_sube = veri.get("sube", "9-A")
                    ogrenciler = veri.get("students", [])
                    say = self._tek_sube_bulut_uygula(gelen_sube, ogrenciler, gelen_format)
                    if say > 0:
                        toplam_aktarilan += say
                        aktarilan_subeler.append(f"{gelen_sube} ({say})")
            finally:
                self._is_rebuilding = False

            if toplam_aktarilan == 0:
                QMessageBox.warning(self, "Eşleşme Yok", "Buluttaki pakette mevcut şubelerle eşleşen öğrenci verisi bulunamadı!")
                return

            self.sube_secici_guncelle()
            self.veritabanini_kaydet(force=True)

            QMessageBox.information(
                self, "Senkronizasyon Başarılı! 🎉",
                f"📚 <b>Ders:</b> {gelen_ders}\n"
                f"🏫 <b>Aktarılan Şubeler:</b> {', '.join(aktarilan_subeler)}\n\n"
                f"Toplam <b>{toplam_aktarilan}</b> öğrencinin notları ve Girdi/Girmedi durumları başarıyla aktarıldı!"
            )

        except Exception as e:
            QMessageBox.critical(self, "Bağlantı Hatası", f"Buluttan veri çekilemedi: {str(e)}")

    # -------------------------------------------------------------
    # 3. AŞAMA: E-OKUL NOT İŞLEMLERİ (BÜYÜK SINIFLAR İÇİN ASENKRON MOTOR)
    # -------------------------------------------------------------
    def olustur_eokul_modulu(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(14)

        rehber = self.olustur_rehber_banneri(
            "3", "e-Okul Otomatik Not Aktarım Konsolu",
            "Kalabalık sınıflarda donma yapmayan, iç içe tablo korumalı ve eşleşme raporlu asenkron aktarım motoru.",
            ["e-Okul'da İlgili Not Ekranında Şubeyi Listeleyin", "Kodu Kopyalayın", "Konsola Yapıştırıp Kaydet'e Basın"]
        )
        layout.addWidget(rehber)

        kontrol_frame = QFrame()
        kontrol_frame.setStyleSheet("background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; padding: 12px;")
        cf_outer = QVBoxLayout(kontrol_frame)
        cf_outer.setSpacing(10)

        ayar_satir = QHBoxLayout()
        ayar_satir.addWidget(QLabel("<b>Tek Puan Hedef Sütunu:</b>"))
        self.cmb_eokul_sutun = QComboBox()
        self.cmb_eokul_sutun.addItems([
            "1. Not Kutusu (1. Yazılı)",
            "2. Not Kutusu (2. Yazılı)",
            "3. Not Kutusu (3. Yazılı)",
            "4. Not Kutusu",
            "5. Not Kutusu"
        ])
        self.cmb_eokul_sutun.setStyleSheet("background-color: #F5F2EB; color: #2B2E35; font-weight: 700; padding: 6px 10px; border-radius: 7px; border: 1px solid #DDD6C7;")
        ayar_satir.addWidget(self.cmb_eokul_sutun)

        ayar_satir.addSpacing(18)
        self.chk_eokul_girmedi_g = QCheckBox("Sınava girmeyenlere 'G' yaz (işaretsizse boş bırak)")
        self.chk_eokul_girmedi_g.setStyleSheet("color: #2B2E35; font-weight: 600; font-size: 12px;")
        ayar_satir.addWidget(self.chk_eokul_girmedi_g)
        ayar_satir.addStretch()
        cf_outer.addLayout(ayar_satir)

        btn_kodu_uret = QPushButton("⚡ e-Okul Aktarım Kodunu Kopyala (Büyük Sınıf Korumalı)")
        btn_kodu_uret.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: bold; font-size: 13.5px; padding: 12px 22px; border-radius: 8px; border: none;")
        btn_kodu_uret.clicked.connect(self.eokul_kodunu_panoya_kopyala)
        cf_outer.addWidget(btn_kodu_uret)

        layout.addWidget(kontrol_frame)

        layout.addWidget(QLabel("<b>e-Okul'a Enjekte Edilecek Güvenli Asenkron Konsol Kodu:</b>"))
        self.txt_eokul_kod_onizleme = QTextEdit()
        self.txt_eokul_kod_onizleme.setReadOnly(True)
        self.txt_eokul_kod_onizleme.setStyleSheet("font-family: monospace; font-size: 11px; background-color: #2B2E35; color: #EAE4D7; border: 1px solid #DDD6C7; border-radius: 8px; padding: 8px;")
        layout.addWidget(self.txt_eokul_kod_onizleme)

        return widget

    def eokul_kodunu_panoya_kopyala(self):
        if not self.tab_siniflar or self.tab_siniflar.count() == 0:
            QMessageBox.warning(self, "Uyarı", "Önce 2. Aşamadan bir şube eklemelisiniz!")
            return

        aktif_index = self.tab_siniflar.currentIndex()
        sinif_adi = self.tab_siniflar.tabText(aktif_index)
        tablo = self.tab_siniflar.widget(aktif_index).tablo
        ogr_sayisi = len(self.siniflar[sinif_adi])

        not_paketi = {}
        girmedi_listesi = []
        hedef_sutun_idx = self.cmb_eokul_sutun.currentIndex() if self.sinav_formati == "tek_puan" else 0
        girmedi_g_yaz = self.chk_eokul_girmedi_g.isChecked()

        if self.sinav_formati == "soru_bazli":
            soru_sayisi = len(self.sube_kazanimlarini_al(sinif_adi))
            for r in range(ogr_sayisi):
                no = tablo.item(r, 0).text().strip()
                cmb_d = tablo.cellWidget(r, 2)
                durum = cmb_d.currentText() if cmb_d else "Girdi"

                if durum == "Girmedi":
                    girmedi_listesi.append(no)
                    continue

                ogr_notlar = []
                herhangi_girildi = False
                for s in range(soru_sayisi):
                    kutu = tablo.cellWidget(r, 3 + s)
                    p_text = kutu.text().strip() if kutu else ""
                    if p_text.isdigit():
                        ogr_notlar.append(int(p_text))
                        herhangi_girildi = True
                    else:
                        ogr_notlar.append(0)

                # 0 puan alan "Girdi" öğrencileri de eksiksiz aktarılır (Bug #8 düzeltmesi)
                if herhangi_girildi:
                    not_paketi[no] = ogr_notlar
        else:
            for r in range(ogr_sayisi):
                no = tablo.item(r, 0).text().strip()
                cmb_d = tablo.cellWidget(r, 2)
                durum = cmb_d.currentText() if cmb_d else "Girdi"

                if durum == "Girmedi":
                    girmedi_listesi.append(no)
                    continue

                kutu = tablo.cellWidget(r, 3)
                p_text = kutu.text().strip() if kutu else ""
                if p_text.isdigit():
                    not_paketi[no] = [int(p_text)]

        if not not_paketi and not (girmedi_g_yaz and girmedi_listesi):
            QMessageBox.warning(self, "Uyarı", f"<b>{sinif_adi}</b> şubesinde aktarılacak girilmiş not bulunamadı!")
            return

        js_sablon = """
(async function() {
    const notVerileri = __NOTLAR_HESI__;
    const girmediListesi = new Set(__GIRMEDI_HESI__);
    const girmediGYaz = __GIRMEDI_G__;
    const baslangicSutun = __SUTUN_IDX__;
    const tekPuanModu = __TEK_PUAN__;

    const tumHedefNolar = new Set([...Object.keys(notVerileri), ...(girmediGYaz ? [...girmediListesi] : [])]);
    const eslesenNolar = new Set();
    const islenecekIsler = [];

    // 1. AŞAMA: Tüm belge ve iframe'lerde yalnızca yaprak (iç içe tablosuz) öğrenci satırlarını topla
    function yaprakSatirlariTopla(doc) {
        if (!doc) return;
        try {
            const rows = doc.querySelectorAll("tr");
            rows.forEach(r => {
                // İç içe tablo barındıran dış düzen satırlarını kesinlikle atla (ASP.NET koruması)
                if (r.querySelector("table")) return;

                const kutular = Array.from(r.querySelectorAll("input")).filter(inp => {
                    const t = (inp.getAttribute("type") || "text").toLowerCase();
                    const style = inp.ownerDocument.defaultView ? inp.ownerDocument.defaultView.getComputedStyle(inp) : null;
                    const gorunur = !style || (style.display !== "none" && style.visibility !== "hidden");
                    return (t === "text" || t === "number") && !inp.readOnly && !inp.disabled && gorunur;
                });
                if (kutular.length === 0) return;

                // Yalnızca satırın doğrudan çocuk hücrelerinden input içermeyen ilk sütunları incele
                const directCells = Array.from(r.children).filter(el => el.tagName === "TD" || el.tagName === "TH");
                const sayisalAdaylar = [];
                for (let idx = 0; idx < Math.min(directCells.length, 5); idx++) {
                    const cell = directCells[idx];
                    if (cell.querySelector("input")) break;
                    const raw = (cell.innerText || cell.textContent || "").trim();
                    if (/^\\d{1,8}$/.test(raw) && raw.length !== 11) {
                        sayisalAdaylar.push(raw);
                    }
                }

                // Hem Sıra No hem Okul No varsa öncelikle Okul No'yu (2. sayısal hücre) kontrol et
                let matchedKey = null;
                if (sayisalAdaylar.length >= 2 && tumHedefNolar.has(sayisalAdaylar[1]) && !eslesenNolar.has(sayisalAdaylar[1])) {
                    matchedKey = sayisalAdaylar[1];
                } else {
                    for (const aday of sayisalAdaylar) {
                        if (tumHedefNolar.has(aday) && !eslesenNolar.has(aday)) {
                            matchedKey = aday;
                            break;
                        }
                    }
                }

                if (matchedKey) {
                    eslesenNolar.add(matchedKey);
                    islenecekIsler.push({ key: matchedKey, kutular });
                }
            });
        } catch(e) {}

        try {
            const frames = doc.querySelectorAll("iframe, frame");
            frames.forEach(f => {
                try {
                    const fDoc = f.contentDocument || (f.contentWindow && f.contentWindow.document);
                    yaprakSatirlariTopla(fDoc);
                } catch(e) {}
            });
        } catch(e) {}
    }

    yaprakSatirlariTopla(document);

    if (islenecekIsler.length === 0) {
        alert("⚠️ e-Okul sayfasında eşleşen öğrenci satırı bulunamadı!\\n\\nLütfen ilgili şubeyi 'Listele' butonuyla açtığınızdan ve doğru not giriş ekranında olduğunuzdan emin olun.");
        return;
    }

    // 2. AŞAMA: Canlı ilerleme çubuğu göster (Kalabalık sınıflarda donmayı önler)
    const banner = document.createElement("div");
    banner.style.cssText = "position:fixed;top:16px;right:16px;z-index:999999;background:#161b22;color:#f1c40f;border:2px solid #d4af37;border-radius:10px;padding:12px 18px;font-family:Arial,sans-serif;font-size:13px;font-weight:bold;box-shadow:0 8px 24px rgba(0,0,0,0.45);";
    banner.innerText = "⏳ ARSLANOĞLU e-Okul Aktarımı başlatılıyor...";
    document.body.appendChild(banner);

    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value")?.set;
    const uyut = ms => new Promise(res => setTimeout(res, ms));
    let guncellenenOgrenci = 0;
    let guncellenenKutu = 0;

    function kutuyaYaz(inp, deger) {
        const strVal = String(deger);
        try {
            if (nativeSetter) nativeSetter.call(inp, strVal);
            else inp.value = strVal;
            inp.setAttribute("value", strVal);
            ["input", "change", "blur"].forEach(ev => {
                try { inp.dispatchEvent(new Event(ev, { bubbles: true })); } catch(e) {}
            });
        } catch(e) {}
    }

    // 3. AŞAMA: Parçalı (chunked) asenkron yazım — ASP.NET doğrulama fırtınasını ve tarayıcı kilitlenmesini önler
    for (let idx = 0; idx < islenecekIsler.length; idx++) {
        const { key, kutular } = islenecekIsler[idx];

        if (girmediListesi.has(key)) {
            if (girmediGYaz && kutular[baslangicSutun]) {
                kutuyaYaz(kutular[baslangicSutun], "G");
                guncellenenKutu++;
                guncellenenOgrenci++;
            }
        } else {
            const notlar = notVerileri[key] || [];
            if (tekPuanModu) {
                const hedefKutu = kutular[baslangicSutun];
                if (hedefKutu && notlar.length > 0) {
                    kutuyaYaz(hedefKutu, notlar[0]);
                    guncellenenKutu++;
                    guncellenenOgrenci++;
                }
            } else {
                let yazildi = false;
                for (let i = 0; i < notlar.length && i < kutular.length; i++) {
                    kutuyaYaz(kutular[i], notlar[i]);
                    guncellenenKutu++;
                    yazildi = true;
                }
                if (yazildi) guncellenenOgrenci++;
            }
        }

        banner.innerText = `⚡ ARSLANOĞLU e-Okul Aktarımı: ${idx + 1} / ${islenecekIsler.length} öğrenci (${guncellenenKutu} kutu)`;
        if ((idx + 1) % 3 === 0) {
            await uyut(20);
        }
    }

    banner.style.background = "#143522";
    banner.style.borderColor = "#2ea043";
    banner.style.color = "#ffffff";
    banner.innerText = `✅ Tamamlandı: ${guncellenenOgrenci} öğrenci (${guncellenenKutu} kutu) aktarıldı!`;
    setTimeout(() => banner.remove(), 6000);

    const eslesmeyenler = [...tumHedefNolar].filter(n => !eslesenNolar.has(n));
    let ozet = `🎉 ARSLANOĞLU GROUP e-OKUL AKTARIMI TAMAMLANDI!\\n\\n✅ Aktarılan Öğrenci: ${guncellenenOgrenci}\\n📝 Doldurulan Kutu: ${guncellenenKutu}`;
    if (eslesmeyenler.length > 0) {
        ozet += `\\n\\n⚠️ e-Okul sayfasında bulunamayan ${eslesmeyenler.length} öğrenci no:\\n${eslesmeyenler.join(", ")}`;
    }
    ozet += "\\n\\nLütfen notları kontrol edip e-Okul'da 'Kaydet' butonuna basınız.";
    alert(ozet);
})();
"""
        js_kodu = (
            js_sablon
            .replace("__NOTLAR_HESI__", json.dumps(not_paketi))
            .replace("__GIRMEDI_HESI__", json.dumps(girmedi_listesi))
            .replace("__GIRMEDI_G__", "true" if girmedi_g_yaz else "false")
            .replace("__SUTUN_IDX__", str(hedef_sutun_idx))
            .replace("__TEK_PUAN__", "true" if self.sinav_formati == "tek_puan" else "false")
            .strip()
        )

        self.txt_eokul_kod_onizleme.setPlainText(js_kodu)
        QApplication.clipboard().setText(js_kodu)
        QMessageBox.information(
            self, "Başarılı 🚀",
            f"<b>{sinif_adi}</b> şubesi için güvenli asenkron aktarım kodu panoya kopyalandı!\n\n"
            f"• Notu Aktarılacak Öğrenci: <b>{len(not_paketi)}</b>\n"
            f"• Sınava Girmeyen Öğrenci: <b>{len(girmedi_listesi)}</b> ({'G yazılacak' if girmedi_g_yaz else 'boş bırakılacak'})"
        )

    # -------------------------------------------------------------
    # 4. AŞAMA: RAPORLAR VE ANALİZ (İZOLASYONLU)
    # -------------------------------------------------------------
    def olustur_raporlar_modulu(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(14)

        rehber = self.olustur_rehber_banneri(
            "4", "Resmi MEB Analiz Belgeleri & Excel Arşivi",
            "Seçili ders formatına göre (Kazanım Analizli veya Seçmeli Not Çizelgesi) imzalı resmî çıktılar hazırlar.",
            ["Puan Tablolarını İnceleyin", "Masaüstüne Kaydet Butonuna Basın", "Klasör Otomatik Açılsın"]
        )
        layout.addWidget(rehber)

        rapor_kart = QFrame()
        rapor_kart.setStyleSheet("background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; padding: 20px;")
        rk_layout = QVBoxLayout(rapor_kart)

        aciklama = QLabel(
            "<b>Format Korumalı Akıllı Raporlama:</b><br><br>"
            "• <b>Excel Arşivi:</b> Soru bazlı dersler için soru analizleri; seçmeli dersler için resmî not çizelgesi ayrı sekmelerde toplanır.<br>"
            "• <b>MEB PDF Analiz Raporları:</b> Girmeyenleri ortalamadan düşen, müdür ve öğretmen imzalı resmî analiz çıktısı basılır.<br>"
            "• <b>Otomatik Klasörleme:</b> Masaüstünüzde ders adına özel açılan klasör işlem bitince ekranda açılır."
        )
        aciklama.setStyleSheet("font-size: 12px; line-height: 1.55; color: #5C626E; border: none;")
        rk_layout.addWidget(aciklama)

        btn_kaydet = QPushButton("📦 Masaüstüne Klasör Aç ve Tüm Raporları Kaydet (Excel + PDF)")
        btn_kaydet.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; font-size: 14px; padding: 14px; border-radius: 8px; border: none;")
        btn_kaydet.clicked.connect(self.toplu_raporlari_masaustune_kaydet)
        rk_layout.addWidget(btn_kaydet)

        layout.addWidget(rapor_kart)
        layout.addStretch()

        return widget

    # -------------------------------------------------------------
    # E-OKUL'DAN ŞUBE EKLEME SİHİRBAZI
    # -------------------------------------------------------------
    def ac_akilli_ekleme_sihirbazi(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("e-Okul'dan Şube Çekme Masası")
        dialog.setGeometry(120, 80, 950, 680)
        d_layout = QVBoxLayout(dialog)

        ust_bar = QHBoxLayout()
        ust_bar.addWidget(QLabel("<b>Algılanan Şube Adı:</b>"))
        txt_sube = QLineEdit("9-A")
        txt_sube.setFixedWidth(120)
        txt_sube.setStyleSheet("font-weight: bold; font-size: 14px; color: #d35400;")
        ust_bar.addWidget(txt_sube)

        btn_test_veri = QPushButton("🧪 Örnek Sınıf Yükle (Test)")
        btn_test_veri.setStyleSheet("background-color: #21262d; color: #8b949e; border: 1px solid #30363d; font-size: 11px;")
        ust_bar.addWidget(btn_test_veri)
        ust_bar.addStretch()
        d_layout.addLayout(ust_bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        sol_widget = QWidget()
        sol_layout = QVBoxLayout(sol_widget)
        sol_layout.setContentsMargins(0, 0, 0, 0)
        
        lbl_sol = QLabel("<b>1. e-Okul'dan Kopyaladığınız Metni Buraya Yapıştırın (Cmd + V / Ctrl + V):</b>")
        self.txt_ham_veri = QTextEdit()
        self.txt_ham_veri.setStyleSheet("background-color: #f8fafc; color: #0f172a; font-weight: 500; font-size: 12.5px; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 8px;")
        self.txt_ham_veri.setPlaceholderText("e-Okul sayfasında öğrenci tablosunu kopyalayıp buraya yapıştırın...")
        sol_layout.addWidget(lbl_sol)
        sol_layout.addWidget(self.txt_ham_veri)
        splitter.addWidget(sol_widget)

        sag_widget = QWidget()
        sag_layout = QVBoxLayout(sag_widget)
        sag_layout.setContentsMargins(0, 0, 0, 0)

        self.lbl_tespit = QLabel("<b>2. Algılanan Öğrenciler (0 Kişi):</b>")
        self.tablo_onizleme = QTableWidget(0, 2)
        self.tablo_onizleme.setHorizontalHeaderLabels(["Öğrenci No", "Adı Soyadı"])
        self.tablo_onizleme.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tablo_onizleme.setStyleSheet("""
            QTableWidget {
                background-color: #FCFBF8;
                border: 1px solid #DDD6C7;
                border-radius: 8px;
                gridline-color: #E5DFD2;
            }
            QHeaderView::section {
                background-color: #ECE7DD;
                color: #4A4E57;
                font-weight: bold;
                border: 1px solid #DDD6C7;
                padding: 6px;
            }
        """)
        sag_layout.addWidget(self.lbl_tespit)
        sag_layout.addWidget(self.tablo_onizleme)
        splitter.addWidget(sag_widget)

        splitter.setSizes([450, 500])
        d_layout.addWidget(splitter)

        gecici_ogrenciler = []

        TAM_ESLESEN_YASAKLILAR = {
            "NO", "SIRA", "TC", "T.C.", "T.C", "KİMLİK", "ADI", "SOYADI", 
            "DERS", "SINIF", "ŞUBE", "SINAV", "NOT", "NOTU", "OKUL", 
            "ÖĞRENCİ", "YAZILI", "KAYDET", "DURUM", "CİNSİYET", "K", "E", 
            "ERKEK", "KIZ", "AKTİF", "PASİF"
        }

        def metni_cozumle():
            nonlocal gecici_ogrenciler
            ham = self.txt_ham_veri.toPlainText().strip()
            if not ham:
                self.tablo_onizleme.setRowCount(0)
                self.lbl_tespit.setText("<b>2. Algılanan Öğrenciler (0 Kişi):</b>")
                gecici_ogrenciler = []
                return

            sube_e = re.search(r'(\d{1,2})\s*\.?\s*Sınıf\s*[/\\\-]?\s*([A-Za-zÇĞİÖŞÜ])\s*(?:Şubesi|Şube)?', ham, re.IGNORECASE)
            if not sube_e: sube_e = re.search(r'\b([1-9]|1[0-2])\s*[/\\\-]\s*([A-Za-zÇĞİÖŞÜ])\b', ham)
            if sube_e: txt_sube.setText(f"{sube_e.group(1)}-{sube_e.group(2).upper()}")

            ogrenciler = []
            satirlar = [s.strip().replace('\u00a0', ' ') for s in ham.splitlines() if s.strip()]

            for sat in satirlar:
                if any(baslik in sat.upper() for baslik in ["ÖĞRENCİ NO", "OKUL NO", "ADI SOYADI", "T.C. KİMLİK"]):
                    continue

                if '\t' in sat:
                    parcalar = [p.strip() for p in sat.split('\t') if p.strip()]
                else:
                    parcalar = [p.strip() for p in re.split(r'[\t;,]+|\s{2,}', sat) if p.strip()]

                if len(parcalar) == 1:
                    parcalar = sat.split()

                first_name_idx = None
                for idx, p in enumerate(parcalar):
                    p_up = p.upper()
                    if len(p) >= 2 and not re.search(r'\d', p) and p_up not in TAM_ESLESEN_YASAKLILAR:
                        first_name_idx = idx
                        break

                if first_name_idx is not None:
                    nums_before = [p for p in parcalar[:first_name_idx] if re.fullmatch(r'\d{1,8}', p) and len(p) != 11]
                    name_tokens = [p for p in parcalar[first_name_idx:] if len(p) >= 2 and not re.search(r'\d', p) and p.upper() not in TAM_ESLESEN_YASAKLILAR]

                    if nums_before and name_tokens:
                        st_no = nums_before[1] if len(nums_before) >= 2 else nums_before[0]
                        st_name = " ".join(name_tokens)

                        if not any(o["no"] == st_no for o in ogrenciler):
                            ogrenciler.append({"no": st_no, "ad_soyad": st_name})

            if len(ogrenciler) == 0:
                i = 0
                while i < len(satirlar):
                    if any(baslik in satirlar[i].upper() for baslik in ["ÖĞRENCİ NO", "OKUL NO", "ADI SOYADI"]):
                        i += 1
                        continue

                    if i + 2 < len(satirlar):
                        s1, s2, s3 = satirlar[i], satirlar[i+1], satirlar[i+2]
                        if re.fullmatch(r'\d{1,8}', s1) and re.fullmatch(r'\d{1,8}', s2):
                            if len(s3) >= 2 and not re.search(r'\d', s3) and s3.upper() not in TAM_ESLESEN_YASAKLILAR:
                                if not any(o["no"] == s2 for o in ogrenciler):
                                    ogrenciler.append({"no": s2, "ad_soyad": s3})
                                i += 3
                                continue

                    if i + 1 < len(satirlar):
                        s1, s2 = satirlar[i], satirlar[i+1]
                        if re.fullmatch(r'\d{1,8}', s1) and len(s1) != 11:
                            if len(s2) >= 2 and not re.search(r'\d', s2) and s2.upper() not in TAM_ESLESEN_YASAKLILAR:
                                if not any(o["no"] == s1 for o in ogrenciler):
                                    ogrenciler.append({"no": s1, "ad_soyad": s2})
                                i += 2
                                continue

                    i += 1

            gecici_ogrenciler = ogrenciler
            self.tablo_onizleme.setRowCount(len(ogrenciler))
            for r, ogr in enumerate(ogrenciler):
                item_o_no = QTableWidgetItem(ogr["no"])
                item_o_no.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item_o_no.setBackground(QColor("#FCFBF8"))
                item_o_no.setForeground(QColor("#74561D"))
                f_k = QFont(); f_k.setBold(True); item_o_no.setFont(f_k)

                item_o_ad = QTableWidgetItem(ogr["ad_soyad"])
                item_o_ad.setBackground(QColor("#FCFBF8"))
                item_o_ad.setForeground(QColor("#2B2E35"))
                item_o_ad.setFont(f_k)

                self.tablo_onizleme.setItem(r, 0, item_o_no)
                self.tablo_onizleme.setItem(r, 1, item_o_ad)

            self.lbl_tespit.setText(f"<b>2. Algılanan Öğrenciler: <span style='color:#2ea043;'>{len(ogrenciler)} Kişi Hazır</span></b>")

        self.txt_ham_veri.textChanged.connect(metni_cozumle)

        def ornek_doldur():
            self.txt_ham_veri.setPlainText("9-A Sınıfı\n1\t101\tAli Yılmaz\n2\t102\tAyşe Kaya\n3\t103\tBahadır Sadık\n4\t104\tŞenol Arslanoğlu\n5\t105\tSu Ak")
        btn_test_veri.clicked.connect(ornek_doldur)

        btn_onayla = QPushButton("✅ Bu Şubeyi Puan Tablosuna Ekle")
        btn_onayla.setStyleSheet("background-color: #238636; color: white; font-weight: bold; padding: 12px; font-size: 13px; border-radius: 6px;")

        def subeyi_ekle():
            sube = txt_sube.text().strip().upper()
            if not sube or not gecici_ogrenciler:
                QMessageBox.warning(dialog, "Uyarı", "Lütfen şube adı ve öğrenci listesini kontrol edin!")
                return
            if sube in self.siniflar:
                QMessageBox.warning(dialog, "Uyarı", f"{sube} şubesi zaten eklenmiş!")
                return

            self.siniflar[sube] = gecici_ogrenciler
            if sube not in self.sube_kazanimlari:
                self.sube_kazanimlari[sube] = [dict(k) for k in self.genel_kazanimlar]

            self.sube_secici_guncelle()
            self.sinif_sekmesi_olustur(sube, gecici_ogrenciler)
            self.veritabanini_kaydet()
            QMessageBox.information(self, "Başarılı 🎉", f"<b>{sube}</b> şubesi ({len(gecici_ogrenciler)} öğrenci) merkezi Puan Tablolarına eklendi!")
            dialog.accept()

        btn_onayla.clicked.connect(subeyi_ekle)
        d_layout.addWidget(btn_onayla)

        if QApplication.clipboard().text():
            self.txt_ham_veri.setPlainText(QApplication.clipboard().text())

        dialog.exec()

    # -------------------------------------------------------------
    # MERKEZİ PUAN TABLOLARI (ÇİFT MODLU: SORU BAZLI VEYA TEK PUANLI)
    # -------------------------------------------------------------
    def sinif_sekmesi_olustur(self, sinif_adi, ogrenciler):
        satir_sayisi = len(ogrenciler) + 1
        kalin_font = QFont(); kalin_font.setBold(True)

        tab_widget = QWidget()
        layout = QVBoxLayout(tab_widget)

        if self.sinav_formati == "soru_bazli":
            soru_listesi = self.sube_kazanimlarini_al(sinif_adi)
            soru_sayisi = len(soru_listesi)
            basliklar = ["Öğrenci No", "Adı Soyadı", "Durum"] + [f"S{i+1} ({k['puan']}p)" for i, k in enumerate(soru_listesi)] + ["TOPLAM"]
        else:
            # TEK PUANLI SİSTEM BAŞLIKLARI
            soru_sayisi = 1
            basliklar = ["Öğrenci No", "Adı Soyadı", "Durum", "SINAV NOTU (100)"]

        tablo = QTableWidget(satir_sayisi, len(basliklar))
        tab_widget.tablo = tablo
        tablo.setHorizontalHeaderLabels(basliklar)
        tablo.verticalHeader().setDefaultSectionSize(40)
        tablo.verticalHeader().setVisible(False)
        tablo.setColumnWidth(2, 95)
        
        if self.sinav_formati == "tek_puan":
            tablo.setColumnWidth(3, 160)

        tablo.setStyleSheet("QTableWidget { background-color: #FCFBF8; gridline-color: #E5DFD2; border: 1px solid #DDD6C7; border-radius: 10px; }")

        for satir, ogr in enumerate(ogrenciler):
            item_no = QTableWidgetItem(ogr["no"])
            item_no.setFlags(Qt.ItemFlag.ItemIsEnabled)
            item_no.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_no.setBackground(QColor("#FCFBF8"))
            item_no.setForeground(QColor("#74561D"))
            item_no.setFont(kalin_font)

            item_ad = QTableWidgetItem(ogr["ad_soyad"])
            item_ad.setFlags(Qt.ItemFlag.ItemIsEnabled)
            item_ad.setBackground(QColor("#FCFBF8"))
            item_ad.setForeground(QColor("#2B2E35"))
            item_ad.setFont(kalin_font)

            tablo.setItem(satir, 0, item_no)
            tablo.setItem(satir, 1, item_ad)

            # Durum Kutusu
            cmb_durum = QComboBox()
            cmb_durum.addItems(["Girdi", "Girmedi"])
            cmb_durum.setStyleSheet("""
                QComboBox {
                    background-color: #F5F2EB;
                    color: #34577D;
                    font-weight: bold;
                    border: 1px solid #DDD6C7;
                    border-radius: 6px;
                    padding: 2px 5px;
                }
            """)
            tablo.setCellWidget(satir, 2, cmb_durum)

            if self.sinav_formati == "soru_bazli":
                item_toplam = QTableWidgetItem("")
                item_toplam.setFlags(Qt.ItemFlag.ItemIsEnabled)
                item_toplam.setBackground(QColor("#E5F0EA"))
                item_toplam.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item_toplam.setFont(kalin_font)
                item_toplam.setForeground(QColor("#2D6246"))
                tablo.setItem(satir, 3 + soru_sayisi, item_toplam)

                for s in range(soru_sayisi):
                    soru_maks = soru_listesi[s].get("puan", 10)
                    kutu = HizliNotKutusu(
                        satir, 3 + s, len(ogrenciler), 3, 3 + soru_sayisi - 1, tablo,
                        lambda t=tablo, n=len(ogrenciler), sc=soru_sayisi, sa=sinif_adi: self.canli_tablo_hesapla(t, n, sc, sa),
                        max_puan=soru_maks
                    )
                    tablo.setCellWidget(satir, 3 + s, kutu)
            else:
                # TEK NOT GİRİŞ KUTUCUĞU
                kutu_tek = HizliNotKutusu(
                    satir, 3, len(ogrenciler), 3, 3, tablo,
                    lambda t=tablo, n=len(ogrenciler), sa=sinif_adi: self.canli_tablo_hesapla(t, n, 1, sa),
                    max_puan=100
                )
                tablo.setCellWidget(satir, 3, kutu_tek)

            cmb_durum.currentIndexChanged.connect(
                lambda idx, t=tablo, r=satir, sc=soru_sayisi, n=len(ogrenciler), sa=sinif_adi: self.ogrenci_durum_degisti(t, r, sc, n, sa)
            )

        satir_son = len(ogrenciler)
        it_cizgi = QTableWidgetItem("---")
        it_cizgi.setBackground(QColor("#ECE7DD")); it_cizgi.setForeground(QColor("#686E7A"))
        tablo.setItem(satir_son, 0, it_cizgi)

        lbl_ort = QTableWidgetItem("BAŞARI YÜZDESİ (%)" if self.sinav_formati == "soru_bazli" else "SINIF ORTALAMASI")
        lbl_ort.setFont(kalin_font); lbl_ort.setBackground(QColor("#ECE7DD")); lbl_ort.setForeground(QColor("#2B2E35"))
        tablo.setItem(satir_son, 1, lbl_ort)
        it_bos = QTableWidgetItem("")
        it_bos.setBackground(QColor("#ECE7DD"))
        tablo.setItem(satir_son, 2, it_bos)

        for col_idx in range(3, len(basliklar)):
            it = QTableWidgetItem("%0.0" if self.sinav_formati == "soru_bazli" else "0.0")
            it.setFont(kalin_font); it.setBackground(QColor("#ECE7DD")); it.setForeground(QColor("#2D6246")); it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            tablo.setItem(satir_son, col_idx, it)

        layout.addWidget(tablo)
        self.tab_siniflar.addTab(tab_widget, sinif_adi)

    def ogrenci_durum_degisti(self, tablo, satir, soru_sayisi, ogr_sayisi, sinif_adi=""):
        cmb = tablo.cellWidget(satir, 2)
        durum = cmb.currentText() if cmb else "Girdi"

        if self.sinav_formati == "soru_bazli":
            if durum == "Girmedi":
                for s in range(soru_sayisi):
                    kutu = tablo.cellWidget(satir, 3 + s)
                    if kutu:
                        kutu.blockSignals(True); kutu.setText(""); kutu.setEnabled(False); kutu.blockSignals(False)
                tablo.item(satir, 3 + soru_sayisi).setText("")
            else:
                for s in range(soru_sayisi):
                    kutu = tablo.cellWidget(satir, 3 + s)
                    if kutu: kutu.setEnabled(True)
        else:
            kutu = tablo.cellWidget(satir, 3)
            if durum == "Girmedi":
                if kutu:
                    kutu.blockSignals(True); kutu.setText(""); kutu.setEnabled(False); kutu.blockSignals(False)
            else:
                if kutu: kutu.setEnabled(True)

        self.canli_tablo_hesapla(tablo, ogr_sayisi, soru_sayisi, sinif_adi)

    def canli_tablo_hesapla(self, tablo, ogr_sayisi, soru_sayisi, sinif_adi=""):
        giren_sayisi = 0

        if self.sinav_formati == "soru_bazli":
            # Şubeye özel soru puanlarını kullan (Bug #5 düzeltmesi)
            s_kazanimlar = self.sube_kazanimlarini_al(sinif_adi) if sinif_adi else self.genel_kazanimlar
            for r in range(ogr_sayisi):
                cmb = tablo.cellWidget(r, 2)
                durum = cmb.currentText() if cmb else "Girdi"

                toplam = 0
                not_girildi = False
                for s in range(soru_sayisi):
                    kutu = tablo.cellWidget(r, 3 + s)
                    val_text = kutu.text().strip() if kutu else ""
                    if val_text.isdigit():
                        toplam += int(val_text)
                        not_girildi = True

                toplam_item = tablo.item(r, 3 + soru_sayisi)
                if durum == "Girdi" and not_girildi:
                    if toplam_item: toplam_item.setText(str(toplam))
                    giren_sayisi += 1
                else:
                    if toplam_item: toplam_item.setText("")

            # Soru Yüzdeleri (şube bazlı soru puanına göre)
            toplam_sinav_puani = 0
            for s in range(soru_sayisi):
                puan_item = s_kazanimlar[s]["puan"] if s < len(s_kazanimlar) else 10
                toplam_sinav_puani += puan_item
                soru_toplam = 0

                for r in range(ogr_sayisi):
                    cmb = tablo.cellWidget(r, 2)
                    durum = cmb.currentText() if cmb else "Girdi"
                    if durum == "Girdi":
                        kutu = tablo.cellWidget(r, 3 + s)
                        t_val = kutu.text().strip() if kutu else ""
                        if t_val.isdigit():
                            soru_toplam += int(t_val)

                maks_alinabilecek = giren_sayisi * puan_item
                yuzde = (soru_toplam / maks_alinabilecek * 100) if maks_alinabilecek > 0 else 0
                yuzde_item = tablo.item(ogr_sayisi, 3 + s)
                if yuzde_item: yuzde_item.setText(f"%{yuzde:.1f}")

            genel_item = tablo.item(ogr_sayisi, 3 + soru_sayisi)
            if genel_item:
                tum_toplam = sum([int(tablo.item(r, 3 + soru_sayisi).text()) for r in range(ogr_sayisi) if tablo.item(r, 3 + soru_sayisi) and tablo.item(r, 3 + soru_sayisi).text().isdigit()])
                payda = giren_sayisi * (toplam_sinav_puani if toplam_sinav_puani > 0 else 100)
                genel_yuzde = (tum_toplam / payda * 100) if payda > 0 else 0
                genel_item.setText(f"%{genel_yuzde:.1f}")
        else:
            not_toplami = 0
            for r in range(ogr_sayisi):
                cmb = tablo.cellWidget(r, 2)
                durum = cmb.currentText() if cmb else "Girdi"
                kutu = tablo.cellWidget(r, 3)
                val_text = kutu.text().strip() if kutu else ""

                if durum == "Girdi" and val_text.isdigit():
                    not_toplami += int(val_text)
                    giren_sayisi += 1

            ort_item = tablo.item(ogr_sayisi, 3)
            if ort_item:
                ort = (not_toplami / giren_sayisi) if giren_sayisi > 0 else 0.0
                ort_item.setText(f"{ort:.1f}")

        self.veritabanini_kaydet()

    # -------------------------------------------------------------
    # MASAÜSTÜNDE KLASÖR AÇIP RAPORLARI KAYDETME (ÇİFT MODLU)
    # -------------------------------------------------------------
    def toplu_raporlari_masaustune_kaydet(self):
        if not self.tab_siniflar or self.tab_siniflar.count() == 0:
            QMessageBox.warning(self, "Uyarı", "Henüz eklenmiş bir sınıf bulunmuyor!")
            return

        self.veritabanini_kaydet(force=True)

        masaustu = os.path.expanduser("~/Desktop")
        ders_adi = self.txt_ders.text().strip().replace(" ", "_") or "Ders"
        klasor_adi = f"Ortak_Sinav_Raporlari_{ders_adi}"
        hedef_klasor = os.path.join(masaustu, klasor_adi)

        os.makedirs(hedef_klasor, exist_ok=True)

        try:
            excel_yolu = os.path.join(hedef_klasor, f"Ortak_Sinav_Analiz_Genel.xlsx")
            wb = openpyxl.Workbook()
            wb.remove(wb.active)

            header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
            header_font = XlsFont(name="Calibri", size=11, bold=True, color="FFFFFF")
            title_font = XlsFont(name="Calibri", size=13, bold=True, color="1F4E79")
            subtitle_font = XlsFont(name="Calibri", size=11, bold=True, color="333333")
            center_align = Alignment(horizontal="center", vertical="center")
            left_align = Alignment(horizontal="left", vertical="center")
            thin_border = Border(
                left=Side(style='thin', color='CBD5E1'),
                right=Side(style='thin', color='CBD5E1'),
                top=Side(style='thin', color='CBD5E1'),
                bottom=Side(style='thin', color='CBD5E1')
            )

            # Sadece Soru Bazlıysa Kazanım Listesi basılır
            if self.sinav_formati == "soru_bazli":
                ws_k = wb.create_sheet(title="Kazanım_Listesi")
                ws_k.append(["Şube", "Soru No", "Soru Puanı", "İlgili MEB Kazanımı"])
                for h in ws_k[1]: 
                    h.fill = header_fill; h.font = header_font; h.alignment = center_align

                for s_adi in self.siniflar.keys():
                    s_kazanim = self.sube_kazanimlarini_al(s_adi)
                    for k in s_kazanim:
                        ws_k.append([s_adi, f"Soru {k['soru_no']}", k['puan'], k['kazanim']])

            # SINIF PUAN TABLOLARI
            for i in range(self.tab_siniflar.count()):
                sinif_adi = self.tab_siniflar.tabText(i)
                tablo = self.tab_siniflar.widget(i).tablo

                ws = wb.create_sheet(title=sinif_adi)

                # Üst Resmî Başlık
                ws.cell(row=1, column=1, value=self.txt_okul.text().upper()).font = title_font
                ws.cell(row=2, column=1, value=f"{self.txt_ders.text().upper()} DERSİ {self.txt_sinav.text().upper()}").font = subtitle_font
                ws.cell(row=3, column=1, value=f"SINIF / ŞUBE: {sinif_adi} ({'SEÇMELİ DERS TEK NOT LİSTESİ' if self.sinav_formati == 'tek_puan' else 'SORU BAZLI ANALİZ'})").font = subtitle_font

                headers = [tablo.horizontalHeaderItem(c).text() for c in range(tablo.columnCount())]
                ws.append([])
                ws.append(headers)

                for h in ws[5]: 
                    h.fill = header_fill; h.font = header_font; h.alignment = center_align

                ogr_sayisi = len(self.siniflar[sinif_adi])
                for r in range(ogr_sayisi):
                    no_str = tablo.item(r, 0).text()
                    ad_str = tablo.item(r, 1).text()
                    cmb = tablo.cellWidget(r, 2)
                    durum_str = cmb.currentText() if cmb else "Girdi"

                    satir_veri = [no_str, ad_str, durum_str]
                    for col_idx in range(3, tablo.columnCount()):
                        w = tablo.cellWidget(r, col_idx)
                        if w and hasattr(w, 'text'):
                            val = w.text().strip()
                            satir_veri.append(int(val) if val.isdigit() else "")
                        else:
                            it = tablo.item(r, col_idx)
                            val = it.text().strip() if it else ""
                            satir_veri.append(int(val) if val.isdigit() else "")
                    ws.append(satir_veri)

                # Alt Ortalama Satırı
                if self.sinav_formati == "soru_bazli":
                    yuzde_satiri = ["---", "BAŞARI YÜZDESİ (%)", ""]
                    for s in range(tablo.columnCount() - 3):
                        it_y = tablo.item(ogr_sayisi, 3 + s)
                        yuzde_satiri.append(it_y.text() if it_y else "%0.0")
                    ws.append(yuzde_satiri)
                else:
                    ort_val = tablo.item(ogr_sayisi, 3).text() if tablo.item(ogr_sayisi, 3) else "0.0"
                    ws.append(["---", "SINIF ORTALAMASI", "", float(ort_val) if ort_val.replace('.', '').isdigit() else ort_val])

                for row_idx in range(5, ws.max_row + 1):
                    for cell in ws[row_idx]:
                        cell.border = thin_border
                        if cell.column == 2:
                            cell.alignment = left_align
                        else:
                            cell.alignment = center_align

                # İmza Blokları
                imza_baslangic = ws.max_row + 3
                ws.cell(row=imza_baslangic, column=2, value=self.txt_ogretmen.text()).font = XlsFont(bold=True)
                ws.cell(row=imza_baslangic + 1, column=2, value="Ders Öğretmeni").font = XlsFont(italic=True)
                ws.cell(row=imza_baslangic + 3, column=2, value="İmza").font = XlsFont(color="777777")
                
                sag_kolon = max(tablo.columnCount(), 4)
                ws.cell(row=imza_baslangic, column=sag_kolon, value=self.txt_mudur.text()).font = XlsFont(bold=True)
                ws.cell(row=imza_baslangic + 1, column=sag_kolon, value="Okul Müdürü").font = XlsFont(italic=True)
                ws.cell(row=imza_baslangic + 3, column=sag_kolon, value="Uygundur / İmza").font = XlsFont(color="777777")

                ws.column_dimensions['A'].width = 14
                ws.column_dimensions['B'].width = 28
                ws.column_dimensions['C'].width = 12
                for c in range(4, tablo.columnCount() + 1):
                    ws.column_dimensions[openpyxl.utils.get_column_letter(c)].width = 16

            wb.save(excel_yolu)

            # 🔴 FORMAT KORUMALI RESMÎ PDF ÇIKTISI
            for i in range(self.tab_siniflar.count()):
                sinif_adi = self.tab_siniflar.tabText(i)
                tablo = self.tab_siniflar.widget(i).tablo
                pdf_yolu = os.path.join(hedef_klasor, f"{sinif_adi}_Resmi_Analiz_Raporu.pdf")

                ogr_sayisi = len(self.siniflar[sinif_adi])
                # Tek puanlı modda cellWidget(r, 3) kullanılır (Bug #2 AttributeError düzeltmesi)
                giren_ogr = 0
                for r in range(ogr_sayisi):
                    cmb_r = tablo.cellWidget(r, 2)
                    if not cmb_r or cmb_r.currentText() != "Girdi":
                        continue
                    if self.sinav_formati == "tek_puan":
                        w_not = tablo.cellWidget(r, 3)
                        if w_not and w_not.text().strip() != "":
                            giren_ogr += 1
                    else:
                        it_top = tablo.item(r, tablo.columnCount() - 1)
                        if it_top and it_top.text().strip() != "":
                            giren_ogr += 1

                esc = html_mod.escape
                okul_esc = esc(self.txt_okul.text().upper())
                ders_esc = esc(self.txt_ders.text())
                sinav_esc = esc(self.txt_sinav.text())
                ogrt_esc = esc(self.txt_ogretmen.text())
                mudur_esc = esc(self.txt_mudur.text())
                sube_esc = esc(sinif_adi)

                if self.sinav_formati == "soru_bazli":
                    s_kazanimlar = self.sube_kazanimlarini_al(sinif_adi)
                    soru_sayisi = len(s_kazanimlar)

                    html = f"""
                    <html>
                    <head>
                        <style>
                            body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10.5pt; color: #2c3e50; }}
                            h2, h3, h4 {{ text-align: center; margin: 3px; }}
                            .meta-table {{ width: 100%; margin-top: 15px; border-collapse: collapse; }}
                            .meta-table td {{ padding: 4px; font-size: 10pt; }}
                            .data-table {{ width: 100%; margin-top: 15px; border-collapse: collapse; }}
                            .data-table th, .data-table td {{ border: 1px solid #7f8c8d; padding: 6px; text-align: center; font-size: 9.5pt; }}
                            .data-table th {{ background-color: #ecf0f1; }}
                            .imza-table {{ width: 100%; margin-top: 45px; text-align: center; }}
                            .aslanoglu-footer {{ text-align: center; font-size: 8.5pt; color: #7f8c8d; margin-top: 30px; border-top: 1px dashed #bdc3c7; padding-top: 5px; }}
                        </style>
                    </head>
                    <body>
                        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
                        <h2>{okul_esc}</h2>
                        <h4>ORTAK YAZILI SINAV VE MADDE ANALİZ RAPORU</h4>
                        <hr>
                        <table class="meta-table">
                            <tr><td><b>Ders:</b> {ders_esc}</td><td><b>Şube:</b> {sube_esc}</td><td><b>Sınav:</b> {sinav_esc}</td></tr>
                            <tr><td><b>Öğretmen:</b> {ogrt_esc}</td><td><b>Sınava Giren:</b> {giren_ogr} / {ogr_sayisi}</td><td><b>Soru:</b> {soru_sayisi}</td></tr>
                        </table>
                        <table class="data-table">
                            <tr><th>Soru</th><th>Puan</th><th>Ölçülen MEB Kazanımı</th><th>Sınıf Başarısı (%)</th></tr>
                    """

                    for s in range(soru_sayisi):
                        k = s_kazanimlar[s]
                        yuzde_val = tablo.item(ogr_sayisi, 3 + s).text() if tablo.item(ogr_sayisi, 3 + s) else "%0.0"
                        html += f"<tr><td><b>Soru {k['soru_no']}</b></td><td>{k['puan']}</td><td style='text-align:left;'>{esc(str(k['kazanim']))}</td><td><b>{esc(yuzde_val)}</b></td></tr>"

                    html += "</table>"
                else:
                    # 🔴 TEK PUANLI SEÇMELİ DERS PDF RAPORU
                    ort_val = tablo.item(ogr_sayisi, 3).text() if tablo.item(ogr_sayisi, 3) else "0.0"
                    html = f"""
                    <html>
                    <head>
                        <style>
                            body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10.5pt; color: #2c3e50; }}
                            h2, h3, h4 {{ text-align: center; margin: 3px; }}
                            .meta-table {{ width: 100%; margin-top: 15px; border-collapse: collapse; }}
                            .meta-table td {{ padding: 4px; font-size: 10pt; }}
                            .data-table {{ width: 100%; margin-top: 15px; border-collapse: collapse; }}
                            .data-table th, .data-table td {{ border: 1px solid #7f8c8d; padding: 5px; text-align: center; font-size: 9pt; }}
                            .data-table th {{ background-color: #ecf0f1; }}
                            .imza-table {{ width: 100%; margin-top: 45px; text-align: center; }}
                            .aslanoglu-footer {{ text-align: center; font-size: 8.5pt; color: #7f8c8d; margin-top: 30px; border-top: 1px dashed #bdc3c7; padding-top: 5px; }}
                        </style>
                    </head>
                    <body>
                        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
                        <h2>{okul_esc}</h2>
                        <h4>SEÇMELİ DERS SINAV NOTU ÇİZELGESİ VE BAŞARI RAPORU</h4>
                        <hr>
                        <table class="meta-table">
                            <tr><td><b>Ders:</b> {ders_esc}</td><td><b>Şube:</b> {sube_esc}</td><td><b>Sınav:</b> {sinav_esc}</td></tr>
                            <tr><td><b>Öğretmen:</b> {ogrt_esc}</td><td><b>Sınava Giren:</b> {giren_ogr} / {ogr_sayisi}</td><td><b>Sınıf Ortalaması:</b> <b>{esc(ort_val)}</b></td></tr>
                        </table>
                        <table class="data-table">
                            <tr><th width="15%">Okul No</th><th width="45%">Adı Soyadı</th><th width="20%">Durum</th><th width="20%">Sınav Notu (100)</th></tr>
                    """

                    for r in range(ogr_sayisi):
                        no_s = esc(tablo.item(r, 0).text())
                        ad_s = esc(tablo.item(r, 1).text())
                        durum_s = tablo.cellWidget(r, 2).currentText() if tablo.cellWidget(r, 2) else "Girdi"
                        kutu_n = tablo.cellWidget(r, 3)
                        not_s = esc(kutu_n.text().strip()) if kutu_n else ""
                        html += f"<tr><td>{no_s}</td><td style='text-align:left;'>{ad_s}</td><td>{esc(durum_s)}</td><td><b>{not_s if durum_s == 'Girdi' else '-'}</b></td></tr>"

                    html += f"<tr><td colspan='3'><b>SINIF ORTALAMASI</b></td><td><b>{esc(ort_val)}</b></td></tr></table>"

                html += f"""
                    <table class="imza-table">
                        <tr>
                            <td width="50%"><b>{ogrt_esc}</b><br>Ders Öğretmeni<br><br><br>İmza</td>
                            <td width="50%"><b>{mudur_esc}</b><br>Okul Müdürü<br><br><br>Uygundur / Mühür - İmza</td>
                        </tr>
                    </table>
                    <div class="aslanoglu-footer">Bu rapor <b>ARSLANOĞLU GROUP</b> Eğitim Teknolojileri ve Ölçme Değerlendirme Sistemi ile hazırlanmıştır.</div>
                </body>
                </html>
                """

                doc = QTextDocument()
                doc.setHtml(html)
                pdf_writer = QPdfWriter(pdf_yolu)
                pdf_writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
                doc.print(pdf_writer)

            QMessageBox.information(self, "Kayıt Başarılı! 🎉", f"Tüm raporlar masaüstünüzdeki şu klasöre kaydedildi:\n\n📁 <b>{klasor_adi}</b>\n\nKlasör şimdi açılıyor...")

            if platform.system() == "Darwin": subprocess.run(["open", hedef_klasor])
            elif platform.system() == "Windows": os.startfile(hedef_klasor)

        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Raporlar kaydedilirken hata oluştu: {str(e)}")


# ---------------------------------------------------------------------
# BAŞLATICI
# ---------------------------------------------------------------------
if __name__ == "__main__":
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    giris = GirisPenceresi()
    if giris.exec() == QDialog.DialogCode.Accepted:
        pencere = OrtakSinavUygulamasi(
            kullanici_adi=giris.giris_yapan_ad,
            raw_kullanici=giris.giris_yapan_kullanici,
            oda_kodu=giris.giris_oda_kodu
        )
        pencere.show()
        sys.exit(app.exec())
    else:
        sys.exit(0)
