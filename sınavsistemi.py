import sys
import os
import re
import math
import json
import csv
import io
import ssl
import uuid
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
    QStackedWidget, QDialog, QTextEdit, QSplitter, QListWidget,
    QListWidgetItem, QFrame, QButtonGroup, QCheckBox, QScrollArea,
    QComboBox, QInputDialog
)
from PyQt6.QtCore import Qt, QUrl, QTimer
from PyQt6.QtGui import QTextDocument, QPdfWriter, QPageSize, QFont, QPixmap, QDesktopServices, QColor

import openpyxl
from openpyxl.styles import Font as XlsFont, PatternFill, Alignment, Border, Side

_APP_KOK = os.path.dirname(os.path.abspath(__file__))
if _APP_KOK not in sys.path:
    sys.path.insert(0, _APP_KOK)

from core.ayarlar import (
    GOOGLE_SHEET_ID, GOOGLE_TABLO_CSV_LINKI, GOOGLE_TABLO_EXPORT_CSV,
    GOOGLE_TABLO_EDIT_LINKI, GITHUB_MOBIL_LINK, VERI_KLASORU, OTURUM_DOSYASI,
    normalize_tr_lower, sanitize_topic_part, hash_kimlik, kullanici_db_yolu,
    gizli_ayarlari_yukle, dosya_adi_temizle,
    puan_sayiya, puan_metni, ogrenci_son_notu_hesapla
)
from core.rapor_motoru import (
    grafikli_sube_pdf_uret, zumre_telafi_tutanagi_pdf_uret,
    mazeret_sinavi_listesi_pdf_uret, ogrenci_bireysel_karneleri_pdf_uret,
    sinav_gelisim_karsilastirma_pdf_uret
)
from core.meb_kazanim_bankasi import idare_ozet_gonder
from core.veli_ve_arsiv import eokul_akilli_kontrol_yap, tam_idare_arsivi_uret
from ui.paket_panelleri import (
    ac_ayarlar_penceresi, ac_meb_kazanim_bankasi_penceresi, ac_veli_mesaj_penceresi,
    KelebekVePerformansPaneli, SinavKagidiVeAIStudyoPaneli
)

_YEREL_LOGO = os.path.join(_APP_KOK, "arslanoglu_logo.png")
_MASAUSTU_LOGO = os.path.join(os.path.expanduser("~/Desktop"), "arslanoglu_logo.png")
LOGO_YOLU = _YEREL_LOGO if os.path.exists(_YEREL_LOGO) else _MASAUSTU_LOGO


# =====================================================================
# 1. GİRİŞ EKRANI (OYSS GOOGLE E-TABLO DOĞRULAMALI)
# =====================================================================
class GirisPenceresi(QDialog):
    def __init__(self, otomatik_doldur=True):
        super().__init__()
        self.setWindowTitle("ARSLANOĞLU GROUP - Kullanıcı Doğrulama")
        self.setFixedSize(450, 610)
        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowTitleHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.giris_yapan_ad = ""
        self.giris_yapan_kullanici = ""
        self.giris_oda_kodu = ""
        self._kayitli_hashler = {}
        self.init_ui()
        self.kayitli_oturum_kontrol(otomatik_doldur)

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
            QPushButton:hover { background-color: #3D424D; }
            QCheckBox { color: #686E7A; font-size: 12px; font-weight: 600; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 26, 36, 26)
        layout.setSpacing(10)

        lbl_logo = QLabel()
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if os.path.exists(LOGO_YOLU):
            pix = QPixmap(LOGO_YOLU).scaled(215, 160, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pix)
            lbl_logo.setStyleSheet("background-color: #141518; border: 1.5px solid #DCC89B; border-radius: 14px; padding: 6px;")
        else:
            lbl_logo.setText("ARSLANOĞLU GROUP")
            lbl_logo.setStyleSheet("color: #74561D; font-size: 20px; font-weight: 900; text-align: center;")
        layout.addWidget(lbl_logo, alignment=Qt.AlignmentFlag.AlignCenter)

        lbl_alt = QLabel("ÖĞRETMEN GİRİŞ PANELİ · HER KULLANICIYA ÖZEL ALAN")
        lbl_alt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_alt.setStyleSheet("color: #686E7A; font-size: 10px; font-weight: bold; letter-spacing: 1.2px; margin-top: 4px; margin-bottom: 6px;")
        layout.addWidget(lbl_alt)

        layout.addWidget(QLabel("<b>Kullanıcı Adı:</b>"))
        self.txt_kullanici = QLineEdit()
        self.txt_kullanici.setPlaceholderText("Kullanıcı adınız...")
        layout.addWidget(self.txt_kullanici)

        layout.addWidget(QLabel("<b>Şifre:</b>"))
        self.txt_sifre = QLineEdit()
        self.txt_sifre.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_sifre.setPlaceholderText("••••••••")
        self.txt_sifre.returnPressed.connect(self.girisi_dogrula)
        layout.addWidget(self.txt_sifre)

        self.chk_hatirla = QCheckBox("Son kullanıcıyı hatırla")
        self.chk_hatirla.setChecked(True)
        layout.addWidget(self.chk_hatirla)

        layout.addSpacing(6)
        self.btn_giris = QPushButton("SİSTEME GİRİŞ YAP ➔")
        self.btn_giris.clicked.connect(self.girisi_dogrula)
        layout.addWidget(self.btn_giris)

        self.lbl_durum = QLabel("")
        self.lbl_durum.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_durum.setStyleSheet("font-size: 11px; color: #8F3D3D; font-weight: bold;")
        self.lbl_durum.setWordWrap(True)
        layout.addWidget(self.lbl_durum)

        lbl_bilgi = QLabel("Her öğretmen kendi izole veritabanı, şube havuzu ve sınavlarıyla açılır.")
        lbl_bilgi.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_bilgi.setStyleSheet("color: #9297A3; font-size: 10px;")
        layout.addWidget(lbl_bilgi)
        layout.addStretch()

    def kayitli_oturum_kontrol(self, otomatik_doldur=True):
        if os.path.exists(OTURUM_DOSYASI):
            try:
                with open(OTURUM_DOSYASI, "r", encoding="utf-8") as f:
                    veri = json.load(f)
                    self._kayitli_hashler = veri.get("offline_cache", {})
                    if otomatik_doldur:
                        self.txt_kullanici.setText(veri.get("kullanici", ""))
                        self.txt_sifre.setText(veri.get("sifre", ""))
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
                kayit_veri["kullanici"] = self.txt_kullanici.text().strip()
                kayit_veri["sifre"] = self.txt_sifre.text().strip()
            with open(OTURUM_DOSYASI, "w", encoding="utf-8") as f:
                json.dump(kayit_veri, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        self.accept()


# =====================================================================
# 2. HIZLI NOT KUTUCUĞU (0.5 BUÇUKLU PUAN + DİKEY OKUMA + EK PUAN DESTEKLİ)
# =====================================================================
class HizliNotKutusu(QLineEdit):
    def __init__(
        self, satir, sutun, toplam_satir, ilk_soru_sutun, son_soru_sutun,
        tablo, hesapla_callback, max_puan=100, dikey_mod_fn=None, ek_modu=False, son_not_modu=False
    ):
        super().__init__()
        self.satir = satir
        self.sutun = sutun
        self.toplam_satir = toplam_satir
        self.ilk_soru_sutun = ilk_soru_sutun
        self.son_soru_sutun = son_soru_sutun
        self.tablo = tablo
        self.hesapla_callback = hesapla_callback
        self.dikey_mod_fn = dikey_mod_fn
        self.ek_modu = ek_modu
        self.son_not_modu = son_not_modu
        try:
            self.max_puan = max(1.0, float(max_puan))
        except Exception:
            self.max_puan = 100.0

        self.setMaxLength(5)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setText("")
        if ek_modu:
            self.setToolTip("Manuel ek/kanaat puanı (örn: +2, +5, -3)")
            self.setPlaceholderText("±0")
        elif son_not_modu:
            self.setToolTip("Son notu elle değiştirebilirsiniz (Ek puan otomatik ayarlanır)")
        else:
            self.setToolTip(f"Maksimum Puan: {puan_metni(self.max_puan)} (buçuklu giriş: 7.5 veya 7,5)")

        if son_not_modu:
            self._normal_stil = """
                QLineEdit {
                    background-color: #E5F0EA;
                    color: #2D6246;
                    font-weight: 900;
                    font-size: 13.5px;
                    border: 1.5px solid #B9D4C5;
                    border-radius: 6px;
                    padding: 2px;
                }
                QLineEdit:focus { background-color: #FFFFFF; border: 2px solid #4E8568; color: #1F2228; }
                QLineEdit:disabled { background-color: #EBE6DC; color: #9A958A; border: 1px solid #DDD6C7; }
            """
        elif ek_modu:
            self._normal_stil = """
                QLineEdit {
                    background-color: #F8F3E6;
                    color: #74561D;
                    font-weight: 800;
                    font-size: 12.5px;
                    border: 1.5px solid #DCC89B;
                    border-radius: 6px;
                    padding: 2px;
                }
                QLineEdit:focus { background-color: #FFFFFF; border: 2px solid #A8833D; color: #1F2228; }
                QLineEdit:disabled { background-color: #EBE6DC; color: #9A958A; border: 1px solid #DDD6C7; }
            """
        else:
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
                QLineEdit:focus { background-color: #FFFFFF; border: 2px solid #A8833D; color: #1F2228; }
                QLineEdit:disabled { background-color: #EBE6DC; color: #9A958A; border: 1px solid #DDD6C7; }
            """
        self.setStyleSheet(self._normal_stil)
        self.textEdited.connect(self.karakter_kontrol)

    def karakter_kontrol(self, metin):
        ham = metin.replace(",", ".")
        if self.ek_modu:
            temiz = re.sub(r'[^0-9.+\-]', '', ham)
            if len(temiz) > 1:
                ilk = temiz[0] if temiz[0] in "+-" else ""
                kalan = re.sub(r'[+\-]', '', temiz[1:] if ilk else temiz)
                temiz = ilk + kalan
        else:
            temiz = re.sub(r'[^0-9.]', '', ham)

        if temiz.count(".") > 1:
            ilk_n = temiz.find(".")
            temiz = temiz[:ilk_n + 1] + temiz[ilk_n + 1:].replace(".", "")

        if temiz != metin:
            self.blockSignals(True)
            self.setText(temiz)
            self.blockSignals(False)
            metin = temiz

        val = puan_sayiya(metin)
        if val is not None:
            if self.ek_modu:
                if val > 100:
                    val = 100.0
                elif val < -100:
                    val = -100.0
            else:
                if val > self.max_puan:
                    val = self.max_puan
                    metin = puan_metni(val)
                    self.blockSignals(True)
                    self.setText(metin)
                    self.blockSignals(False)
                    self.setStyleSheet("QLineEdit { background-color: #F5E6E6; color: #8F3D3D; font-weight: 800; font-size: 13.5px; border: 2px solid #B96363; border-radius: 6px; padding: 2px; }")
                    QTimer.singleShot(320, lambda: self.setStyleSheet(self._normal_stil))

            if self.hesapla_callback:
                self.hesapla_callback()

            # Ondalık giriş veya Ek/Son Not kutusunda otomatik atlama yapma (öğretmen rahatça yazabilsin)
            if self.ek_modu or self.son_not_modu or "." in metin:
                return

            if self.max_puan >= 100:
                if len(metin) >= 3 or val == 100 or (len(metin) == 2 and val > 10):
                    self.sonraki_kutucuga_gec()
            else:
                max_hane = len(str(int(self.max_puan)))
                if len(metin) >= max_hane or val == self.max_puan or (val > 0 and val * 10 > self.max_puan):
                    self.sonraki_kutucuga_gec()
        else:
            if self.hesapla_callback:
                self.hesapla_callback()

    def sonraki_kutucuga_gec(self):
        dikey = bool(self.dikey_mod_fn and self.dikey_mod_fn())
        if dikey or self.ek_modu or self.son_not_modu or self.ilk_soru_sutun == self.son_soru_sutun:
            hedef_satir = self.satir + 1
            hedef_sutun = self.sutun
            if hedef_satir >= self.toplam_satir and not (self.ek_modu or self.son_not_modu):
                hedef_satir = 0
                hedef_sutun = self.sutun + 1
                if hedef_sutun > self.son_soru_sutun:
                    return
        else:
            hedef_satir = self.satir
            hedef_sutun = self.sutun + 1
            if hedef_sutun > self.son_soru_sutun:
                hedef_sutun = self.ilk_soru_sutun
                hedef_satir = self.satir + 1

        if 0 <= hedef_satir < self.toplam_satir:
            kutu = self.tablo.cellWidget(hedef_satir, hedef_sutun)
            if kutu and kutu.isEnabled():
                kutu.setFocus()
                kutu.selectAll()

    def onceki_kutucuga_gec(self):
        dikey = bool(self.dikey_mod_fn and self.dikey_mod_fn())
        if dikey or self.ek_modu or self.son_not_modu or self.ilk_soru_sutun == self.son_soru_sutun:
            hedef_satir = self.satir - 1
            hedef_sutun = self.sutun
        else:
            hedef_satir = self.satir
            hedef_sutun = self.sutun - 1
            if hedef_sutun < self.ilk_soru_sutun:
                hedef_sutun = self.son_soru_sutun
                hedef_satir = self.satir - 1

        if 0 <= hedef_satir < self.toplam_satir:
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
                    kutu.setFocus()
                    kutu.selectAll()
        elif key == Qt.Key.Key_Up:
            if self.satir - 1 >= 0:
                kutu = self.tablo.cellWidget(self.satir - 1, self.sutun)
                if kutu and kutu.isEnabled():
                    kutu.setFocus()
                    kutu.selectAll()
        else:
            super().keyPressEvent(event)


# =====================================================================
# 3. ANA YÖNETİM UYGULAMASI (v3: KULLANICI İZOLASYONU + SINAV BAZLI KAZANIM)
# =====================================================================
class OrtakSinavUygulamasi(QMainWindow):
    def __init__(self, kullanici_adi="Öğretmen", raw_kullanici="kullanici", oda_kodu=""):
        super().__init__()
        self.is_initializing = True
        self._is_rebuilding = False
        self.kullanici_degistir_istendi = False

        self.kullanici_adi = kullanici_adi.strip() or raw_kullanici
        self.raw_kullanici = sanitize_topic_part(raw_kullanici) or "kullanici"
        self.db_dosyasi = kullanici_db_yolu(self.raw_kullanici)
        self.oda_kodu = sanitize_topic_part(oda_kodu)

        # Kullanıcıya tamamen özel, temiz başlangıç durumu (Başka kullanıcı verisi ASLA sızmaz)
        self.kurum = {
            "okul": "",
            "ogretmen": self.kullanici_adi,
            "mudur": ""
        }
        self.sinif_havuzu = {}   # {"9-A": [{"no": "101", "ad_soyad": "Ali Yılmaz", "bep": False}]}
        self.sinavlar = {}       # {sinav_id: {...}}
        self.aktif_sinav_id = ""
        self._sube_checkboxlari = {}
        self.okuma_yonu_dikey = False
        self._not_undo_stack = []

        # Gecikmeli (debounced) disk kaydı
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(450)
        self.save_timer.timeout.connect(lambda: self.veritabanini_kaydet(force=True))

        self.setWindowTitle(f"ARSLANOĞLU GROUP — {self.kullanici_adi} | Sınav & Not Yönetim Merkezi")
        self.setGeometry(45, 28, 1360, 880)

        self.init_ui()
        self.veritabanini_yukle()
        if not self.oda_kodu:
            self.oda_kodu = secrets.token_hex(3)
        self.is_initializing = False
        self.veritabanini_kaydet(force=True)
        self.tum_gorunumu_tazele()

    # -----------------------------------------------------------------
    # YARDIMCI METOTLAR: VERİ MODELİ VE SINAV ERİŞİMİ
    # -----------------------------------------------------------------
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
        return f"{GITHUB_MOBIL_LINK}?{urllib.parse.urlencode(params)}" if params else GITHUB_MOBIL_LINK

    def aktif_sinav(self):
        if self.aktif_sinav_id and self.aktif_sinav_id in self.sinavlar:
            return self.sinavlar[self.aktif_sinav_id]
        if self.sinavlar:
            self.aktif_sinav_id = next(iter(self.sinavlar.keys()))
            return self.sinavlar[self.aktif_sinav_id]
        return None

    def sinav_baslik(self, s_dict):
        ders = (s_dict.get("ders") or "Ders").strip()
        ad = (s_dict.get("sinav_adi") or "Sınav").strip()
        return f"{ders} — {ad}"

    def varsayilan_kazanim_listesi(self, adet=8):
        puan = max(1, 100 // max(1, adet))
        liste = [{"soru_no": i + 1, "puan": puan, "kazanim": f"Kazanım {i + 1}"} for i in range(adet)]
        fark = 100 - sum(k["puan"] for k in liste)
        if fark != 0 and liste:
            liste[-1]["puan"] += fark
        return liste

    def sinav_sube_kazanimlarini_al(self, sinav, sube_adi=""):
        if not sinav:
            return self.varsayilan_kazanim_listesi(8)
        sube_map = sinav.get("sube_kazanimlari", {})
        if sube_adi and sube_adi in sube_map and sube_map[sube_adi]:
            return sube_map[sube_adi]
        genel = sinav.get("genel_kazanimlar", [])
        if genel:
            return genel
        sinav["genel_kazanimlar"] = self.varsayilan_kazanim_listesi(8)
        return sinav["genel_kazanimlar"]

    def closeEvent(self, event):
        self.save_timer.stop()
        self.veritabanini_kaydet(force=True)
        super().closeEvent(event)

    # -----------------------------------------------------------------
    # VERİTABANI KAYDETME / YÜKLEME (KULLANICIYA TAM İZOLE JSON)
    # -----------------------------------------------------------------
    def _aktif_tablolari_modele_yaz(self):
        sinav = self.aktif_sinav()
        if not sinav or not hasattr(self, "tab_siniflar") or self.tab_siniflar is None:
            return
        if self.tab_siniflar.count() == 0:
            return

        notlar = sinav.setdefault("notlar", {})
        formati = sinav.get("formati", "soru_bazli")

        for i in range(self.tab_siniflar.count()):
            sube_adi = self.tab_siniflar.tabText(i)
            widget = self.tab_siniflar.widget(i)
            tablo = getattr(widget, "tablo", None)
            if not tablo:
                continue
            ogr_list = self.sinif_havuzu.get(sube_adi, [])
            sube_not = notlar.setdefault(sube_adi, {})

            if formati == "soru_bazli":
                s_sayisi = len(self.sinav_sube_kazanimlarini_al(sinav, sube_adi))
                for r in range(min(len(ogr_list), tablo.rowCount() - 1)):
                    it_no = tablo.item(r, 0)
                    if not it_no:
                        continue
                    no = it_no.text().strip()
                    cmb = tablo.cellWidget(r, 2)
                    durum = cmb.currentText() if cmb else "Girdi"
                    puanlar = []
                    for s in range(s_sayisi):
                        kutu = tablo.cellWidget(r, 3 + s)
                        puanlar.append(kutu.text().strip() if kutu else "")
                    ek_kutu = tablo.cellWidget(r, 3 + s_sayisi)
                    ek_txt = ek_kutu.text().strip() if ek_kutu else ""
                    ek_val = puan_sayiya(ek_txt)
                    mevcut = sube_not.get(no, {})
                    sube_not[no] = {
                        "scores": puanlar,
                        "ek_puan": ek_val if ek_val is not None else 0,
                        "tek_not": mevcut.get("tek_not", ""),
                        "durum": durum
                    }
            else:
                for r in range(min(len(ogr_list), tablo.rowCount() - 1)):
                    it_no = tablo.item(r, 0)
                    if not it_no:
                        continue
                    no = it_no.text().strip()
                    cmb = tablo.cellWidget(r, 2)
                    durum = cmb.currentText() if cmb else "Girdi"
                    kutu = tablo.cellWidget(r, 3)
                    tek_not = kutu.text().strip() if kutu else ""
                    mevcut = sube_not.get(no, {})
                    sube_not[no] = {
                        "scores": mevcut.get("scores", []),
                        "ek_puan": mevcut.get("ek_puan", 0),
                        "tek_not": tek_not,
                        "durum": durum
                    }

    def veritabanini_kaydet(self, force=False):
        if getattr(self, "is_initializing", True) or getattr(self, "_is_rebuilding", False):
            return
        if not force:
            self.save_timer.start()
            return
        self.save_timer.stop()

        self._aktif_tablolari_modele_yaz()

        veri = {
            "version": 3,
            "kullanici": self.raw_kullanici,
            "ad_soyad": self.kullanici_adi,
            "oda_kodu": self.oda_kodu,
            "kurum": self.kurum,
            "sinif_havuzu": self.sinif_havuzu,
            "aktif_sinav_id": self.aktif_sinav_id,
            "sinavlar": self.sinavlar
        }
        try:
            os.makedirs(os.path.dirname(self.db_dosyasi), exist_ok=True)
            tmp = self.db_dosyasi + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(veri, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.db_dosyasi)
        except Exception as e:
            print("Kayıt hatası:", e)

    def veritabanini_yukle(self):
        if not os.path.exists(self.db_dosyasi):
            # Tamamen temiz, bu kullanıcıya özel başlangıç
            self.kurum = {"okul": "", "ogretmen": self.kullanici_adi, "mudur": ""}
            self.sinif_havuzu = {}
            self.sinavlar = {}
            self.aktif_sinav_id = ""
            return

        try:
            with open(self.db_dosyasi, "r", encoding="utf-8") as f:
                veri = json.load(f)

            if not self.oda_kodu and veri.get("oda_kodu"):
                self.oda_kodu = sanitize_topic_part(veri.get("oda_kodu"))

            kurum = veri.get("kurum", {})
            self.kurum = {
                "okul": kurum.get("okul", ""),
                "ogretmen": kurum.get("ogretmen") or self.kullanici_adi,
                "mudur": kurum.get("mudur", "")
            }
            self.sinif_havuzu = veri.get("sinif_havuzu", {})
            self.sinavlar = veri.get("sinavlar", {})
            self.aktif_sinav_id = veri.get("aktif_sinav_id", "")
            if self.aktif_sinav_id not in self.sinavlar:
                self.aktif_sinav_id = next(iter(self.sinavlar.keys()), "")
        except Exception as e:
            print("Yükleme hatası:", e)

    # -----------------------------------------------------------------
    # ANA ARAYÜZ İSKELETİ (PASTEL & MAT · 5 NET SEKME + ÜST BAĞLAM BARI)
    # -----------------------------------------------------------------
    def init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_h_layout = QHBoxLayout(self.central_widget)
        self.main_h_layout.setContentsMargins(0, 0, 0, 0)
        self.main_h_layout.setSpacing(0)

        # === SOL KENAR ÇUBUĞU (SADE, TEMİZ, 5 TEK GÖREVLİ SEKME) ===
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(240)
        self.sidebar.setStyleSheet("""
            QFrame#sidebar { background-color: #ECE7DD; border-right: 1px solid #DDD6C7; }
            QPushButton.menu-btn {
                background-color: transparent;
                color: #5C626E;
                font-weight: 700;
                font-size: 13px;
                text-align: left;
                padding: 13px 18px;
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
        sb_layout = QVBoxLayout(self.sidebar)
        sb_layout.setContentsMargins(0, 16, 0, 16)
        sb_layout.setSpacing(4)

        # Logo
        lbl_logo = QLabel()
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if os.path.exists(LOGO_YOLU):
            pix = QPixmap(LOGO_YOLU).scaled(175, 118, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pix)
            lbl_logo.setStyleSheet("background-color: #141518; border: 1.5px solid #DCC89B; border-radius: 12px; padding: 5px;")
        else:
            lbl_logo.setText("ARSLANOĞLU GROUP")
            lbl_logo.setStyleSheet("color: #74561D; font-size: 15px; font-weight: 900;")
        sb_layout.addWidget(lbl_logo, alignment=Qt.AlignmentFlag.AlignCenter)
        sb_layout.addSpacing(12)

        # 7 Net Sekme
        self.btn_grup = QButtonGroup(self)
        self.btn_grup.setExclusive(True)

        self.btn_sayfa_sube = QPushButton("  🏫  1. Şubelerim")
        self.btn_sayfa_sinav = QPushButton("  📝  2. Sınavlar && Kazanımlar")
        self.btn_sayfa_not = QPushButton("  ✏️  3. Not Girişi")
        self.btn_sayfa_eokul = QPushButton("  🚀  4. e-Okul Aktarım")
        self.btn_sayfa_rapor = QPushButton("  📊  5. Raporlar")
        self.btn_sayfa_kelebek = QPushButton("  🦋  6. Kelebek && Performans")
        self.btn_sayfa_studyo = QPushButton("  🖨️  7. Sınav Kâğıdı && AI")

        for idx, btn in enumerate([
            self.btn_sayfa_sube, self.btn_sayfa_sinav, self.btn_sayfa_not,
            self.btn_sayfa_eokul, self.btn_sayfa_rapor,
            self.btn_sayfa_kelebek, self.btn_sayfa_studyo
        ]):
            btn.setProperty("class", "menu-btn")
            btn.setCheckable(True)
            self.btn_grup.addButton(btn, idx)
            sb_layout.addWidget(btn)

        self.btn_sayfa_sube.setChecked(True)
        sb_layout.addStretch()

        # Alt Yardımcı Araç Kutusu
        alt_kutu = QFrame()
        alt_kutu.setStyleSheet("background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 12px; margin: 0 12px;")
        ak_layout = QVBoxLayout(alt_kutu)
        ak_layout.setContentsMargins(10, 10, 10, 10)
        ak_layout.setSpacing(5)

        lbl_aktif_k = QLabel(f"👤 <b>{html_mod.escape(self.kullanici_adi)}</b>")
        lbl_aktif_k.setStyleSheet("color: #2B2E35; font-size: 11.5px; border: none;")
        ak_layout.addWidget(lbl_aktif_k)

        lbl_dosya_bilgi = QLabel(f"🔒 İzole alan: <b>{self.raw_kullanici}</b>")
        lbl_dosya_bilgi.setStyleSheet("color: #686E7A; font-size: 10px; border: none;")
        ak_layout.addWidget(lbl_dosya_bilgi)

        btn_qr_modal = QPushButton("📱 Mobil QR && Oda Kodu")
        btn_qr_modal.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: bold; font-size: 10.5px; padding: 6px; border-radius: 7px;")
        btn_qr_modal.clicked.connect(self.ac_mobil_qr_penceresi)
        ak_layout.addWidget(btn_qr_modal)

        btn_ayarlar = QPushButton("⚙️ Ayarlar (AI && İdare)")
        btn_ayarlar.setStyleSheet("background-color: #EFEBF5; color: #5C4B7A; border: 1px solid #D3C8E6; font-weight: bold; font-size: 10.5px; padding: 6px; border-radius: 7px;")
        btn_ayarlar.clicked.connect(lambda: ac_ayarlar_penceresi(self, self.raw_kullanici))
        ak_layout.addWidget(btn_ayarlar)

        btn_sheet = QPushButton("📊 OYSS Google Tablosu")
        btn_sheet.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: bold; font-size: 10.5px; padding: 6px; border-radius: 7px;")
        btn_sheet.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GOOGLE_TABLO_EDIT_LINKI)))
        ak_layout.addWidget(btn_sheet)

        btn_cikis = QPushButton("🚪 Kullanıcı Değiştir")
        btn_cikis.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: bold; font-size: 10.5px; padding: 6px; border-radius: 7px;")
        btn_cikis.clicked.connect(self.kullanici_degistir)
        ak_layout.addWidget(btn_cikis)

        sb_layout.addWidget(alt_kutu)
        self.main_h_layout.addWidget(self.sidebar)

        # === SAĞ ANA ÇALIŞMA ALANI ===
        self.sag_alan = QWidget()
        self.sag_alan.setStyleSheet("""
            QWidget { background-color: #F5F2EB; color: #2B2E35; }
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
        sag_layout = QVBoxLayout(self.sag_alan)
        sag_layout.setContentsMargins(20, 14, 20, 16)
        sag_layout.setSpacing(12)

        # SABİT ÜST BAĞLAM ÇUBUĞU (AKTİF SINAV HER ZAMAN GÖRÜNÜR)
        top_bar = QFrame()
        top_bar.setObjectName("topContextBar")
        top_bar.setStyleSheet("""
            QFrame#topContextBar {
                background-color: #FCFBF8;
                border: 1px solid #DDD6C7;
                border-left: 4px solid #A8833D;
                border-radius: 10px;
            }
        """)
        tb_layout = QHBoxLayout(top_bar)
        tb_layout.setContentsMargins(14, 8, 14, 8)
        tb_layout.setSpacing(10)

        lbl_tb = QLabel("<b>Aktif Sınav:</b>")
        lbl_tb.setStyleSheet("color: #74561D; font-size: 12px; background: transparent;")
        tb_layout.addWidget(lbl_tb)

        self.cmb_ust_sinav = QComboBox()
        self.cmb_ust_sinav.setMinimumWidth(280)
        self.cmb_ust_sinav.setStyleSheet("""
            QComboBox {
                background-color: #F5F2EB;
                color: #2B2E35;
                font-weight: 700;
                border: 1.5px solid #DDD6C7;
                border-radius: 7px;
                padding: 6px 10px;
                font-size: 12.5px;
            }
        """)
        self.cmb_ust_sinav.currentIndexChanged.connect(self.ust_sinav_degisti)
        tb_layout.addWidget(self.cmb_ust_sinav)

        btn_hizli_yeni = QPushButton("➕ Yeni Sınav")
        btn_hizli_yeni.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: bold; font-size: 11.5px; padding: 7px 12px; border-radius: 7px; border: none;")
        btn_hizli_yeni.clicked.connect(self.yeni_sinav_sihirbazi)
        tb_layout.addWidget(btn_hizli_yeni)

        self.lbl_ust_rozet = QLabel("Henüz sınav yok")
        self.lbl_ust_rozet.setStyleSheet("background-color: #ECE7DD; color: #5C626E; font-weight: 700; font-size: 11px; padding: 5px 10px; border-radius: 8px;")
        tb_layout.addWidget(self.lbl_ust_rozet)

        tb_layout.addStretch()

        btn_ust_gonder = QPushButton("📲 Telefona Gönder")
        btn_ust_gonder.setStyleSheet("background-color: #5278A3; color: #FCFBF8; font-weight: bold; font-size: 11.5px; padding: 7px 12px; border-radius: 7px; border: none;")
        btn_ust_gonder.clicked.connect(self.sinavi_telefona_gonder)
        tb_layout.addWidget(btn_ust_gonder)

        btn_ust_cek = QPushButton("☁️ Buluttan Çek")
        btn_ust_cek.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; font-size: 11.5px; padding: 7px 12px; border-radius: 7px; border: none;")
        btn_ust_cek.clicked.connect(self.buluttan_notlari_otomatik_cek)
        tb_layout.addWidget(btn_ust_cek)

        sag_layout.addWidget(top_bar)

        # 7 SAYFALIK STACK
        self.stacked_pages = QStackedWidget()
        self.sayfa_subeler = self._olustur_subeler_sayfasi()
        self.sayfa_sinavlar = self._olustur_sinavlar_sayfasi()
        self.sayfa_notlar = self._olustur_notlar_sayfasi()
        self.sayfa_eokul = self._olustur_eokul_sayfasi()
        self.sayfa_raporlar = self._olustur_raporlar_sayfasi()
        self.sayfa_kelebek = KelebekVePerformansPaneli(self)
        self.sayfa_studyo = SinavKagidiVeAIStudyoPaneli(self)

        for p in [
            self.sayfa_subeler, self.sayfa_sinavlar, self.sayfa_notlar,
            self.sayfa_eokul, self.sayfa_raporlar,
            self.sayfa_kelebek, self.sayfa_studyo
        ]:
            self.stacked_pages.addWidget(p)

        sag_layout.addWidget(self.stacked_pages)
        self.main_h_layout.addWidget(self.sag_alan)

        self.btn_grup.idClicked.connect(self.sayfa_degistir)

    def sayfa_degistir(self, index):
        self.veritabanini_kaydet(force=True)
        btn = self.btn_grup.button(index)
        if btn and not btn.isChecked():
            btn.setChecked(True)
        self.stacked_pages.setCurrentIndex(index)
        if index == 0:
            self.sube_havuzunu_tazele()
        elif index == 1:
            self.sinavlar_sayfasini_tazele()
        elif index == 2:
            self.not_tablolarini_tazele()
        elif index == 3:
            self.eokul_sayfasini_tazele()
        elif index == 4:
            self.rapor_ozetini_tazele()
        elif index == 5:
            self.sayfa_kelebek.tazele()
        elif index == 6:
            self.sayfa_studyo.tazele()

    def kullanici_degistir(self):
        cevap = QMessageBox.question(
            self, "Kullanıcı Değiştir",
            f"<b>{self.kullanici_adi}</b> oturumunu kapatıp giriş ekranına dönmek istiyor musunuz?\n\nTüm verileriniz güvenle kaydedilecektir.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.veritabanini_kaydet(force=True)
            self.kullanici_degistir_istendi = True
            self.close()

    def tum_gorunumu_tazele(self):
        self._ust_sinav_secicisini_tazele()
        self.sube_havuzunu_tazele()
        self.sinavlar_sayfasini_tazele()
        self.not_tablolarini_tazele()
        self.eokul_sayfasini_tazele()
        self.rapor_ozetini_tazele()
        if hasattr(self, "sayfa_kelebek"):
            self.sayfa_kelebek.tazele()
        if hasattr(self, "sayfa_studyo"):
            self.sayfa_studyo.tazele()

    def _ust_sinav_secicisini_tazele(self):
        self.cmb_ust_sinav.blockSignals(True)
        self.cmb_ust_sinav.clear()
        if not self.sinavlar:
            self.cmb_ust_sinav.addItem("— Henüz sınav oluşturulmadı —", "")
            self.lbl_ust_rozet.setText("Başlamak için önce şube ve sınav ekleyin")
        else:
            aktif_idx = 0
            for idx, (sid, s) in enumerate(self.sinavlar.items()):
                self.cmb_ust_sinav.addItem(self.sinav_baslik(s), sid)
                if sid == self.aktif_sinav_id:
                    aktif_idx = idx
            self.cmb_ust_sinav.setCurrentIndex(aktif_idx)
            s = self.aktif_sinav()
            fmt = "🎯 Tek Puan (100)" if s.get("formati") == "tek_puan" else f"📊 Soru Bazlı ({len(self.sinav_sube_kazanimlarini_al(s))} Soru)"
            sube_say = len(s.get("subeler", []))
            self.lbl_ust_rozet.setText(f"{fmt}  ·  🏫 {sube_say} Şube")
        self.cmb_ust_sinav.blockSignals(False)

    def ust_sinav_degisti(self, index):
        sid = self.cmb_ust_sinav.itemData(index)
        if not sid or sid == self.aktif_sinav_id:
            return
        self.veritabanini_kaydet(force=True)
        self.aktif_sinav_id = sid
        self.veritabanini_kaydet(force=True)
        self.tum_gorunumu_tazele()

    # -----------------------------------------------------------------
    # SAYFA 1: ŞUBELERİM (ÖĞRENCİ HAVUZU — 1 KEZ EKLE, HER SINAVDA KULLAN)
    # -----------------------------------------------------------------
    def _olustur_subeler_sayfasi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Sol: Şube Listesi
        sol = QFrame()
        sol.setObjectName("cardSubelerSol")
        sol.setStyleSheet("QFrame#cardSubelerSol { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }")
        sl = QVBoxLayout(sol)
        sl.setContentsMargins(14, 14, 14, 14)
        sl.setSpacing(8)

        lbl = QLabel("<b>🏫 Şubelerim (Sınıf Havuzu)</b>")
        lbl.setStyleSheet("color: #74561D; font-size: 13px; background: transparent;")
        sl.addWidget(lbl)

        aciklama = QLabel("Şubelerinizi burada 1 kez oluşturun; tüm sınavlarınızda tekrar seçip kullanabilirsiniz.")
        aciklama.setWordWrap(True)
        aciklama.setStyleSheet("color: #686E7A; font-size: 11px; background: transparent;")
        sl.addWidget(aciklama)

        btn_eokul_ekle = QPushButton("➕ e-Okul'dan Şube Yapıştır")
        btn_eokul_ekle.setStyleSheet("background-color: #7A6B99; color: #FCFBF8; font-weight: bold; padding: 9px; border-radius: 8px; border: none;")
        btn_eokul_ekle.clicked.connect(self.ac_akilli_ekleme_sihirbazi)
        sl.addWidget(btn_eokul_ekle)

        self.lst_subeler = QListWidget()
        self.lst_subeler.setStyleSheet("""
            QListWidget { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 8px; padding: 4px; font-size: 13px; font-weight: 700; }
            QListWidget::item { padding: 9px 10px; border-radius: 6px; margin-bottom: 3px; color: #2B2E35; }
            QListWidget::item:selected { background-color: #2F333B; color: #F4E6C3; }
        """)
        self.lst_subeler.currentItemChanged.connect(self.sube_havuzu_secim_degisti)
        sl.addWidget(self.lst_subeler)

        btn_sube_sil = QPushButton("🗑️ Seçili Şubeyi Sil")
        btn_sube_sil.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: bold; padding: 8px; border-radius: 8px;")
        btn_sube_sil.clicked.connect(self.havuzdan_sube_sil)
        sl.addWidget(btn_sube_sil)

        splitter.addWidget(sol)

        # Sağ: Seçili Şubenin Öğrenci Listesi
        sag = QFrame()
        sag.setObjectName("cardSubelerSag")
        sag.setStyleSheet("QFrame#cardSubelerSag { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }")
        rl = QVBoxLayout(sag)
        rl.setContentsMargins(14, 14, 14, 14)
        rl.setSpacing(8)

        ust = QHBoxLayout()
        self.lbl_secili_sube_baslik = QLabel("<b>Öğrenci Listesi</b>")
        self.lbl_secili_sube_baslik.setStyleSheet("color: #2B2E35; font-size: 13px; background: transparent;")
        ust.addWidget(self.lbl_secili_sube_baslik)
        ust.addStretch()

        btn_ogr_ekle = QPushButton("➕ Öğrenci Ekle")
        btn_ogr_ekle.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: bold; padding: 6px 12px; border-radius: 7px;")
        btn_ogr_ekle.clicked.connect(self.manuel_ogrenci_ekle)
        ust.addWidget(btn_ogr_ekle)

        btn_ogr_sil = QPushButton("🗑️ Öğrenciyi Çıkar")
        btn_ogr_sil.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: bold; padding: 6px 12px; border-radius: 7px;")
        btn_ogr_sil.clicked.connect(self.secili_ogrenciyi_sil)
        ust.addWidget(btn_ogr_sil)
        rl.addLayout(ust)

        self.tablo_havuz_ogr = QTableWidget(0, 3)
        self.tablo_havuz_ogr.setHorizontalHeaderLabels(["Okul No", "Adı Soyadı", "BEP"])
        self.tablo_havuz_ogr.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tablo_havuz_ogr.setColumnWidth(0, 115)
        self.tablo_havuz_ogr.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tablo_havuz_ogr.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.tablo_havuz_ogr.setColumnWidth(2, 75)
        self.tablo_havuz_ogr.verticalHeader().setVisible(False)
        self.tablo_havuz_ogr.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        rl.addWidget(self.tablo_havuz_ogr)

        splitter.addWidget(sag)
        splitter.setSizes([320, 740])
        layout.addWidget(splitter)
        return w

    def sube_havuzunu_tazele(self):
        mevcut = self.lst_subeler.currentItem().data(Qt.ItemDataRole.UserRole) if self.lst_subeler.currentItem() else None
        self.lst_subeler.blockSignals(True)
        self.lst_subeler.clear()
        secilecek_satir = 0
        for idx, sube in enumerate(sorted(self.sinif_havuzu.keys())):
            sayi = len(self.sinif_havuzu[sube])
            it = QListWidgetItem(f"🏫 {sube}   ({sayi} öğrenci)")
            it.setData(Qt.ItemDataRole.UserRole, sube)
            self.lst_subeler.addItem(it)
            if sube == mevcut:
                secilecek_satir = idx
        self.lst_subeler.blockSignals(False)
        if self.lst_subeler.count() > 0:
            self.lst_subeler.setCurrentRow(secilecek_satir)
            self.sube_havuzu_secim_degisti(self.lst_subeler.currentItem(), None)
        else:
            self.lbl_secili_sube_baslik.setText("<b>Henüz şube eklenmedi — Soldan '➕ e-Okul'dan Şube Yapıştır' ile başlayın</b>")
            self.tablo_havuz_ogr.setRowCount(0)

    def sube_havuzu_secim_degisti(self, current, previous):
        if not current:
            self.tablo_havuz_ogr.setRowCount(0)
            return
        sube = current.data(Qt.ItemDataRole.UserRole)
        ogrenciler = self.sinif_havuzu.get(sube, [])
        self.lbl_secili_sube_baslik.setText(f"<b>🏫 {sube} Şubesi — {len(ogrenciler)} Öğrenci</b>")
        self.tablo_havuz_ogr.setRowCount(len(ogrenciler))
        kalin = QFont(); kalin.setBold(True)
        for r, o in enumerate(ogrenciler):
            i_no = QTableWidgetItem(str(o["no"]))
            i_no.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            i_no.setForeground(QColor("#74561D"))
            i_no.setFont(kalin)
            i_no.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            i_ad = QTableWidgetItem(str(o["ad_soyad"]))
            i_ad.setForeground(QColor("#2B2E35"))
            i_ad.setFont(kalin)
            i_ad.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.tablo_havuz_ogr.setItem(r, 0, i_no)
            self.tablo_havuz_ogr.setItem(r, 1, i_ad)

            bep_wrap = QWidget()
            bep_lay = QHBoxLayout(bep_wrap)
            bep_lay.setContentsMargins(0, 0, 0, 0)
            bep_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chk_bep = QCheckBox()
            chk_bep.setChecked(bool(o.get("bep", False)))
            chk_bep.setToolTip("Kaynaştırma / BEP öğrencisi olarak işaretle")
            chk_bep.stateChanged.connect(lambda st, ogr_ref=o: self._ogrenci_bep_degisti(ogr_ref, st))
            bep_lay.addWidget(chk_bep)
            self.tablo_havuz_ogr.setCellWidget(r, 2, bep_wrap)

    def _ogrenci_bep_degisti(self, ogr_ref, state):
        ogr_ref["bep"] = (state == Qt.CheckState.Checked.value or bool(state))
        self.veritabanini_kaydet(force=True)

    def manuel_ogrenci_ekle(self):
        cur = self.lst_subeler.currentItem()
        if not cur:
            QMessageBox.warning(self, "Uyarı", "Önce soldan bir şube seçin veya yeni şube ekleyin.")
            return
        sube = cur.data(Qt.ItemDataRole.UserRole)
        no, ok1 = QInputDialog.getText(self, "Öğrenci Ekle", f"{sube} şubesine eklenecek Okul No:")
        if not ok1 or not no.strip():
            return
        ad, ok2 = QInputDialog.getText(self, "Öğrenci Ekle", "Öğrenci Adı Soyadı:")
        if not ok2 or not ad.strip():
            return
        no = no.strip()
        if any(o["no"] == no for o in self.sinif_havuzu[sube]):
            QMessageBox.warning(self, "Uyarı", f"{no} numaralı öğrenci bu şubede zaten var.")
            return
        self.sinif_havuzu[sube].append({"no": no, "ad_soyad": ad.strip()})
        self.veritabanini_kaydet(force=True)
        self.tum_gorunumu_tazele()

    def secili_ogrenciyi_sil(self):
        cur = self.lst_subeler.currentItem()
        if not cur:
            return
        sube = cur.data(Qt.ItemDataRole.UserRole)
        satir = self.tablo_havuz_ogr.currentRow()
        if satir < 0 or satir >= len(self.sinif_havuzu.get(sube, [])):
            QMessageBox.warning(self, "Uyarı", "Lütfen listeden çıkarılacak öğrenciyi seçin.")
            return
        ogr = self.sinif_havuzu[sube][satir]
        cevap = QMessageBox.question(
            self, "Öğrenciyi Çıkar",
            f"<b>{ogr['no']} - {ogr['ad_soyad']}</b> öğrencisi {sube} şubesinden çıkarılsın mı?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.sinif_havuzu[sube].pop(satir)
            self.veritabanini_kaydet(force=True)
            self.tum_gorunumu_tazele()

    def havuzdan_sube_sil(self):
        cur = self.lst_subeler.currentItem()
        if not cur:
            QMessageBox.warning(self, "Uyarı", "Silinecek şube seçili değil.")
            return
        sube = cur.data(Qt.ItemDataRole.UserRole)
        cevap = QMessageBox.question(
            self, "Şube Sil",
            f"<b>{sube}</b> şubesini sınıf havuzunuzdan ve bağlı sınavlardan silmek istediğinize emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.sinif_havuzu.pop(sube, None)
            for s in self.sinavlar.values():
                if sube in s.get("subeler", []):
                    s["subeler"].remove(sube)
                s.get("sube_kazanimlari", {}).pop(sube, None)
                s.get("notlar", {}).pop(sube, None)
            self.veritabanini_kaydet(force=True)
            self.tum_gorunumu_tazele()

    # -----------------------------------------------------------------
    # SAYFA 2: SINAVLAR & HER SINAVA ÖZEL KAZANIM TABLOSU
    # -----------------------------------------------------------------
    def _olustur_sinavlar_sayfasi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # SOL: KURUM BİLGİLERİ + SINAVLARIM LİSTESİ
        sol = QFrame()
        sol.setObjectName("cardSinavSol")
        sol.setStyleSheet("""
            QFrame#cardSinavSol { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }
            QLineEdit { background-color: #F5F2EB; color: #2B2E35; font-weight: 600; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 7px 9px; font-size: 12.5px; }
            QLineEdit:focus { background-color: #FFFFFF; border: 2px solid #A8833D; }
        """)
        sl = QVBoxLayout(sol)
        sl.setContentsMargins(14, 14, 14, 14)
        sl.setSpacing(8)

        lbl_k = QLabel("<b>🏛️ Kurum & İmza Bilgileriniz</b>")
        lbl_k.setStyleSheet("color: #74561D; font-size: 12.5px; background: transparent;")
        sl.addWidget(lbl_k)

        self.txt_okul = QLineEdit()
        self.txt_okul.setPlaceholderText("Okul adı...")
        self.txt_okul.textChanged.connect(self._kurum_bilgisi_degisti)
        self.txt_ogretmen = QLineEdit()
        self.txt_ogretmen.setPlaceholderText("Öğretmen adı soyadı...")
        self.txt_ogretmen.textChanged.connect(self._kurum_bilgisi_degisti)
        self.txt_mudur = QLineEdit()
        self.txt_mudur.setPlaceholderText("Okul müdürü adı soyadı...")
        self.txt_mudur.textChanged.connect(self._kurum_bilgisi_degisti)

        for etiket, ed in [("Okul Adı:", self.txt_okul), ("Öğretmen:", self.txt_ogretmen), ("Okul Müdürü:", self.txt_mudur)]:
            l_e = QLabel(f"<span style='color:#686E7A; font-size:11px; font-weight:700;'>{etiket}</span>")
            l_e.setStyleSheet("background: transparent;")
            sl.addWidget(l_e)
            sl.addWidget(ed)

        sl.addSpacing(8)
        lbl_s = QLabel("<b>📝 Sınavlarım (Her Sınavın Kazanımı Ayrıdır)</b>")
        lbl_s.setStyleSheet("color: #74561D; font-size: 12.5px; background: transparent;")
        sl.addWidget(lbl_s)

        self.lst_sinavlar = QListWidget()
        self.lst_sinavlar.setStyleSheet("""
            QListWidget { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 8px; padding: 4px; font-size: 12.5px; font-weight: 700; }
            QListWidget::item { padding: 9px 10px; border-radius: 6px; margin-bottom: 3px; color: #2B2E35; }
            QListWidget::item:selected { background-color: #2F333B; color: #F4E6C3; }
        """)
        self.lst_sinavlar.currentItemChanged.connect(self.sinav_listesi_secim_degisti)
        sl.addWidget(self.lst_sinavlar)

        s_btn_row = QHBoxLayout()
        btn_yeni = QPushButton("➕ Yeni")
        btn_yeni.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; padding: 8px; border-radius: 7px; border: none;")
        btn_yeni.clicked.connect(self.yeni_sinav_sihirbazi)
        s_btn_row.addWidget(btn_yeni)

        btn_cogalt = QPushButton("📋 Çoğalt")
        btn_cogalt.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: bold; padding: 8px; border-radius: 7px;")
        btn_cogalt.clicked.connect(self.aktif_sinavi_cogalt)
        s_btn_row.addWidget(btn_cogalt)

        btn_sil = QPushButton("🗑️ Sil")
        btn_sil.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: bold; padding: 8px; border-radius: 7px;")
        btn_sil.clicked.connect(self.aktif_sinavi_sil)
        s_btn_row.addWidget(btn_sil)
        sl.addLayout(s_btn_row)

        splitter.addWidget(sol)

        # SAĞ: SEÇİLİ SINAVIN AYARLARI, ŞUBELERİ VE ÖZEL KAZANIM TABLOSU
        self.sag_sinav_panel = QFrame()
        self.sag_sinav_panel.setObjectName("cardSinavSag")
        self.sag_sinav_panel.setStyleSheet("""
            QFrame#cardSinavSag { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }
            QLineEdit, QComboBox, QSpinBox { background-color: #F5F2EB; color: #2B2E35; font-weight: 700; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 6px 9px; font-size: 12.5px; }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus { background-color: #FFFFFF; border: 2px solid #A8833D; }
        """)
        rl = QVBoxLayout(self.sag_sinav_panel)
        rl.setContentsMargins(14, 14, 14, 14)
        rl.setSpacing(10)

        # Sınav üst formu
        form_row = QHBoxLayout()
        self.txt_sinav_ders = QLineEdit()
        self.txt_sinav_ders.setPlaceholderText("Ders Adı (Örn: Matematik)")
        self.txt_sinav_ders.textChanged.connect(self._sinav_meta_degisti)

        self.txt_sinav_ad = QLineEdit()
        self.txt_sinav_ad.setPlaceholderText("Sınav Adı (Örn: 1. Dönem 1. Yazılı)")
        self.txt_sinav_ad.textChanged.connect(self._sinav_meta_degisti)

        self.cmb_sinav_formati = QComboBox()
        self.cmb_sinav_formati.addItems([
            "📊 Soru Bazlı (Kazanım Analizli)",
            "🎯 Tek Puanlı (100 Üzerinden)"
        ])
        self.cmb_sinav_formati.currentIndexChanged.connect(self._sinav_formati_degisti)

        form_row.addWidget(QLabel("<b>Ders:</b>"))
        form_row.addWidget(self.txt_sinav_ders, 2)
        form_row.addWidget(QLabel("<b>Sınav:</b>"))
        form_row.addWidget(self.txt_sinav_ad, 3)
        form_row.addWidget(QLabel("<b>Format:</b>"))
        form_row.addWidget(self.cmb_sinav_formati, 2)
        rl.addLayout(form_row)

        # Bu Sınava Dahil Şubeler
        sube_box = QFrame()
        sube_box.setObjectName("subeBox")
        sube_box.setStyleSheet("QFrame#subeBox { background-color: #F5F2EB; border: 1px solid #DDD6C7; border-radius: 8px; }")
        sb_inner = QHBoxLayout(sube_box)
        sb_inner.setContentsMargins(12, 8, 12, 8)
        lbl_sb = QLabel("<b>🏫 Bu Sınava Girecek Şubeler:</b>")
        lbl_sb.setStyleSheet("border: none; background: transparent; color: #74561D;")
        sb_inner.addWidget(lbl_sb)
        self.sube_chk_container = QHBoxLayout()
        self.sube_chk_container.setSpacing(12)
        sb_inner.addLayout(self.sube_chk_container)
        sb_inner.addStretch()
        rl.addWidget(sube_box)

        # Kazanım başlık + araç çubuğu
        self.kazanim_alani = QWidget()
        self.kazanim_alani.setStyleSheet("background: transparent;")
        kl = QVBoxLayout(self.kazanim_alani)
        kl.setContentsMargins(0, 0, 0, 0)
        kl.setSpacing(8)

        k_bar = QHBoxLayout()
        self.lbl_kazanim_baslik = QLabel("<b>Bu Sınava Özel Soru Puanları ve MEB Kazanımları:</b>")
        k_bar.addWidget(self.lbl_kazanim_baslik)
        k_bar.addStretch()

        k_bar.addWidget(QLabel("<b>Kapsam:</b>"))
        self.cmb_kazanim_sube = QComboBox()
        self.cmb_kazanim_sube.setMinimumWidth(165)
        self.cmb_kazanim_sube.currentIndexChanged.connect(self.kazanim_tablosunu_ciz)
        k_bar.addWidget(self.cmb_kazanim_sube)

        k_bar.addWidget(QLabel("<b>Soru:</b>"))
        self.spin_soru_sayisi = QSpinBox()
        self.spin_soru_sayisi.setRange(1, 30)
        self.spin_soru_sayisi.setValue(8)
        k_bar.addWidget(self.spin_soru_sayisi)

        btn_kur = QPushButton("🔄 Uygula")
        btn_kur.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: bold; padding: 6px 10px; border-radius: 7px;")
        btn_kur.clicked.connect(self.soru_sayisini_uygula)
        k_bar.addWidget(btn_kur)

        btn_eda = QPushButton("📋 EDA'dan Çek")
        btn_eda.setStyleSheet("background-color: #5278A3; color: #FCFBF8; font-weight: bold; padding: 6px 11px; border-radius: 7px; border: none;")
        btn_eda.clicked.connect(self.ac_eda_kazanim_sihirbazi)
        k_bar.addWidget(btn_eda)

        btn_meb_banka = QPushButton("📚 MEB Bankasından Seç")
        btn_meb_banka.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: bold; padding: 6px 11px; border-radius: 7px;")
        btn_meb_banka.clicked.connect(self.meb_bankasindan_kazanim_ekle)
        k_bar.addWidget(btn_meb_banka)
        kl.addLayout(k_bar)

        self.tablo_kazanim = QTableWidget(0, 3)
        self.tablo_kazanim.setHorizontalHeaderLabels(["Soru No", "Puan", "MEB Kazanım Kodu ve Açıklaması"])
        self.tablo_kazanim.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tablo_kazanim.setColumnWidth(0, 80)
        self.tablo_kazanim.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tablo_kazanim.setColumnWidth(1, 88)
        self.tablo_kazanim.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tablo_kazanim.verticalHeader().setDefaultSectionSize(42)
        self.tablo_kazanim.verticalHeader().setVisible(False)
        kl.addWidget(self.tablo_kazanim)

        alt_k = QHBoxLayout()
        self.lbl_toplam_puan = QLabel("<b>Toplam Puan: 0 / 100</b>")
        alt_k.addWidget(self.lbl_toplam_puan)
        alt_k.addStretch()

        btn_subelere_kopyala = QPushButton("📋 Bu Kazanımları Sınavın Tüm Şubelerine Uygula")
        btn_subelere_kopyala.setStyleSheet("background-color: #7A6B99; color: #FCFBF8; font-weight: bold; padding: 8px 14px; border-radius: 7px; border: none;")
        btn_subelere_kopyala.clicked.connect(self.kazanimlari_sinav_subelerine_kopyala)
        alt_k.addWidget(btn_subelere_kopyala)
        kl.addLayout(alt_k)

        rl.addWidget(self.kazanim_alani)

        self.lbl_tek_puan_bilgi = QLabel(
            "🎯 <b>Tek Puanlı Sınav Modu Aktif</b><br><br>"
            "Bu sınav için kazanım tablosu gerekmez. <b>3. Not Girişi</b> sekmesinde her öğrenciye 0–100 arasında doğrudan tek sınav notu girebilirsiniz."
        )
        self.lbl_tek_puan_bilgi.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_tek_puan_bilgi.setStyleSheet("background-color: #F5F2EB; color: #5C626E; border: 1px dashed #CFC6B5; border-radius: 10px; padding: 30px; font-size: 13px;")
        self.lbl_tek_puan_bilgi.setVisible(False)
        rl.addWidget(self.lbl_tek_puan_bilgi)

        splitter.addWidget(self.sag_sinav_panel)
        splitter.setSizes([330, 740])
        layout.addWidget(splitter)
        return w

    def _kurum_bilgisi_degisti(self):
        if self._is_rebuilding or self.is_initializing:
            return
        self.kurum["okul"] = self.txt_okul.text().strip()
        self.kurum["ogretmen"] = self.txt_ogretmen.text().strip() or self.kullanici_adi
        self.kurum["mudur"] = self.txt_mudur.text().strip()
        self.veritabanini_kaydet()

    def yeni_sinav_sihirbazi(self):
        d = QDialog(self)
        d.setWindowTitle("Yeni Sınav Oluştur")
        d.setFixedWidth(440)
        d.setStyleSheet("""
            QDialog { background-color: #F5F2EB; }
            QLabel { color: #2B2E35; }
            QLineEdit, QComboBox, QSpinBox { background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 8px; padding: 8px; font-weight: 600; }
        """)
        lay = QVBoxLayout(d)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(9)

        lay.addWidget(QLabel("<b>Ders Adı:</b>"))
        ed_ders = QLineEdit("Matematik")
        lay.addWidget(ed_ders)

        lay.addWidget(QLabel("<b>Sınav Adı / Dönemi:</b>"))
        ed_ad = QLineEdit("1. Dönem 1. Ortak Yazılı")
        lay.addWidget(ed_ad)

        lay.addWidget(QLabel("<b>Sınav Formatı:</b>"))
        cmb_fmt = QComboBox()
        cmb_fmt.addItems(["📊 Soru Bazlı Ortak Sınav", "🎯 Tek Puanlı Klasik Sınav (100)"])
        lay.addWidget(cmb_fmt)

        lay.addWidget(QLabel("<b>Başlangıç Soru Sayısı (Soru Bazlı için):</b>"))
        sp_soru = QSpinBox()
        sp_soru.setRange(1, 30)
        sp_soru.setValue(8)
        lay.addWidget(sp_soru)

        secilen_chks = {}
        if self.sinif_havuzu:
            lay.addWidget(QLabel("<b>Sınava Dahil Şubeler:</b>"))
            for s in sorted(self.sinif_havuzu.keys()):
                chk = QCheckBox(f"{s} ({len(self.sinif_havuzu[s])} öğrenci)")
                chk.setChecked(True)
                lay.addWidget(chk)
                secilen_chks[s] = chk
        else:
            info = QLabel("ℹ️ Henüz şube eklemediniz; sınavı oluşturduktan sonra '1. Şubelerim' sekmesinden şube ekleyip dahil edebilirsiniz.")
            info.setWordWrap(True)
            info.setStyleSheet("color: #686E7A; font-size: 11px;")
            lay.addWidget(info)

        btn_ok = QPushButton("✅ Sınavı Oluştur")
        btn_ok.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; padding: 10px; border-radius: 8px; border: none;")

        def olustur():
            ders = ed_ders.text().strip()
            ad = ed_ad.text().strip()
            if not ders or not ad:
                QMessageBox.warning(d, "Uyarı", "Ders ve sınav adı boş bırakılamaz!")
                return
            sid = "sinav_" + uuid.uuid4().hex[:8]
            fmt = "tek_puan" if cmb_fmt.currentIndex() == 1 else "soru_bazli"
            subeler = [s for s, c in secilen_chks.items() if c.isChecked()]
            self.veritabanini_kaydet(force=True)
            self.sinavlar[sid] = {
                "id": sid,
                "ders": ders,
                "sinav_adi": ad,
                "formati": fmt,
                "subeler": subeler,
                "genel_kazanimlar": self.varsayilan_kazanim_listesi(sp_soru.value()),
                "sube_kazanimlari": {},
                "notlar": {}
            }
            self.aktif_sinav_id = sid
            self.veritabanini_kaydet(force=True)
            self.tum_gorunumu_tazele()
            d.accept()

        btn_ok.clicked.connect(olustur)
        lay.addWidget(btn_ok)
        d.exec()

    def aktif_sinavi_cogalt(self):
        mevcut = self.aktif_sinav()
        if not mevcut:
            QMessageBox.warning(self, "Uyarı", "Çoğaltılacak bir sınav bulunmuyor.")
            return
        self.veritabanini_kaydet(force=True)
        sid = "sinav_" + uuid.uuid4().hex[:8]
        yeni = json.loads(json.dumps(mevcut))
        yeni["id"] = sid
        yeni["sinav_adi"] = mevcut.get("sinav_adi", "Sınav") + " (Kopya)"
        yeni["notlar"] = {}  # Yeni sınavda notlar temiz başlar, kazanım şablonu korunur
        self.sinavlar[sid] = yeni
        self.aktif_sinav_id = sid
        self.veritabanini_kaydet(force=True)
        self.tum_gorunumu_tazele()

    def aktif_sinavi_sil(self):
        mevcut = self.aktif_sinav()
        if not mevcut:
            return
        cevap = QMessageBox.question(
            self, "Sınavı Sil",
            f"<b>{self.sinav_baslik(mevcut)}</b> sınavını, kazanım tablosunu ve tüm notlarını kalıcı olarak silmek istiyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.sinavlar.pop(self.aktif_sinav_id, None)
            self.aktif_sinav_id = next(iter(self.sinavlar.keys()), "")
            self.veritabanini_kaydet(force=True)
            self.tum_gorunumu_tazele()

    def sinavlar_sayfasini_tazele(self):
        self._is_rebuilding = True
        try:
            self.txt_okul.setText(self.kurum.get("okul", ""))
            self.txt_ogretmen.setText(self.kurum.get("ogretmen", self.kullanici_adi))
            self.txt_mudur.setText(self.kurum.get("mudur", ""))

            self.lst_sinavlar.blockSignals(True)
            self.lst_sinavlar.clear()
            aktif_row = 0
            for idx, (sid, s) in enumerate(self.sinavlar.items()):
                ikon = "🎯" if s.get("formati") == "tek_puan" else "📊"
                it = QListWidgetItem(f"{ikon} {self.sinav_baslik(s)}")
                it.setData(Qt.ItemDataRole.UserRole, sid)
                self.lst_sinavlar.addItem(it)
                if sid == self.aktif_sinav_id:
                    aktif_row = idx
            self.lst_sinavlar.blockSignals(False)
            if self.lst_sinavlar.count() > 0:
                self.lst_sinavlar.setCurrentRow(aktif_row)

            sinav = self.aktif_sinav()
            if not sinav:
                self.sag_sinav_panel.setEnabled(False)
                self.txt_sinav_ders.setText("")
                self.txt_sinav_ad.setText("")
                self._sube_checkboxlarini_ciz(None)
                self.tablo_kazanim.setRowCount(0)
                return

            self.sag_sinav_panel.setEnabled(True)
            self.txt_sinav_ders.setText(sinav.get("ders", ""))
            self.txt_sinav_ad.setText(sinav.get("sinav_adi", ""))
            self.cmb_sinav_formati.blockSignals(True)
            self.cmb_sinav_formati.setCurrentIndex(1 if sinav.get("formati") == "tek_puan" else 0)
            self.cmb_sinav_formati.blockSignals(False)

            self._sube_checkboxlarini_ciz(sinav)

            is_tek = sinav.get("formati") == "tek_puan"
            self.kazanim_alani.setVisible(not is_tek)
            self.lbl_tek_puan_bilgi.setVisible(is_tek)

            if not is_tek:
                onceki_kapsam = self.cmb_kazanim_sube.currentData()
                self.cmb_kazanim_sube.blockSignals(True)
                self.cmb_kazanim_sube.clear()
                self.cmb_kazanim_sube.addItem("Bu Sınavın Genel Şablonu", "")
                for s_adi in sinav.get("subeler", []):
                    self.cmb_kazanim_sube.addItem(f"Şube Özel: {s_adi}", s_adi)
                idx_bul = self.cmb_kazanim_sube.findData(onceki_kapsam)
                self.cmb_kazanim_sube.setCurrentIndex(idx_bul if idx_bul != -1 else 0)
                self.cmb_kazanim_sube.blockSignals(False)
                self.kazanim_tablosunu_ciz()
        finally:
            self._is_rebuilding = False

    def _sube_checkboxlarini_ciz(self, sinav):
        while self.sube_chk_container.count():
            item = self.sube_chk_container.takeAt(0)
            w_old = item.widget()
            if w_old:
                w_old.hide()
                w_old.setParent(None)
                w_old.deleteLater()
        self._sube_checkboxlari = {}

        if not self.sinif_havuzu:
            lbl = QLabel("<span style='color:#686E7A;'>Henüz şube yok (1. Şubelerim sekmesinden ekleyin)</span>")
            self.sube_chk_container.addWidget(lbl)
            return

        dahil = set(sinav.get("subeler", [])) if sinav else set()
        for sube in sorted(self.sinif_havuzu.keys()):
            chk = QCheckBox(sube)
            chk.setStyleSheet("font-weight: 700; color: #2B2E35;")
            chk.setChecked(sube in dahil)
            chk.toggled.connect(lambda checked, s=sube: self._sinav_subesi_toggle(s, checked))
            self.sube_chk_container.addWidget(chk)
            self._sube_checkboxlari[sube] = chk

    def _sinav_subesi_toggle(self, sube, checked):
        if self._is_rebuilding or self.is_initializing:
            return
        sinav = self.aktif_sinav()
        if not sinav:
            return
        subeler = sinav.setdefault("subeler", [])
        if checked and sube not in subeler:
            subeler.append(sube)
        elif not checked and sube in subeler:
            subeler.remove(sube)
        self.veritabanini_kaydet(force=True)
        self._ust_sinav_secicisini_tazele()
        self.sinavlar_sayfasini_tazele()

    def sinav_listesi_secim_degisti(self, current, previous):
        if not current or self._is_rebuilding:
            return
        sid = current.data(Qt.ItemDataRole.UserRole)
        if sid and sid != self.aktif_sinav_id:
            self.veritabanini_kaydet(force=True)
            self.aktif_sinav_id = sid
            self.veritabanini_kaydet(force=True)
            self.tum_gorunumu_tazele()

    def _sinav_meta_degisti(self):
        if self._is_rebuilding or self.is_initializing:
            return
        sinav = self.aktif_sinav()
        if not sinav:
            return
        sinav["ders"] = self.txt_sinav_ders.text().strip() or "Ders"
        sinav["sinav_adi"] = self.txt_sinav_ad.text().strip() or "Sınav"
        self._ust_sinav_secicisini_tazele()
        cur = self.lst_sinavlar.currentItem()
        if cur:
            ikon = "🎯" if sinav.get("formati") == "tek_puan" else "📊"
            cur.setText(f"{ikon} {self.sinav_baslik(sinav)}")
        self.veritabanini_kaydet()

    def _sinav_formati_degisti(self, index):
        if self._is_rebuilding or self.is_initializing:
            return
        sinav = self.aktif_sinav()
        if not sinav:
            return
        self.veritabanini_kaydet(force=True)
        sinav["formati"] = "tek_puan" if index == 1 else "soru_bazli"
        self.veritabanini_kaydet(force=True)
        self.tum_gorunumu_tazele()

    def kazanim_tablosunu_ciz(self):
        sinav = self.aktif_sinav()
        if not sinav or sinav.get("formati") == "tek_puan":
            return
        sube_hedef = self.cmb_kazanim_sube.currentData() or ""
        liste = self.sinav_sube_kazanimlarini_al(sinav, sube_hedef)

        self._is_rebuilding = True
        try:
            self.spin_soru_sayisi.setValue(len(liste))
            self.tablo_kazanim.clearContents()
            self.tablo_kazanim.setRowCount(0)
            self.tablo_kazanim.setRowCount(len(liste))
            stil_puan = "background-color: #FCFBF8; color: #2B2E35; font-weight: 800; font-size: 13px; border: 1.5px solid #DDD6C7; border-radius: 6px; padding: 4px;"
            stil_metin = "background-color: #FCFBF8; color: #2B2E35; font-weight: 600; font-size: 12.5px; border: 1.5px solid #DDD6C7; border-radius: 6px; padding: 5px 8px;"
            kalin = QFont(); kalin.setBold(True)

            for i, k in enumerate(liste):
                it_no = QTableWidgetItem(f"Soru {i + 1}")
                it_no.setFlags(Qt.ItemFlag.ItemIsEnabled)
                it_no.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                it_no.setForeground(QColor("#74561D"))
                it_no.setBackground(QColor("#F5F2EB"))
                it_no.setFont(kalin)
                self.tablo_kazanim.setItem(i, 0, it_no)

                ed_p = QLineEdit(str(k.get("puan", 10)))
                ed_p.setAlignment(Qt.AlignmentFlag.AlignCenter)
                ed_p.setMaxLength(3)
                ed_p.setStyleSheet(stil_puan)
                ed_p.textChanged.connect(self._kazanim_hucre_degisti)
                self.tablo_kazanim.setCellWidget(i, 1, ed_p)

                ed_k = QLineEdit(str(k.get("kazanim", f"Kazanım {i + 1}")))
                ed_k.setStyleSheet(stil_metin)
                ed_k.textChanged.connect(self._kazanim_hucre_degisti)
                self.tablo_kazanim.setCellWidget(i, 2, ed_k)
        finally:
            self._is_rebuilding = False
        self._kazanim_toplamini_guncelle()

    def soru_sayisini_uygula(self):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        yeni_adet = self.spin_soru_sayisi.value()
        sube_hedef = self.cmb_kazanim_sube.currentData() or ""
        eski = list(self.sinav_sube_kazanimlarini_al(sinav, sube_hedef))
        vars_p = max(1, 100 // max(1, yeni_adet))
        yeni_liste = []
        for i in range(yeni_adet):
            if i < len(eski):
                yeni_liste.append({"soru_no": i + 1, "puan": eski[i].get("puan", vars_p), "kazanim": eski[i].get("kazanim", f"Kazanım {i + 1}")})
            else:
                yeni_liste.append({"soru_no": i + 1, "puan": vars_p, "kazanim": f"Kazanım {i + 1}"})
        if sube_hedef:
            sinav.setdefault("sube_kazanimlari", {})[sube_hedef] = yeni_liste
        else:
            sinav["genel_kazanimlar"] = yeni_liste
        self.veritabanini_kaydet(force=True)
        self.kazanim_tablosunu_ciz()
        self._ust_sinav_secicisini_tazele()

    def _kazanim_hucre_degisti(self):
        if self._is_rebuilding or self.is_initializing:
            return
        sinav = self.aktif_sinav()
        if not sinav:
            return
        guncel = []
        for i in range(self.tablo_kazanim.rowCount()):
            wp = self.tablo_kazanim.cellWidget(i, 1)
            wk = self.tablo_kazanim.cellWidget(i, 2)
            p_txt = wp.text().strip() if wp else "0"
            puan = int(p_txt) if p_txt.isdigit() else 0
            metin = wk.text().strip() if wk else f"Kazanım {i + 1}"
            guncel.append({"soru_no": i + 1, "puan": puan, "kazanim": metin})

        sube_hedef = self.cmb_kazanim_sube.currentData() or ""
        if sube_hedef:
            sinav.setdefault("sube_kazanimlari", {})[sube_hedef] = guncel
        else:
            sinav["genel_kazanimlar"] = guncel

        self._kazanim_toplamini_guncelle()
        self.veritabanini_kaydet()

    def _kazanim_toplamini_guncelle(self):
        toplam = 0
        for i in range(self.tablo_kazanim.rowCount()):
            wp = self.tablo_kazanim.cellWidget(i, 1)
            p_txt = wp.text().strip() if wp else "0"
            if p_txt.isdigit():
                toplam += int(p_txt)
        renk = "#2D6246" if toplam == 100 else "#8F3D3D"
        self.lbl_toplam_puan.setText(f"<b style='color:{renk}; font-size:13.5px;'>Toplam Puan: {toplam} / 100</b>")

    def kazanimlari_sinav_subelerine_kopyala(self):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        sube_hedef = self.cmb_kazanim_sube.currentData() or ""
        kaynak = [dict(k) for k in self.sinav_sube_kazanimlarini_al(sinav, sube_hedef)]
        sinav["genel_kazanimlar"] = [dict(k) for k in kaynak]
        for s in sinav.get("subeler", []):
            sinav.setdefault("sube_kazanimlari", {})[s] = [dict(k) for k in kaynak]
        self.veritabanini_kaydet(force=True)
        QMessageBox.information(self, "Uygulandı 🎉", f"Bu kazanım tablosu <b>{self.sinav_baslik(sinav)}</b> sınavının tüm şubelerine uygulandı!")

    def meb_bankasindan_kazanim_ekle(self):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        secilenler = ac_meb_kazanim_bankasi_penceresi(self)
        if not secilenler:
            return
        adet = len(secilenler)
        puan = max(1, 100 // adet)
        yeni = [{"soru_no": i + 1, "puan": puan, "kazanim": k} for i, k in enumerate(secilenler)]
        fark = 100 - sum(x["puan"] for x in yeni)
        if fark != 0:
            yeni[-1]["puan"] += fark
        sube_hedef = self.cmb_kazanim_sube.currentData() or ""
        if sube_hedef:
            sinav.setdefault("sube_kazanimlari", {})[sube_hedef] = yeni
        else:
            sinav["genel_kazanimlar"] = yeni
        self.veritabanini_kaydet(force=True)
        self.kazanim_tablosunu_ciz()
        self._ust_sinav_secicisini_tazele()
        QMessageBox.information(self, "Kazanımlar Eklendi 📚", f"MEB Kazanım Bankasından <b>{adet}</b> kazanım bu sınava aktarıldı!")

    def ac_eda_kazanim_sihirbazi(self):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        d = QDialog(self)
        d.setWindowTitle(f"EDA Kazanım Sihirbazı — {self.sinav_baslik(sinav)}")
        d.setGeometry(150, 100, 700, 500)
        d.setStyleSheet("QDialog { background-color: #F5F2EB; } QLabel { color: #2B2E35; }")
        dl = QVBoxLayout(d)
        dl.addWidget(QLabel("<b>EDA / Senaryo tablosundan kopyaladığınız kazanım satırlarını yapıştırın:</b>"))
        txt_eda = QTextEdit()
        txt_eda.setStyleSheet("background-color: #FCFBF8; color: #2B2E35; font-size: 13px; border: 1.5px solid #DDD6C7; border-radius: 8px; padding: 8px;")
        dl.addWidget(txt_eda)

        btn = QPushButton("⚡ Ayıkla ve Bu Sınava Uygula")
        btn.setStyleSheet("background-color: #5278A3; color: #FCFBF8; font-weight: bold; padding: 11px; border-radius: 8px; border: none;")

        def cozumle():
            metin = txt_eda.toPlainText().strip()
            if not metin:
                return
            yeni = []
            for sat in [s.strip() for s in metin.splitlines() if s.strip()]:
                if any(b in sat.upper() for b in ["KONU SORU", "SENARYO", "KAZANIM TABLOSU"]):
                    continue
                sayilar = re.findall(r'\b\d{1,3}\b', sat)
                puan = 10
                if sayilar and 1 <= int(sayilar[-1]) <= 100:
                    puan = int(sayilar[-1])
                temiz = re.sub(r'^(?:Soru\s*\d+|\d+\s*[\.\-\)]|\d+\.\s*Soru)', '', sat, flags=re.IGNORECASE).strip()
                temiz = re.sub(r'\b\d{1,3}\s*(?:Puan|p)?\b', '', temiz, flags=re.IGNORECASE).strip()
                if len(temiz) >= 3:
                    yeni.append({"soru_no": len(yeni) + 1, "puan": puan, "kazanim": temiz})
            if not yeni:
                QMessageBox.warning(d, "Bulunamadı", "Geçerli kazanım satırı ayıklanamadı.")
                return
            sube_hedef = self.cmb_kazanim_sube.currentData() or ""
            if sube_hedef:
                sinav.setdefault("sube_kazanimlari", {})[sube_hedef] = yeni
            else:
                sinav["genel_kazanimlar"] = yeni
            self.veritabanini_kaydet(force=True)
            self.kazanim_tablosunu_ciz()
            self._ust_sinav_secicisini_tazele()
            QMessageBox.information(d, "Başarılı 🎉", f"<b>{len(yeni)}</b> kazanım bu sınava aktarıldı!")
            d.accept()

        btn.clicked.connect(cozumle)
        dl.addWidget(btn)
        d.exec()

    # -----------------------------------------------------------------
    # SAYFA 3: NOT GİRİŞİ (AKTİF SINAVIN ŞUBE SEKMELERİ)
    # -----------------------------------------------------------------
    def _olustur_notlar_sayfasi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Üst Not Girişi Araç Çubuğu (Grup A: Dikey Okuma + Manuel Çan/Yuvarlama + Geri Al + Sınav Kilidi)
        self.not_arac_kart = QFrame()
        self.not_arac_kart.setObjectName("notAracKart")
        self.not_arac_kart.setStyleSheet("QFrame#notAracKart { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 9px; }")
        nal = QHBoxLayout(self.not_arac_kart)
        nal.setContentsMargins(10, 6, 10, 6)
        nal.setSpacing(6)

        self.chk_dikey_oku = QCheckBox("⬇️ Dikey (Soru Soru Oku)")
        self.chk_dikey_oku.setToolTip("İşaretliyse Enter tuşu bir sonraki öğrencinin aynı sorusuna iner")
        self.chk_dikey_oku.setStyleSheet("font-weight: 800; color: #34577D; background: transparent;")
        self.chk_dikey_oku.stateChanged.connect(lambda st: setattr(self, "okuma_yonu_dikey", self.chk_dikey_oku.isChecked()))
        nal.addWidget(self.chk_dikey_oku)

        self.btn_can_ekle = QPushButton("➕ Çan / Ek Puan")
        self.btn_can_ekle.setToolTip("Aktif şubedeki tüm öğrencilere +N veya -N puan ekle (100 tavanlı)")
        self.btn_can_ekle.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: 800; padding: 5px 10px; border-radius: 7px; font-size: 11px;")
        self.btn_can_ekle.clicked.connect(self.toplu_can_puan_ekle)
        nal.addWidget(self.btn_can_ekle)

        self.btn_sinir_yuvarla = QPushButton("🎯 Sınırları Yuvarla")
        self.btn_sinir_yuvarla.setToolTip("45-49 -> 50, 68-69 -> 70, 83-84 -> 85 toplu yuvarlama")
        self.btn_sinir_yuvarla.setStyleSheet("background-color: #E6EEF6; color: #34577D; border: 1px solid #BFD2E6; font-weight: 800; padding: 5px 10px; border-radius: 7px; font-size: 11px;")
        self.btn_sinir_yuvarla.clicked.connect(self.sinirda_kalanlari_yuvarla)
        nal.addWidget(self.btn_sinir_yuvarla)

        self.btn_bos_sifir = QPushButton("0️⃣ Boşları 0 Yap")
        self.btn_bos_sifir.setStyleSheet("background-color: #ECE7DD; color: #2B2E35; border: 1px solid #CFC6B5; font-weight: 800; padding: 5px 9px; border-radius: 7px; font-size: 11px;")
        self.btn_bos_sifir.clicked.connect(self.bos_puanlari_sifirla)
        nal.addWidget(self.btn_bos_sifir)

        self.btn_geri_al = QPushButton("↩️ Geri Al")
        self.btn_geri_al.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1px solid #DFBABA; font-weight: 800; padding: 5px 9px; border-radius: 7px; font-size: 11px;")
        self.btn_geri_al.clicked.connect(self.not_degisikligini_geri_al)
        nal.addWidget(self.btn_geri_al)

        nal.addStretch()

        self.btn_sinav_kilitle = QPushButton("🔓 Düzenlemeye Açık")
        self.btn_sinav_kilitle.setToolTip("e-Okul'a girdikten sonra kazara değişikliği önlemek için kilitleyin")
        self.btn_sinav_kilitle.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: 800; padding: 5px 11px; border-radius: 7px; font-size: 11px;")
        self.btn_sinav_kilitle.clicked.connect(self.sinav_kilidini_degistir)
        nal.addWidget(self.btn_sinav_kilitle)

        layout.addWidget(self.not_arac_kart)

        self.lbl_not_bos = QLabel(
            "✏️ <b>Not girişine başlamak için:</b><br><br>"
            "1) <b>1. Şubelerim</b> sekmesinden sınıf listenizi ekleyin.<br>"
            "2) <b>2. Sınavlar & Kazanımlar</b> sekmesinden (veya üstteki <b>➕ Yeni Sınav</b> butonundan) sınav oluşturup şubeleri seçin."
        )
        self.lbl_not_bos.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_not_bos.setStyleSheet("background-color: #FCFBF8; color: #5C626E; border: 1px dashed #CFC6B5; border-radius: 12px; padding: 40px; font-size: 13px;")
        layout.addWidget(self.lbl_not_bos)

        self.tab_siniflar = QTabWidget()
        self.tab_siniflar.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #DDD6C7; background-color: #FCFBF8; border-radius: 10px; }
            QTabBar::tab { background-color: #ECE7DD; color: #686E7A; font-weight: bold; padding: 8px 18px; font-size: 12px; border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 3px; border: 1px solid #DDD6C7; border-bottom: none; }
            QTabBar::tab:selected { background-color: #FCFBF8; color: #74561D; border-top: 2.5px solid #A8833D; }
        """)
        layout.addWidget(self.tab_siniflar)
        return w

    def _undo_snapshot_al(self):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        self._aktif_tablolari_modele_yaz()
        kopya = json.loads(json.dumps(sinav.get("notlar", {})))
        self._not_undo_stack.append((self.aktif_sinav_id, kopya))
        if len(self._not_undo_stack) > 15:
            self._not_undo_stack.pop(0)

    def not_degisikligini_geri_al(self):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        if sinav.get("kilitli"):
            QMessageBox.warning(self, "Kilitli Sınav 🔒", "Bu sınav kilitli! Değişiklik yapmak için önce kilidi açın.")
            return
        for idx in range(len(self._not_undo_stack) - 1, -1, -1):
            sid, onceki_notlar = self._not_undo_stack[idx]
            if sid == self.aktif_sinav_id:
                self._not_undo_stack.pop(idx)
                sinav["notlar"] = onceki_notlar
                self.veritabanini_kaydet(force=True)
                self.not_tablolarini_tazele()
                self.rapor_ozetini_tazele()
                QMessageBox.information(self, "Geri Alındı ↩️", "Önceki not durumuna başarıyla geri dönüldü.")
                return
        QMessageBox.information(self, "Bilgi", "Bu sınav için geri alınacak toplu işlem kaydı bulunmuyor.")

    def sinav_kilidini_degistir(self):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        sinav["kilitli"] = not bool(sinav.get("kilitli", False))
        self.veritabanini_kaydet(force=True)
        self.not_tablolarini_tazele()
        self.eokul_sayfasini_tazele()

    def _kilit_gorunumunu_guncelle(self, sinav):
        kilitli = bool(sinav and sinav.get("kilitli", False))
        for b in (self.btn_can_ekle, self.btn_sinir_yuvarla, self.btn_bos_sifir, self.btn_geri_al):
            b.setEnabled(not kilitli)
        if kilitli:
            self.btn_sinav_kilitle.setText("🔒 Kilitli (e-Okul Onaylı)")
            self.btn_sinav_kilitle.setStyleSheet("background-color: #F5E6E6; color: #8F3D3D; border: 1.5px solid #B96363; font-weight: 800; padding: 5px 11px; border-radius: 7px; font-size: 11px;")
        else:
            self.btn_sinav_kilitle.setText("🔓 Düzenlemeye Açık")
            self.btn_sinav_kilitle.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: 800; padding: 5px 11px; border-radius: 7px; font-size: 11px;")

    def _aktif_not_subesi(self):
        idx = self.tab_siniflar.currentIndex()
        if idx < 0:
            return None
        return self.tab_siniflar.tabText(idx)

    def toplu_can_puan_ekle(self):
        sinav = self.aktif_sinav()
        sube = self._aktif_not_subesi()
        if not sinav or not sube:
            return
        if sinav.get("kilitli"):
            QMessageBox.warning(self, "Kilitli Sınav 🔒", "Önce sınav kilidini açın.")
            return
        ek_deger, ok = QInputDialog.getInt(
            self, "Toplu Çan / Ek Puan ➕",
            f"<b>{sube}</b> şubesinde sınava giren tüm öğrencilere kaç puan eklensin?\n(Düşürmek için eksi değer girebilirsiniz; sonuçlar 0–100 aralığında kalır):",
            5, -50, 50, 1
        )
        if not ok or ek_deger == 0:
            return
        self._undo_snapshot_al()
        formati = sinav.get("formati", "soru_bazli")
        s_not = sinav.setdefault("notlar", {}).setdefault(sube, {})
        etkilenen = 0
        for o in self.sinif_havuzu.get(sube, []):
            k = s_not.get(o["no"])
            if not isinstance(k, dict) or k.get("durum", "Girdi") == "Girmedi":
                continue
            girildi, ham, eski_ek, _ = ogrenci_son_notu_hesapla(k, formati)
            if not girildi:
                continue
            if formati == "soru_bazli":
                yeni_ek = max(-ham, min(100.0 - ham, eski_ek + ek_deger))
                k["ek_puan"] = round(yeni_ek, 2)
            else:
                yeni_not = max(0, min(100, int(round(ham + ek_deger))))
                k["tek_not"] = str(yeni_not)
            etkilenen += 1
        self.veritabanini_kaydet(force=True)
        self.not_tablolarini_tazele()
        self.rapor_ozetini_tazele()
        QMessageBox.information(self, "Uygulandı ➕", f"<b>{sube}</b> şubesinde <b>{etkilenen}</b> öğrenciye <b>{ek_deger:+d} puan</b> uygulandı.\n(İsterseniz '↩️ Geri Al' ile eski hâline dönebilirsiniz.)")

    def sinirda_kalanlari_yuvarla(self):
        sinav = self.aktif_sinav()
        sube = self._aktif_not_subesi()
        if not sinav or not sube:
            return
        if sinav.get("kilitli"):
            QMessageBox.warning(self, "Kilitli Sınav 🔒", "Önce sınav kilidini açın.")
            return

        d = QDialog(self)
        d.setWindowTitle(f"🎯 Sınırda Kalanları Yuvarla — {sube}")
        d.setFixedWidth(400)
        d.setStyleSheet("QDialog { background-color: #F5F2EB; } QLabel, QCheckBox { color: #2B2E35; font-weight: 700; }")
        dl = QVBoxLayout(d)
        dl.setContentsMargins(18, 16, 18, 16)
        dl.setSpacing(10)
        dl.addWidget(QLabel(f"<b>{sube}</b> şubesinde hangi sınır notları yukarı tamamlansın?"))
        c50 = QCheckBox("45 – 49 arası notları 50'ye tamamla (Geçme Barajı)")
        c50.setChecked(True)
        c70 = QCheckBox("68 – 69 arası notları 70'e tamamla (Teşekkür Barajı)")
        c70.setChecked(True)
        c85 = QCheckBox("83 – 84 arası notları 85'e tamamla (Takdir Barajı)")
        c85.setChecked(True)
        for c in (c50, c70, c85):
            dl.addWidget(c)
        btn_ok = QPushButton("🎯 Seçili Sınırları Uygula")
        btn_ok.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; padding: 10px; border-radius: 8px; border: none;")
        btn_ok.clicked.connect(d.accept)
        dl.addWidget(btn_ok)
        if d.exec() != QDialog.DialogCode.Accepted:
            return

        self._undo_snapshot_al()
        formati = sinav.get("formati", "soru_bazli")
        s_not = sinav.setdefault("notlar", {}).setdefault(sube, {})
        etkilenen = 0
        for o in self.sinif_havuzu.get(sube, []):
            k = s_not.get(o["no"])
            if not isinstance(k, dict) or k.get("durum", "Girdi") == "Girmedi":
                continue
            girildi, ham, eski_ek, son_not = ogrenci_son_notu_hesapla(k, formati)
            if not girildi:
                continue
            hedef = None
            if c50.isChecked() and 45 <= son_not <= 49:
                hedef = 50
            elif c70.isChecked() and 68 <= son_not <= 69:
                hedef = 70
            elif c85.isChecked() and 83 <= son_not <= 84:
                hedef = 85
            if hedef is not None:
                if formati == "soru_bazli":
                    k["ek_puan"] = round(hedef - ham, 2)
                else:
                    k["tek_not"] = str(hedef)
                etkilenen += 1
        self.veritabanini_kaydet(force=True)
        self.not_tablolarini_tazele()
        self.rapor_ozetini_tazele()
        QMessageBox.information(self, "Yuvarlama Tamamlandı 🎯", f"<b>{etkilenen}</b> sınırda kalan öğrencinin notu güncellendi.")

    def bos_puanlari_sifirla(self):
        sinav = self.aktif_sinav()
        sube = self._aktif_not_subesi()
        if not sinav or not sube or sinav.get("kilitli"):
            return
        self._undo_snapshot_al()
        formati = sinav.get("formati", "soru_bazli")
        s_not = sinav.setdefault("notlar", {}).setdefault(sube, {})
        s_say = len(self.sinav_sube_kazanimlarini_al(sinav, sube)) if formati == "soru_bazli" else 1
        for o in self.sinif_havuzu.get(sube, []):
            k = s_not.setdefault(o["no"], {"scores": [], "ek_puan": 0, "tek_not": "", "durum": "Girdi"})
            if k.get("durum", "Girdi") == "Girmedi":
                continue
            if formati == "soru_bazli":
                sc = list(k.get("scores", []))
                while len(sc) < s_say:
                    sc.append("")
                k["scores"] = ["0" if str(x).strip() == "" else str(x) for x in sc[:s_say]]
            else:
                if str(k.get("tek_not", "")).strip() == "":
                    k["tek_not"] = "0"
        self.veritabanini_kaydet(force=True)
        self.not_tablolarini_tazele()
        self.rapor_ozetini_tazele()

    def not_tablolarini_tazele(self):
        self._is_rebuilding = True
        try:
            aktif_idx = max(0, self.tab_siniflar.currentIndex())
            self.tab_siniflar.clear()
            sinav = self.aktif_sinav()
            self._kilit_gorunumunu_guncelle(sinav)
            subeler = [s for s in (sinav.get("subeler", []) if sinav else []) if s in self.sinif_havuzu]

            if not sinav or not subeler:
                self.lbl_not_bos.setVisible(True)
                self.tab_siniflar.setVisible(False)
                self.not_arac_kart.setVisible(False)
                return

            self.lbl_not_bos.setVisible(False)
            self.tab_siniflar.setVisible(True)
            self.not_arac_kart.setVisible(True)

            notlar_map = sinav.get("notlar", {})
            for sube_adi in subeler:
                ogrenciler = self.sinif_havuzu[sube_adi]
                tablo = self._sinif_sekmesi_kur(sinav, sube_adi, ogrenciler)
                self._tabloyu_notlarla_doldur(sinav, tablo, sube_adi, ogrenciler, notlar_map.get(sube_adi, {}))
            if aktif_idx < self.tab_siniflar.count():
                self.tab_siniflar.setCurrentIndex(aktif_idx)
        finally:
            self._is_rebuilding = False

    def _sinif_sekmesi_kur(self, sinav, sube_adi, ogrenciler):
        kalin = QFont(); kalin.setBold(True)
        formati = sinav.get("formati", "soru_bazli")
        kilitli = bool(sinav.get("kilitli", False))
        tab_w = QWidget()
        lay = QVBoxLayout(tab_w)
        lay.setContentsMargins(10, 10, 10, 10)

        if formati == "soru_bazli":
            soru_listesi = self.sinav_sube_kazanimlarini_al(sinav, sube_adi)
            s_sayisi = len(soru_listesi)
            basliklar = ["Öğrenci No", "Adı Soyadı", "Durum"] + [f"S{i + 1} ({k['puan']}p)" for i, k in enumerate(soru_listesi)] + ["Ek (+/-)", "SON NOT"]
        else:
            soru_listesi = [{"soru_no": 1, "puan": 100}]
            s_sayisi = 1
            basliklar = ["Öğrenci No", "Adı Soyadı", "Durum", "SINAV NOTU (100)"]

        tablo = QTableWidget(len(ogrenciler) + 1, len(basliklar))
        tab_w.tablo = tablo
        tablo.setHorizontalHeaderLabels(basliklar)
        tablo.verticalHeader().setDefaultSectionSize(39)
        tablo.verticalHeader().setVisible(False)
        tablo.setColumnWidth(0, 90)
        tablo.setColumnWidth(1, 205)
        tablo.setColumnWidth(2, 92)
        if formati == "tek_puan":
            tablo.setColumnWidth(3, 155)
        else:
            for s in range(s_sayisi):
                tablo.setColumnWidth(3 + s, 70)
            tablo.setColumnWidth(3 + s_sayisi, 68)
            tablo.setColumnWidth(4 + s_sayisi, 84)

        for r, ogr in enumerate(ogrenciler):
            i_no = QTableWidgetItem(ogr["no"])
            i_no.setFlags(Qt.ItemFlag.ItemIsEnabled)
            i_no.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            i_no.setBackground(QColor("#FCFBF8"))
            i_no.setForeground(QColor("#74561D"))
            i_no.setFont(kalin)

            ad_goster = ogr["ad_soyad"] + ("  🧩 [BEP]" if ogr.get("bep") else "")
            i_ad = QTableWidgetItem(ad_goster)
            i_ad.setFlags(Qt.ItemFlag.ItemIsEnabled)
            i_ad.setBackground(QColor("#E5F0EA") if ogr.get("bep") else QColor("#FCFBF8"))
            i_ad.setForeground(QColor("#2D6246") if ogr.get("bep") else QColor("#2B2E35"))
            i_ad.setFont(kalin)

            tablo.setItem(r, 0, i_no)
            tablo.setItem(r, 1, i_ad)

            cmb = QComboBox()
            cmb.addItems(["Girdi", "Girmedi"])
            cmb.setEnabled(not kilitli)
            cmb.setStyleSheet("QComboBox { background-color: #F5F2EB; color: #34577D; font-weight: bold; border: 1px solid #DDD6C7; border-radius: 6px; padding: 2px 5px; }")
            tablo.setCellWidget(r, 2, cmb)

            if formati == "soru_bazli":
                for s in range(s_sayisi):
                    maks = soru_listesi[s].get("puan", 10)
                    kutu = HizliNotKutusu(
                        r, 3 + s, len(ogrenciler), 3, 3 + s_sayisi - 1, tablo,
                        lambda t=tablo, n=len(ogrenciler), sc=s_sayisi, sa=sube_adi: self.canli_tablo_hesapla(t, n, sc, sa),
                        max_puan=maks,
                        dikey_mod_fn=lambda: self.okuma_yonu_dikey,
                    )
                    kutu.setEnabled(not kilitli)
                    tablo.setCellWidget(r, 3 + s, kutu)

                # Manuel Ek / Kanaat Puanı Kutusu (+/-)
                kutu_ek = HizliNotKutusu(
                    r, 3 + s_sayisi, len(ogrenciler), 3 + s_sayisi, 3 + s_sayisi, tablo,
                    lambda t=tablo, n=len(ogrenciler), sc=s_sayisi, sa=sube_adi: self.canli_tablo_hesapla(t, n, sc, sa),
                    max_puan=100, ek_modu=True,
                )
                kutu_ek.setEnabled(not kilitli)
                tablo.setCellWidget(r, 3 + s_sayisi, kutu_ek)

                # Düzenlenebilir SON NOT Kutusu (Öğretmen direkt son notu yazarsa Ek Puan otomatik güncellenir!)
                kutu_son = HizliNotKutusu(
                    r, 4 + s_sayisi, len(ogrenciler), 4 + s_sayisi, 4 + s_sayisi, tablo,
                    lambda t=tablo, row=r, n=len(ogrenciler), sc=s_sayisi, sa=sube_adi: self._son_not_manuel_degisti(t, row, n, sc, sa),
                    max_puan=100, son_not_modu=True,
                )
                kutu_son.setEnabled(not kilitli)
                tablo.setCellWidget(r, 4 + s_sayisi, kutu_son)
            else:
                kutu = HizliNotKutusu(
                    r, 3, len(ogrenciler), 3, 3, tablo,
                    lambda t=tablo, n=len(ogrenciler), sa=sube_adi: self.canli_tablo_hesapla(t, n, 1, sa),
                    max_puan=100,
                    dikey_mod_fn=lambda: True,
                )
                kutu.setEnabled(not kilitli)
                tablo.setCellWidget(r, 3, kutu)

            cmb.currentIndexChanged.connect(
                lambda idx, t=tablo, row=r, sc=s_sayisi, n=len(ogrenciler), sa=sube_adi: self.ogrenci_durum_degisti(t, row, sc, n, sa)
            )

        satir_son = len(ogrenciler)
        it_c = QTableWidgetItem("---")
        it_c.setBackground(QColor("#ECE7DD")); it_c.setForeground(QColor("#686E7A"))
        tablo.setItem(satir_son, 0, it_c)

        it_l = QTableWidgetItem("BAŞARI YÜZDESİ (%)" if formati == "soru_bazli" else "SINIF ORTALAMASI")
        it_l.setFont(kalin); it_l.setBackground(QColor("#ECE7DD")); it_l.setForeground(QColor("#2B2E35"))
        tablo.setItem(satir_son, 1, it_l)

        it_b = QTableWidgetItem("")
        it_b.setBackground(QColor("#ECE7DD"))
        tablo.setItem(satir_son, 2, it_b)

        for col_i in range(3, len(basliklar)):
            it = QTableWidgetItem("" if (formati == "soru_bazli" and col_i == 3 + s_sayisi) else ("%0.0" if formati == "soru_bazli" else "0.0"))
            it.setFont(kalin); it.setBackground(QColor("#ECE7DD")); it.setForeground(QColor("#2D6246"))
            it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            tablo.setItem(satir_son, col_i, it)

        lay.addWidget(tablo)
        self.tab_siniflar.addTab(tab_w, sube_adi)
        return tablo

    def _son_not_manuel_degisti(self, tablo, satir, ogr_sayisi, soru_sayisi, sube_adi):
        """Öğretmen SON NOT kutusuna elle değer girdiğinde Ek (+/-) puanını otomatik hesaplar."""
        k_son = tablo.cellWidget(satir, 4 + soru_sayisi)
        k_ek = tablo.cellWidget(satir, 3 + soru_sayisi)
        if not k_son or not k_ek:
            return
        hedef = puan_sayiya(k_son.text())
        ham = 0.0
        for s in range(soru_sayisi):
            ks = tablo.cellWidget(satir, 3 + s)
            v = puan_sayiya(ks.text()) if ks else None
            if v is not None:
                ham += v
        k_ek.blockSignals(True)
        if hedef is None:
            k_ek.setText("")
        else:
            fark = round(hedef - ham, 2)
            k_ek.setText("" if abs(fark) < 1e-6 else (f"+{puan_metni(fark)}" if fark > 0 else puan_metni(fark)))
        k_ek.blockSignals(False)
        self.canli_tablo_hesapla(tablo, ogr_sayisi, soru_sayisi, sube_adi, son_not_koru_satir=satir)

    def _tabloyu_notlarla_doldur(self, sinav, tablo, sube_adi, ogrenciler, not_haritasi):
        formati = sinav.get("formati", "soru_bazli")
        kilitli = bool(sinav.get("kilitli", False))
        if formati == "soru_bazli":
            s_sayisi = len(self.sinav_sube_kazanimlarini_al(sinav, sube_adi))
            for r, ogr in enumerate(ogrenciler):
                kayit = not_haritasi.get(ogr["no"], {})
                durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"
                p_list = kayit.get("scores", []) if isinstance(kayit, dict) else []
                ek_val = puan_sayiya(kayit.get("ek_puan", 0)) if isinstance(kayit, dict) else 0.0

                cmb = tablo.cellWidget(r, 2)
                if cmb:
                    cmb.blockSignals(True); cmb.setCurrentText(durum); cmb.blockSignals(False)

                for s in range(s_sayisi):
                    k = tablo.cellWidget(r, 3 + s)
                    if not k:
                        continue
                    k.blockSignals(True)
                    if durum == "Girmedi":
                        k.setText(""); k.setEnabled(False)
                    else:
                        k.setEnabled(not kilitli)
                        k.setText(str(p_list[s]).strip() if s < len(p_list) else "")
                    k.blockSignals(False)

                k_ek = tablo.cellWidget(r, 3 + s_sayisi)
                k_son = tablo.cellWidget(r, 4 + s_sayisi)
                if k_ek:
                    k_ek.blockSignals(True)
                    if durum == "Girmedi":
                        k_ek.setText(""); k_ek.setEnabled(False)
                    else:
                        k_ek.setEnabled(not kilitli)
                        if ek_val and abs(ek_val) > 1e-6:
                            k_ek.setText(f"+{puan_metni(ek_val)}" if ek_val > 0 else puan_metni(ek_val))
                        else:
                            k_ek.setText("")
                    k_ek.blockSignals(False)
                if k_son:
                    k_son.blockSignals(True)
                    k_son.setEnabled(not kilitli and durum != "Girmedi")
                    if durum == "Girmedi":
                        k_son.setText("")
                    k_son.blockSignals(False)
            self.canli_tablo_hesapla(tablo, len(ogrenciler), s_sayisi, sube_adi)
        else:
            for r, ogr in enumerate(ogrenciler):
                kayit = not_haritasi.get(ogr["no"], {})
                durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"
                tek_not = kayit.get("tek_not", "") if isinstance(kayit, dict) else ""

                cmb = tablo.cellWidget(r, 2)
                if cmb:
                    cmb.blockSignals(True); cmb.setCurrentText(durum); cmb.blockSignals(False)

                k = tablo.cellWidget(r, 3)
                if k:
                    k.blockSignals(True)
                    if durum == "Girmedi":
                        k.setText(""); k.setEnabled(False)
                    else:
                        k.setEnabled(not kilitli); k.setText(str(tek_not).strip())
                    k.blockSignals(False)
            self.canli_tablo_hesapla(tablo, len(ogrenciler), 1, sube_adi)

    def ogrenci_durum_degisti(self, tablo, satir, soru_sayisi, ogr_sayisi, sube_adi):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        kilitli = bool(sinav.get("kilitli", False))
        cmb = tablo.cellWidget(satir, 2)
        durum = cmb.currentText() if cmb else "Girdi"
        if sinav.get("formati") == "soru_bazli":
            for s in range(soru_sayisi + 2):
                k = tablo.cellWidget(satir, 3 + s)
                if k:
                    k.blockSignals(True)
                    if durum == "Girmedi":
                        k.setText(""); k.setEnabled(False)
                    else:
                        k.setEnabled(not kilitli)
                    k.blockSignals(False)
        else:
            k = tablo.cellWidget(satir, 3)
            if k:
                k.blockSignals(True)
                if durum == "Girmedi":
                    k.setText(""); k.setEnabled(False)
                else:
                    k.setEnabled(not kilitli)
                k.blockSignals(False)
        self.canli_tablo_hesapla(tablo, ogr_sayisi, soru_sayisi, sube_adi)

    def canli_tablo_hesapla(self, tablo, ogr_sayisi, soru_sayisi, sube_adi, son_not_koru_satir=-1):
        sinav = self.aktif_sinav()
        if not sinav:
            return
        giren = 0
        if sinav.get("formati") == "soru_bazli":
            s_kaz = self.sinav_sube_kazanimlarini_al(sinav, sube_adi)
            tum_son_notlar = 0.0
            for r in range(ogr_sayisi):
                cmb = tablo.cellWidget(r, 2)
                durum = cmb.currentText() if cmb else "Girdi"
                ham = 0.0
                girildi = False
                for s in range(soru_sayisi):
                    k = tablo.cellWidget(r, 3 + s)
                    v = puan_sayiya(k.text()) if k else None
                    if v is not None:
                        ham += v
                        girildi = True
                k_ek = tablo.cellWidget(r, 3 + soru_sayisi)
                ek_v = puan_sayiya(k_ek.text()) if k_ek else None
                ek_v = ek_v if ek_v is not None else 0.0
                if abs(ek_v) > 1e-6:
                    girildi = True

                k_son = tablo.cellWidget(r, 4 + soru_sayisi)
                if durum == "Girdi" and girildi:
                    ham_ek = max(0.0, min(100.0, ham + ek_v))
                    son_int = int(math.ceil(ham_ek - 1e-9))
                    if k_son and r != son_not_koru_satir:
                        k_son.blockSignals(True)
                        k_son.setText(str(son_int))
                        k_son.blockSignals(False)
                    tum_son_notlar += son_int
                    giren += 1
                else:
                    if k_son and r != son_not_koru_satir:
                        k_son.blockSignals(True)
                        k_son.setText("")
                        k_son.blockSignals(False)

            toplam_sinav_p = 0
            for s in range(soru_sayisi):
                p_maks = s_kaz[s]["puan"] if s < len(s_kaz) else 10
                toplam_sinav_p += p_maks
                s_top = 0.0
                for r in range(ogr_sayisi):
                    cmb = tablo.cellWidget(r, 2)
                    if cmb and cmb.currentText() == "Girdi":
                        k = tablo.cellWidget(r, 3 + s)
                        v = puan_sayiya(k.text()) if k else None
                        if v is not None:
                            s_top += v
                payda = giren * p_maks
                yuzde = (s_top / payda * 100.0) if payda > 0 else 0.0
                it_y = tablo.item(ogr_sayisi, 3 + s)
                if it_y:
                    it_y.setText(f"%{yuzde:.1f}")

            it_g = tablo.item(ogr_sayisi, 4 + soru_sayisi)
            if it_g:
                ort_s = (tum_son_notlar / giren) if giren > 0 else 0.0
                it_g.setText(f"{ort_s:.1f}p")
        else:
            not_top = 0.0
            for r in range(ogr_sayisi):
                cmb = tablo.cellWidget(r, 2)
                k = tablo.cellWidget(r, 3)
                v = puan_sayiya(k.text()) if k else None
                if cmb and cmb.currentText() == "Girdi" and v is not None:
                    not_top += int(math.ceil(max(0.0, min(100.0, v)) - 1e-9))
                    giren += 1
            it_o = tablo.item(ogr_sayisi, 3)
            if it_o:
                it_o.setText(f"{(not_top / giren) if giren > 0 else 0.0:.1f}")

        self.veritabanini_kaydet()

    # -----------------------------------------------------------------
    # MOBİL QR & ODA KODU PENCERESİ + BULUT SENKRONİZASYONU (SINAV BAZLI)
    # -----------------------------------------------------------------
    def ac_mobil_qr_penceresi(self):
        d = QDialog(self)
        d.setWindowTitle("Mobil Bağlantı & Özel Oda Kodu")
        d.setFixedWidth(400)
        d.setStyleSheet("QDialog { background-color: #F5F2EB; } QLabel { color: #2B2E35; }")
        lay = QVBoxLayout(d)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)

        lbl_h = QLabel(f"<b>📱 {html_mod.escape(self.kullanici_adi)} — Mobil Not Masası</b>")
        lbl_h.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_h.setStyleSheet("color: #74561D; font-size: 13.5px;")
        lay.addWidget(lbl_h)

        lbl_qr = QLabel()
        lbl_qr.setFixedSize(160, 160)
        lbl_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_qr.setStyleSheet("background-color: #FFFFFF; border: 1px solid #DDD6C7; border-radius: 10px; padding: 4px;")
        lay.addWidget(lbl_qr, alignment=Qt.AlignmentFlag.AlignCenter)

        def qr_ciz():
            link = self.guncel_mobil_link()
            try:
                import qrcode
                qr = qrcode.QRCode(version=1, box_size=4, border=1)
                qr.add_data(link); qr.make(fit=True)
                buf = io.BytesIO()
                qr.make_image(fill_color="black", back_color="white").save(buf, format="PNG")
                pix = QPixmap(); pix.loadFromData(buf.getvalue())
                if not pix.isNull():
                    lbl_qr.setPixmap(pix.scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio))
                    return
            except Exception:
                pass
            enc = urllib.parse.quote(link, safe="")
            ctx = ssl._create_unverified_context()
            for u in [f"https://quickchart.io/qr?size=150&text={enc}", f"https://api.qrserver.com/v1/create-qr-code/?size=150x150&data={enc}"]:
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=4, context=ctx) as res:
                        pix = QPixmap(); pix.loadFromData(res.read())
                        if not pix.isNull():
                            lbl_qr.setPixmap(pix)
                            return
                except Exception:
                    continue
            lbl_qr.setText("🌐 QR oluşturulamadı\nTarayıcıda Aç'ı kullanın")

        qr_ciz()

        row = QHBoxLayout()
        ed_oda = QLineEdit(self.oda_kodu)
        ed_oda.setStyleSheet("background-color: #FCFBF8; color: #34577D; font-weight: bold; border: 1.5px solid #DDD6C7; border-radius: 7px; padding: 7px;")
        row.addWidget(ed_oda)
        btn_kaydet = QPushButton("🔒 Oda Kodunu Güncelle")
        btn_kaydet.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; padding: 7px 10px; border-radius: 7px; border: none;")

        def guncelle():
            self.oda_kodu = sanitize_topic_part(ed_oda.text())
            ed_oda.setText(self.oda_kodu)
            self.veritabanini_kaydet(force=True)
            qr_ciz()
            QMessageBox.information(d, "Güncellendi 🔒", f"Yeni kanal:\n{self.build_topic('setup')}")

        btn_kaydet.clicked.connect(guncelle)
        row.addWidget(btn_kaydet)
        lay.addLayout(row)

        btn_ac = QPushButton("🔗 Mobil Sayfayı Tarayıcıda Aç")
        btn_ac.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: bold; padding: 9px; border-radius: 8px; border: none;")
        btn_ac.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.guncel_mobil_link())))
        lay.addWidget(btn_ac)

        info = QLabel(
            f"<b>Kanalınız:</b> <code>{self.build_topic('setup')}</code><br>"
            "Karekodu okuttuğunuzda telefonunuzda kullanıcı adınız ve oda kodunuz otomatik tanımlanır."
        )
        info.setWordWrap(True)
        info.setStyleSheet("background-color: #ECE7DD; color: #5C626E; border-radius: 8px; padding: 9px; font-size: 11px;")
        lay.addWidget(info)
        d.exec()

    def sinavi_telefona_gonder(self):
        sinav = self.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce en az bir sınav oluşturmalısınız!")
            return
        subeler = [s for s in sinav.get("subeler", []) if s in self.sinif_havuzu]
        if not subeler:
            QMessageBox.warning(self, "Uyarı", "Bu sınava dahil edilmiş en az bir şube olmalıdır!")
            return

        self.veritabanini_kaydet(force=True)
        formati = sinav.get("formati", "soru_bazli")
        notlar_map = sinav.get("notlar", {})
        subeler_paketi = {}

        for s_adi in subeler:
            ogr_list = self.sinif_havuzu[s_adi]
            s_not = notlar_map.get(s_adi, {})
            if formati == "soru_bazli":
                ham_k = self.sinav_sube_kazanimlarini_al(sinav, s_adi)
                q_list = [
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
                q_list = [{"no": 1, "soru_no": 1, "max": 100, "puan": 100, "kazanim": "100 Üzerinden Tek Not"}]

            ogrenciler_detay = []
            for o in ogr_list:
                no = o["no"]
                kayit = s_not.get(no, {})
                durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"
                if formati == "soru_bazli":
                    scores = kayit.get("scores", []) if isinstance(kayit, dict) else []
                    has_any = any(str(p).strip().isdigit() for p in scores)
                    sc = [int(p) if str(p).strip().isdigit() else 0 for p in scores]
                    while len(sc) < len(q_list):
                        sc.append(0)
                else:
                    t_not = str(kayit.get("tek_not", "")).strip() if isinstance(kayit, dict) else ""
                    has_any = t_not.isdigit()
                    sc = [int(t_not)] if t_not.isdigit() else [0]
                ogrenciler_detay.append({
                    "no": no,
                    "name": o["ad_soyad"],
                    "scores": sc,
                    "durum": durum,
                    "graded": (durum == "Girmedi") or has_any
                })
            subeler_paketi[s_adi] = {"ogrenciler": ogrenciler_detay, "questions": q_list}

        payload = {
            "type": "setup",
            "version": 3,
            "sinav_id": sinav["id"],
            "ders": sinav.get("ders", "Ders"),
            "sinav": sinav.get("sinav_adi", "Sınav"),
            "formati": formati,
            "subeler": subeler_paketi
        }

        topic = self.build_topic("setup")
        try:
            req = urllib.request.Request(
                f"https://ntfy.sh/{topic}",
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Title": f"{sinav.get('ders', 'Sinav')} Kurulumu", "Filename": "setup.json"},
                method="PUT"
            )
            with urllib.request.urlopen(req, timeout=10, context=ssl._create_unverified_context()):
                pass
            QMessageBox.information(
                self, "Telefona İletildi 🚀",
                f"<b>{self.sinav_baslik(sinav)}</b> sınavı buluta gönderildi!\n"
                f"🔒 Kanal: <b>{topic}</b>\n"
                f"🏫 Şubeler: <b>{', '.join(subeler)}</b>\n\n"
                "Telefonunuzdan '📥 İndir' butonuna basarak bu sınavı alabilirsiniz."
            )
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Buluta aktarılamadı: {e}")

    def buluttan_notlari_otomatik_cek(self):
        cloud_topic = self.build_topic("sync")
        url = f"https://ntfy.sh/{cloud_topic}/json?poll=1"
        try:
            ctx = ssl._create_unverified_context()
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8, context=ctx) as res:
                satirlar = [s for s in res.read().decode("utf-8").strip().split("\n") if s.strip()]

            if not satirlar:
                QMessageBox.warning(self, "Bulut Boş", f"Telefondan henüz not gönderilmemiş!\n🔒 Kanal: <b>{cloud_topic}</b>")
                return

            veri = None
            for raw_line in reversed(satirlar):
                try:
                    msg = json.loads(raw_line)
                    if msg.get("attachment") and msg["attachment"].get("url"):
                        att_req = urllib.request.Request(msg["attachment"]["url"], headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(att_req, timeout=10, context=ctx) as att_res:
                            veri = json.loads(att_res.read().decode("utf-8"))
                        break
                    elif msg.get("message"):
                        cand = json.loads(msg["message"])
                        if isinstance(cand, dict) and ("students" in cand or "branches" in cand):
                            veri = cand
                            break
                except Exception:
                    continue

            if not isinstance(veri, dict):
                QMessageBox.warning(self, "Hata", "Bulutta geçerli not paketi bulunamadı!")
                return

            self.veritabanini_kaydet(force=True)
            gelen_sid = veri.get("sinav_id") or self.aktif_sinav_id or ("sinav_" + uuid.uuid4().hex[:8])
            gelen_ders = veri.get("ders", "Ders")
            gelen_sinav = veri.get("sinav", "Sınav")
            gelen_format = veri.get("formati", "soru_bazli")

            if gelen_sid not in self.sinavlar:
                raw_qs = veri.get("questions", [])
                kaz_list = [
                    {"soru_no": q.get("no") or q.get("soru_no") or (i + 1), "puan": q.get("max") or q.get("puan") or 10, "kazanim": q.get("kazanim", f"Kazanım {i + 1}")}
                    for i, q in enumerate(raw_qs)
                ] or self.varsayilan_kazanim_listesi(8)
                self.sinavlar[gelen_sid] = {
                    "id": gelen_sid,
                    "ders": gelen_ders,
                    "sinav_adi": gelen_sinav,
                    "formati": gelen_format,
                    "subeler": [],
                    "genel_kazanimlar": kaz_list,
                    "sube_kazanimlari": {},
                    "notlar": {}
                }

            hedef_sinav = self.sinavlar[gelen_sid]
            hedef_sinav["formati"] = gelen_format
            self.aktif_sinav_id = gelen_sid

            branches = veri.get("branches")
            if not isinstance(branches, dict) or not branches:
                branches = {veri.get("sube", "9-A"): {"students": veri.get("students", [])}}

            toplam_ogr = 0
            aktarilan_subeler = []
            for sube_adi, b_cfg in branches.items():
                ogrenciler = b_cfg.get("students", []) if isinstance(b_cfg, dict) else []
                if not ogrenciler:
                    continue
                if sube_adi not in self.sinif_havuzu:
                    self.sinif_havuzu[sube_adi] = [{"no": str(o.get("no", "")).strip(), "ad_soyad": o.get("name", "")} for o in ogrenciler]
                if sube_adi not in hedef_sinav["subeler"]:
                    hedef_sinav["subeler"].append(sube_adi)

                sube_not = hedef_sinav.setdefault("notlar", {}).setdefault(sube_adi, {})
                say = 0
                for o in ogrenciler:
                    no = str(o.get("no", "")).strip()
                    scores = o.get("scores", [])
                    durum = o.get("durum")
                    graded = o.get("graded")
                    if durum not in ("Girdi", "Girmedi"):
                        durum = "Girdi" if any(int(x) > 0 for x in scores if str(x).isdigit()) else "Girmedi"

                    if gelen_format == "soru_bazli":
                        if durum == "Girmedi":
                            sc_str = ["" for _ in scores]
                        elif graded is True or any(int(x) > 0 for x in scores if str(x).isdigit()):
                            sc_str = [str(x) for x in scores]
                        else:
                            sc_str = ["" if str(x) == "0" else str(x) for x in scores]
                        sube_not[no] = {"scores": sc_str, "tek_not": "", "durum": durum}
                    else:
                        t_val = str(scores[0]).strip() if scores else ""
                        if durum == "Girmedi":
                            t_str = ""
                        elif graded is True:
                            t_str = t_val if t_val != "" else "0"
                        else:
                            t_str = "" if t_val == "0" else t_val
                        sube_not[no] = {"scores": [], "tek_not": t_str, "durum": durum}
                    say += 1
                toplam_ogr += say
                aktarilan_subeler.append(f"{sube_adi} ({say})")

            self.veritabanini_kaydet(force=True)
            self.tum_gorunumu_tazele()
            QMessageBox.information(
                self, "Senkronizasyon Başarılı 🎉",
                f"📝 <b>Sınav:</b> {self.sinav_baslik(hedef_sinav)}\n"
                f"🏫 <b>Aktarılan Şubeler:</b> {', '.join(aktarilan_subeler)}\n"
                f"👥 <b>Toplam Öğrenci:</b> {toplam_ogr}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Bağlantı Hatası", f"Buluttan veri çekilemedi: {e}")

    # -----------------------------------------------------------------
    # SAYFA 4: E-OKUL AKTARIM (BÜYÜK SINIFLAR İÇİN ASENKRON MOTOR)
    # -----------------------------------------------------------------
    def _olustur_eokul_sayfasi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        kart = QFrame()
        kart.setObjectName("cardEokul")
        kart.setStyleSheet("QFrame#cardEokul { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }")
        kl = QVBoxLayout(kart)
        kl.setContentsMargins(16, 14, 16, 14)
        kl.setSpacing(10)

        satir = QHBoxLayout()
        satir.addWidget(QLabel("<b>Aktarılacak Şube:</b>"))
        self.cmb_eokul_sube = QComboBox()
        self.cmb_eokul_sube.setMinimumWidth(140)
        self.cmb_eokul_sube.setStyleSheet("background-color: #F5F2EB; color: #2B2E35; font-weight: 700; padding: 6px 10px; border-radius: 7px; border: 1px solid #DDD6C7;")
        self.cmb_eokul_sube.currentIndexChanged.connect(self._eokul_akilli_kontrol_guncelle)
        satir.addWidget(self.cmb_eokul_sube)

        satir.addSpacing(12)
        satir.addWidget(QLabel("<b>Tek Puan Sütunu:</b>"))
        self.cmb_eokul_sutun = QComboBox()
        self.cmb_eokul_sutun.addItems(["1. Not Kutusu (1. Yazılı)", "2. Not Kutusu (2. Yazılı)", "3. Not Kutusu (3. Yazılı)", "4. Not Kutusu", "5. Not Kutusu"])
        self.cmb_eokul_sutun.setStyleSheet("background-color: #F5F2EB; color: #2B2E35; font-weight: 700; padding: 6px 10px; border-radius: 7px; border: 1px solid #DDD6C7;")
        satir.addWidget(self.cmb_eokul_sutun)

        satir.addSpacing(12)
        self.chk_eokul_girmedi_g = QCheckBox("Girmeyenlere 'G' yaz")
        self.chk_eokul_girmedi_g.setStyleSheet("font-weight: 600; color: #2B2E35;")
        satir.addWidget(self.chk_eokul_girmedi_g)

        self.chk_eokul_son_not_tek = QCheckBox("Toplam Son Notu tek sütuna aktar (Ek puan dahil)")
        self.chk_eokul_son_not_tek.setStyleSheet("font-weight: 700; color: #74561D;")
        satir.addWidget(self.chk_eokul_son_not_tek)
        satir.addStretch()
        kl.addLayout(satir)

        # Grup C: e-Okul Öncesi Akıllı Kontrol Kartı
        self.lbl_eokul_kontrol = QLabel("🔍 Şube seçildiğinde sınırda kalanlar, eksik notlar ve ani düşüşler burada denetlenir.")
        self.lbl_eokul_kontrol.setWordWrap(True)
        self.lbl_eokul_kontrol.setStyleSheet("background-color: #F5F2EB; color: #2B2E35; border: 1px solid #DDD6C7; border-left: 4px solid #A8833D; border-radius: 8px; padding: 10px 12px; font-size: 11.5px;")
        kl.addWidget(self.lbl_eokul_kontrol)

        btn_satir = QHBoxLayout()
        btn_kopyala = QPushButton("⚡ e-Okul Aktarım Kodunu Üret ve Panoya Kopyala")
        btn_kopyala.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: 800; font-size: 13px; padding: 12px; border-radius: 8px; border: none;")
        btn_kopyala.clicked.connect(self.eokul_kodunu_panoya_kopyala)
        btn_satir.addWidget(btn_kopyala, 3)

        self.btn_eokul_kilitle = QPushButton("🔒 Sınavı Kilitle (e-Okul'a Girildi)")
        self.btn_eokul_kilitle.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1.5px solid #DCC89B; font-weight: 800; font-size: 12px; padding: 12px; border-radius: 8px;")
        self.btn_eokul_kilitle.clicked.connect(self.sinav_kilidini_degistir)
        btn_satir.addWidget(self.btn_eokul_kilitle, 1)
        kl.addLayout(btn_satir)

        layout.addWidget(kart)

        self.txt_eokul_kod_onizleme = QTextEdit()
        self.txt_eokul_kod_onizleme.setReadOnly(True)
        self.txt_eokul_kod_onizleme.setPlaceholderText("e-Okul konsoluna yapıştırılacak güvenli asenkron JavaScript kodu burada görünecektir...")
        self.txt_eokul_kod_onizleme.setStyleSheet("font-family: monospace; font-size: 11px; background-color: #2B2E35; color: #EAE4D7; border: 1px solid #DDD6C7; border-radius: 10px; padding: 10px;")
        layout.addWidget(self.txt_eokul_kod_onizleme)
        return w

    def eokul_sayfasini_tazele(self):
        sinav = self.aktif_sinav()
        onceki = self.cmb_eokul_sube.currentText()
        self.cmb_eokul_sube.blockSignals(True)
        self.cmb_eokul_sube.clear()
        if sinav:
            for s in sinav.get("subeler", []):
                if s in self.sinif_havuzu:
                    self.cmb_eokul_sube.addItem(s)
        idx = self.cmb_eokul_sube.findText(onceki)
        if idx != -1:
            self.cmb_eokul_sube.setCurrentIndex(idx)
        self.cmb_eokul_sube.blockSignals(False)
        if sinav and sinav.get("kilitli"):
            self.btn_eokul_kilitle.setText("🔓 Sınav Kilidini Aç")
        else:
            self.btn_eokul_kilitle.setText("🔒 Sınavı Kilitle (e-Okul'a Girildi)")
        self._eokul_akilli_kontrol_guncelle()

    def _eokul_akilli_kontrol_guncelle(self):
        sinav = self.aktif_sinav()
        sube = self.cmb_eokul_sube.currentText().strip()
        if not sinav or not sube or sube not in self.sinif_havuzu:
            self.lbl_eokul_kontrol.setText("🔍 Aktarım öncesi kontrol için şube seçiniz.")
            return
        self._aktif_tablolari_modele_yaz()
        k = eokul_akilli_kontrol_yap(sinav, sube, self.sinif_havuzu, self.sinavlar, self.aktif_sinav_id)
        satirlar = [
            f"<b>🔍 e-Okul Öncesi Akıllı Kontrol — {html_mod.escape(sube)}</b> "
            f"(Giren: <b>{k['giren_sayisi']}/{k['toplam_ogr']}</b> · Ortalama: <b>{k['ortalama']}</b> · "
            f"Mazeret/Girmedi: <b>{len(k['girmedi'])}</b> · BEP: <b>{k['bep_sayisi']}</b>)"
        ]
        if k["sinirda"]:
            ornek = ", ".join(f"{x['ad_soyad']} ({x['not']}→{x['hedef']})" for x in k["sinirda"][:4])
            ek_s = f" +{len(k['sinirda']) - 4} kişi" if len(k["sinirda"]) > 4 else ""
            satirlar.append(f"🟡 <b>Sınırda Kalan ({len(k['sinirda'])}):</b> {html_mod.escape(ornek)}{ek_s}")
        if k["bos_eksik"]:
            ornek = ", ".join(x["ad_soyad"] for x in k["bos_eksik"][:4])
            satirlar.append(f"🔴 <b>Notu Boş / Eksik ({len(k['bos_eksik'])}):</b> {html_mod.escape(ornek)}")
        if k["ani_dusus"]:
            ornek = ", ".join(f"{x['ad_soyad']} ({x['onceki']}→{x['yeni']})" for x in k["ani_dusus"][:3])
            satirlar.append(f"🟣 <b>Önceki Sınava Göre Ani Düşüş ({len(k['ani_dusus'])}):</b> {html_mod.escape(ornek)}")
        if not k["sinirda"] and not k["bos_eksik"] and not k["ani_dusus"]:
            satirlar.append("🟢 <b>Tüm notlar temiz ve e-Okul aktarımına hazır görünüyor!</b>")
        self.lbl_eokul_kontrol.setText("<br>".join(satirlar))

    def eokul_kodunu_panoya_kopyala(self):
        sinav = self.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        sube = self.cmb_eokul_sube.currentText().strip()
        if not sube or sube not in self.sinif_havuzu:
            QMessageBox.warning(self, "Uyarı", "Aktarılacak geçerli bir şube seçin!")
            return

        self.veritabanini_kaydet(force=True)
        formati = sinav.get("formati", "soru_bazli")
        tek_sutun_zorla = self.chk_eokul_son_not_tek.isChecked()
        etkin_tek_puan = (formati == "tek_puan") or tek_sutun_zorla
        not_map = sinav.get("notlar", {}).get(sube, {})
        ogrenciler = self.sinif_havuzu[sube]
        not_paketi = {}
        girmedi_listesi = []
        hedef_sutun_idx = self.cmb_eokul_sutun.currentIndex() if etkin_tek_puan else 0
        girmedi_g_yaz = self.chk_eokul_girmedi_g.isChecked()

        if not etkin_tek_puan:
            s_sayisi = len(self.sinav_sube_kazanimlarini_al(sinav, sube))
            for o in ogrenciler:
                no = o["no"]
                k = not_map.get(no, {})
                durum = k.get("durum", "Girdi") if isinstance(k, dict) else "Girdi"
                if durum == "Girmedi":
                    girmedi_listesi.append(no)
                    continue
                girildi, _, _, _ = ogrenci_son_notu_hesapla(k, "soru_bazli", s_sayisi)
                if girildi:
                    scores = k.get("scores", []) if isinstance(k, dict) else []
                    temiz = []
                    for i in range(s_sayisi):
                        fv = puan_sayiya(scores[i]) if i < len(scores) else None
                        temiz.append(int(round(fv)) if fv is not None else 0)
                    not_paketi[no] = temiz
        else:
            for o in ogrenciler:
                no = o["no"]
                k = not_map.get(no, {})
                durum = k.get("durum", "Girdi") if isinstance(k, dict) else "Girdi"
                if durum == "Girmedi":
                    girmedi_listesi.append(no)
                    continue
                girildi, _, _, son_not = ogrenci_son_notu_hesapla(k, formati)
                if girildi:
                    not_paketi[no] = [int(son_not)]

        if not not_paketi and not (girmedi_g_yaz and girmedi_listesi):
            QMessageBox.warning(self, "Uyarı", f"<b>{sube}</b> şubesinde aktarılacak girilmiş not bulunamadı!")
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

    function yaprakSatirlariTopla(doc) {
        if (!doc) return;
        try {
            const rows = doc.querySelectorAll("tr");
            rows.forEach(r => {
                if (r.querySelector("table")) return;
                const kutular = Array.from(r.querySelectorAll("input")).filter(inp => {
                    const t = (inp.getAttribute("type") || "text").toLowerCase();
                    const st = inp.ownerDocument.defaultView ? inp.ownerDocument.defaultView.getComputedStyle(inp) : null;
                    const gorunur = !st || (st.display !== "none" && st.visibility !== "hidden");
                    return (t === "text" || t === "number") && !inp.readOnly && !inp.disabled && gorunur;
                });
                if (kutular.length === 0) return;

                const directCells = Array.from(r.children).filter(el => el.tagName === "TD" || el.tagName === "TH");
                const sayisalAdaylar = [];
                for (let idx = 0; idx < Math.min(directCells.length, 5); idx++) {
                    const cell = directCells[idx];
                    if (cell.querySelector("input")) break;
                    const raw = (cell.innerText || cell.textContent || "").trim();
                    if (/^\\d{1,8}$/.test(raw) && raw.length !== 11) sayisalAdaylar.push(raw);
                }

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
            doc.querySelectorAll("iframe, frame").forEach(f => {
                try { yaprakSatirlariTopla(f.contentDocument || (f.contentWindow && f.contentWindow.document)); } catch(e) {}
            });
        } catch(e) {}
    }

    yaprakSatirlariTopla(document);
    if (islenecekIsler.length === 0) {
        alert("⚠️ e-Okul sayfasında eşleşen öğrenci bulunamadı! İlgili şubeyi 'Listele' ile açtığınızdan emin olun.");
        return;
    }

    const banner = document.createElement("div");
    banner.style.cssText = "position:fixed;top:16px;right:16px;z-index:999999;background:#2F333B;color:#F4E6C3;border:2px solid #A8833D;border-radius:10px;padding:12px 18px;font-family:Arial,sans-serif;font-size:13px;font-weight:bold;box-shadow:0 8px 24px rgba(0,0,0,0.35);";
    banner.innerText = "⏳ ARSLANOĞLU e-Okul Aktarımı başlatılıyor...";
    document.body.appendChild(banner);

    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value")?.set;
    const uyut = ms => new Promise(res => setTimeout(res, ms));
    let guncellenenOgrenci = 0;
    let guncellenenKutu = 0;

    function kutuyaYaz(inp, deger) {
        const s = String(deger);
        try {
            if (nativeSetter) nativeSetter.call(inp, s); else inp.value = s;
            inp.setAttribute("value", s);
            ["input", "change", "blur"].forEach(ev => {
                try { inp.dispatchEvent(new Event(ev, { bubbles: true })); } catch(e) {}
            });
        } catch(e) {}
    }

    for (let idx = 0; idx < islenecekIsler.length; idx++) {
        const { key, kutular } = islenecekIsler[idx];
        if (girmediListesi.has(key)) {
            if (girmediGYaz && kutular[baslangicSutun]) {
                kutuyaYaz(kutular[baslangicSutun], "G");
                guncellenenKutu++; guncellenenOgrenci++;
            }
        } else {
            const notlar = notVerileri[key] || [];
            if (tekPuanModu) {
                if (kutular[baslangicSutun] && notlar.length > 0) {
                    kutuyaYaz(kutular[baslangicSutun], notlar[0]);
                    guncellenenKutu++; guncellenenOgrenci++;
                }
            } else {
                let yazildi = false;
                for (let i = 0; i < notlar.length && i < kutular.length; i++) {
                    kutuyaYaz(kutular[i], notlar[i]);
                    guncellenenKutu++; yazildi = true;
                }
                if (yazildi) guncellenenOgrenci++;
            }
        }
        banner.innerText = `⚡ ARSLANOĞLU e-Okul Aktarımı: ${idx + 1} / ${islenecekIsler.length} öğrenci (${guncellenenKutu} kutu)`;
        if ((idx + 1) % 3 === 0) await uyut(20);
    }

    banner.style.background = "#4E8568";
    banner.style.borderColor = "#2D6246";
    banner.style.color = "#FCFBF8";
    banner.innerText = `✅ Tamamlandı: ${guncellenenOgrenci} öğrenci (${guncellenenKutu} kutu)`;
    setTimeout(() => banner.remove(), 6000);

    const eslesmeyenler = [...tumHedefNolar].filter(n => !eslesenNolar.has(n));
    let ozet = `🎉 ARSLANOĞLU e-OKUL AKTARIMI TAMAMLANDI!\\n\\n✅ Aktarılan Öğrenci: ${guncellenenOgrenci}\\n📝 Doldurulan Kutu: ${guncellenenKutu}`;
    if (eslesmeyenler.length > 0) ozet += `\\n\\n⚠️ Bulunamayan ${eslesmeyenler.length} öğrenci no: ${eslesmeyenler.join(", ")}`;
    ozet += "\\n\\nKontrol edip e-Okul'da 'Kaydet' butonuna basınız.";
    alert(ozet);
})();
"""
        js_kodu = (
            js_sablon
            .replace("__NOTLAR_HESI__", json.dumps(not_paketi))
            .replace("__GIRMEDI_HESI__", json.dumps(girmedi_listesi))
            .replace("__GIRMEDI_G__", "true" if girmedi_g_yaz else "false")
            .replace("__SUTUN_IDX__", str(hedef_sutun_idx))
            .replace("__TEK_PUAN__", "true" if etkin_tek_puan else "false")
            .strip()
        )
        self.txt_eokul_kod_onizleme.setPlainText(js_kodu)
        QApplication.clipboard().setText(js_kodu)
        QMessageBox.information(
            self, "Panoya Kopyalandı 🚀",
            f"<b>{self.sinav_baslik(sinav)} — {sube}</b> için aktarım kodu kopyalandı!\n\n"
            f"• Notu Aktarılacak: <b>{len(not_paketi)}</b> öğrenci\n"
            f"• Sınava Girmeyen: <b>{len(girmedi_listesi)}</b> öğrenci"
        )

    # -----------------------------------------------------------------
    # SAYFA 5: RAPORLAR, CANLI KAZANIM ÖNİZLEME & TOPLU ÇIKTI
    # -----------------------------------------------------------------
    def _olustur_raporlar_sayfasi(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # 4 KPI Kartı
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)
        self.kpi_kartlar = {}
        for anahtar, baslik, renk in [
            ("sube", "DAHİL ŞUBE", "#74561D"),
            ("giren", "SINAVA GİREN", "#2D6246"),
            ("ort", "GENEL ORTALAMA", "#34577D"),
            ("format", "SINAV FORMATI", "#6A568C")
        ]:
            k = QFrame()
            k.setStyleSheet("QFrame { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }")
            kl = QVBoxLayout(k)
            kl.setContentsMargins(14, 10, 14, 10)
            l_t = QLabel(baslik)
            l_t.setStyleSheet("color: #686E7A; font-size: 10px; font-weight: 800; letter-spacing: 0.8px; border: none;")
            l_v = QLabel("—")
            l_v.setStyleSheet(f"color: {renk}; font-size: 19px; font-weight: 900; border: none;")
            kl.addWidget(l_t)
            kl.addWidget(l_v)
            kpi_row.addWidget(k)
            self.kpi_kartlar[anahtar] = l_v
        layout.addLayout(kpi_row)

        # Canlı Kazanım / Şube Başarı Önizleme Kartı
        onizleme_kart = QFrame()
        onizleme_kart.setObjectName("cardRaporOnizleme")
        onizleme_kart.setStyleSheet("QFrame#cardRaporOnizleme { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }")
        ok_lay = QVBoxLayout(onizleme_kart)
        ok_lay.setContentsMargins(14, 12, 14, 12)
        ok_lay.setSpacing(8)

        ust_on = QHBoxLayout()
        self.lbl_rapor_onizleme_baslik = QLabel("<b>📈 Canlı Kazanım & Şube Başarı Önizlemesi</b>")
        self.lbl_rapor_onizleme_baslik.setStyleSheet("color: #74561D; font-size: 12.5px; background: transparent;")
        ust_on.addWidget(self.lbl_rapor_onizleme_baslik)
        ust_on.addStretch()

        self.chk_rapor_bep_ayir = QCheckBox("🧩 BEP öğrencilerini ortalamadan ayrı tut")
        self.chk_rapor_bep_ayir.setStyleSheet("font-weight: 700; color: #2D6246; font-size: 11px; background: transparent;")
        self.chk_rapor_bep_ayir.stateChanged.connect(self.rapor_ozetini_tazele)
        ust_on.addWidget(self.chk_rapor_bep_ayir)

        lbl_renk = QLabel("<span style='color:#2D6246; font-weight:700;'>● ≥%70</span>  <span style='color:#74561D; font-weight:700;'>● %50–69</span>  <span style='color:#8F3D3D; font-weight:700;'>● &lt;%50</span>")
        lbl_renk.setStyleSheet("font-size: 10.5px; background: transparent;")
        ust_on.addWidget(lbl_renk)
        ok_lay.addLayout(ust_on)

        self.tablo_rapor_onizleme = QTableWidget(0, 5)
        self.tablo_rapor_onizleme.setHorizontalHeaderLabels(["Şube", "Soru / Kalem", "Puan", "Ölçülen MEB Kazanımı", "Başarı (%)"])
        self.tablo_rapor_onizleme.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tablo_rapor_onizleme.setColumnWidth(0, 90)
        self.tablo_rapor_onizleme.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tablo_rapor_onizleme.setColumnWidth(1, 95)
        self.tablo_rapor_onizleme.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.tablo_rapor_onizleme.setColumnWidth(2, 65)
        self.tablo_rapor_onizleme.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tablo_rapor_onizleme.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.tablo_rapor_onizleme.setColumnWidth(4, 110)
        self.tablo_rapor_onizleme.verticalHeader().setVisible(False)
        self.tablo_rapor_onizleme.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        ok_lay.addWidget(self.tablo_rapor_onizleme)
        layout.addWidget(onizleme_kart, 1)

        # Çıktı Butonları Kartı
        kart = QFrame()
        kart.setObjectName("cardRapor")
        kart.setStyleSheet("QFrame#cardRapor { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 10px; }")
        rk = QVBoxLayout(kart)
        rk.setContentsMargins(16, 14, 16, 14)
        rk.setSpacing(10)

        aciklama = QLabel(
            "<b>📦 Resmî MEB PDF & İmzalı Excel Çıktı Merkezi:</b> "
            "Her sınavın kendi kazanım tablosu, şube başarı analizleri ve Öğretmen/Okul Müdürü imza bloklarıyla masaüstüne ayrı klasörlerde kaydedilir."
        )
        aciklama.setStyleSheet("color: #5C626E; font-size: 12px;")
        aciklama.setWordWrap(True)
        rk.addWidget(aciklama)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_kaydet = QPushButton("📦 Aktif Sınav (Grafikli PDF + Zümre + Mazeret + Excel)")
        btn_kaydet.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: 800; font-size: 12.5px; padding: 12px 14px; border-radius: 9px; border: none;")
        btn_kaydet.clicked.connect(self.toplu_raporlari_masaustune_kaydet)
        btn_row.addWidget(btn_kaydet, 3)

        btn_tum_sinavlar = QPushButton("📚 Tüm Sınavları Toplu Raporla")
        btn_tum_sinavlar.setStyleSheet("background-color: #2F333B; color: #F4E6C3; font-weight: 800; font-size: 12.5px; padding: 12px 14px; border-radius: 9px; border: none;")
        btn_tum_sinavlar.clicked.connect(self.tum_sinavlari_toplu_raporla)
        btn_row.addWidget(btn_tum_sinavlar, 2)
        rk.addLayout(btn_row)

        btn_row2 = QHBoxLayout()
        btn_row2.setSpacing(8)

        btn_karne = QPushButton("🎓 Öğrenci Bireysel Karneleri (PDF)")
        btn_karne.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1px solid #DCC89B; font-weight: 800; font-size: 11.5px; padding: 9px 12px; border-radius: 8px;")
        btn_karne.clicked.connect(self.ogrenci_karneleri_uret)
        btn_row2.addWidget(btn_karne)

        btn_karsilastir = QPushButton("📈 2 Sınav Gelişim Karşılaştır (PDF)")
        btn_karsilastir.setStyleSheet("background-color: #E6EEF6; color: #34577D; border: 1px solid #BFD2E6; font-weight: 800; font-size: 11.5px; padding: 9px 12px; border-radius: 8px;")
        btn_karsilastir.clicked.connect(self.iki_sinav_karsilastir)
        btn_row2.addWidget(btn_karsilastir)

        btn_idare = QPushButton("📤 İdareye Özet Gönder (OYSS Tablosu)")
        btn_idare.setStyleSheet("background-color: #EFEBF5; color: #5C4B7A; border: 1px solid #D3C8E6; font-weight: 800; font-size: 11.5px; padding: 9px 12px; border-radius: 8px;")
        btn_idare.clicked.connect(self.idareye_ozet_gonder)
        btn_row2.addWidget(btn_idare)

        rk.addLayout(btn_row2)

        btn_row3 = QHBoxLayout()
        btn_row3.setSpacing(8)
        btn_veli = QPushButton("💬 Veli Bilgilendirme Mesajları (WhatsApp / SMS)")
        btn_veli.setStyleSheet("background-color: #E5F0EA; color: #2D6246; border: 1px solid #B9D4C5; font-weight: 800; font-size: 11.5px; padding: 9px 12px; border-radius: 8px;")
        btn_veli.clicked.connect(self.veli_mesajlari_ac)
        btn_row3.addWidget(btn_veli)

        btn_arsiv = QPushButton("🗂️ Tam İdare && Müfettiş Arşiv Klasörü Oluştur (PDF + Word + Analiz)")
        btn_arsiv.setStyleSheet("background-color: #F3EAD6; color: #74561D; border: 1.5px solid #DCC89B; font-weight: 800; font-size: 11.5px; padding: 9px 12px; border-radius: 8px;")
        btn_arsiv.clicked.connect(self.tam_idare_arsivi_olustur)
        btn_row3.addWidget(btn_arsiv)
        rk.addLayout(btn_row3)

        layout.addWidget(kart)
        return w

    def veli_mesajlari_ac(self):
        sinav = self.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        subeler = [s for s in sinav.get("subeler", []) if s in self.sinif_havuzu]
        if not subeler:
            QMessageBox.warning(self, "Uyarı", "Bu sınava dahil şube bulunmuyor!")
            return
        self.veritabanini_kaydet(force=True)
        if len(subeler) == 1:
            sube = subeler[0]
        else:
            sube, ok = QInputDialog.getItem(self, "Şube Seçin", "Hangi şube için veli mesajı hazırlansın?", subeler, 0, False)
            if not ok:
                return
        ac_veli_mesaj_penceresi(
            self, self.kurum, sinav, sube,
            self.sinif_havuzu[sube],
            self.sinav_sube_kazanimlarini_al(sinav, sube),
        )

    def tam_idare_arsivi_olustur(self):
        sinav = self.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        self.veritabanini_kaydet(force=True)
        detay = self.sayfa_studyo._soru_detaylarini_senkronla(sinav)
        klasor_ad = f"Tam_Idare_Arsivi_{dosya_adi_temizle(self.sinav_baslik(sinav))}"
        hedef = os.path.join(os.path.expanduser("~/Desktop"), klasor_ad)
        try:
            uretilen = tam_idare_arsivi_uret(
                self.kurum, sinav, detay, self.sinif_havuzu,
                self.sinav_sube_kazanimlarini_al, hedef,
                bep_haric=self.chk_rapor_bep_ayir.isChecked(),
            )
            QMessageBox.information(
                self, "Tam İdare & Müfettiş Arşivi Hazır 🗂️",
                f"Toplam <b>{len(uretilen)}</b> resmî belge tek düzenli arşiv klasöründe toplandı:\n\n"
                f"📁 <b>{klasor_ad}</b>\n"
                "• <b>01_Sinav_Evraklari_PDF/</b> (Soru, Cevap, Rubrik, Müdür Onay)\n"
                "• <b>02_Sinav_Evraklari_Word/</b> (4 düzenlenebilir .docx)\n"
                "• <b>03_Analiz_ve_Tutanaklar/</b> (MEB Grafikli Analiz, Karneler, Zümre, Mazeret)"
            )
            try:
                if platform.system() == "Darwin":
                    subprocess.run(["open", hedef])
                elif platform.system() == "Windows":
                    os.startfile(hedef)
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Arşiv oluşturulamadı: {e}")

    def rapor_ozetini_tazele(self):
        sinav = self.aktif_sinav()
        self.tablo_rapor_onizleme.setRowCount(0)
        if not sinav:
            for v in self.kpi_kartlar.values():
                v.setText("—")
            self.lbl_rapor_onizleme_baslik.setText("<b>📈 Canlı Kazanım & Şube Başarı Önizlemesi</b>")
            return

        subeler = [s for s in sinav.get("subeler", []) if s in self.sinif_havuzu]
        formati = sinav.get("formati", "soru_bazli")
        notlar = sinav.get("notlar", {})
        toplam_ogr = 0
        giren = 0
        puan_toplam = 0
        onizleme_satirlari = []

        bep_ayir = hasattr(self, "chk_rapor_bep_ayir") and self.chk_rapor_bep_ayir.isChecked()
        for s in subeler:
            ogr_list = [o for o in self.sinif_havuzu[s] if not (bep_ayir and o.get("bep"))]
            toplam_ogr += len(ogr_list)
            s_not = notlar.get(s, {})
            sube_giren = 0
            sube_puan_top = 0.0

            if formati == "soru_bazli":
                s_kaz = self.sinav_sube_kazanimlarini_al(sinav, s)
                soru_top = [0.0] * len(s_kaz)
                for o in ogr_list:
                    k = s_not.get(o["no"], {})
                    girildi, _, _, son_not = ogrenci_son_notu_hesapla(k, "soru_bazli", len(s_kaz))
                    if not girildi:
                        continue
                    sube_giren += 1
                    giren += 1
                    puan_toplam += son_not
                    sc = k.get("scores", [])
                    for idx_s in range(len(s_kaz)):
                        fv = puan_sayiya(sc[idx_s]) if idx_s < len(sc) else None
                        if fv is not None:
                            soru_top[idx_s] += fv
                for idx_s, kaz in enumerate(s_kaz):
                    yuzde = (soru_top[idx_s] / (sube_giren * kaz["puan"]) * 100) if sube_giren > 0 and kaz["puan"] > 0 else 0.0
                    onizleme_satirlari.append((s, f"Soru {kaz['soru_no']}", str(kaz["puan"]), str(kaz["kazanim"]), yuzde))
            else:
                for o in ogr_list:
                    k = s_not.get(o["no"], {})
                    girildi, _, _, son_not = ogrenci_son_notu_hesapla(k, "tek_puan")
                    if girildi:
                        sube_giren += 1
                        sube_puan_top += son_not
                        giren += 1
                        puan_toplam += son_not
                s_ort = (sube_puan_top / sube_giren) if sube_giren > 0 else 0.0
                onizleme_satirlari.append((s, "Genel Not", "100", f"Tek Puanlı Sınav ({sube_giren}/{len(ogr_list)} öğrenci girdi)", s_ort))

        ort = (puan_toplam / giren) if giren > 0 else 0.0
        self.kpi_kartlar["sube"].setText(str(len(subeler)))
        self.kpi_kartlar["giren"].setText(f"{giren} / {toplam_ogr}")
        self.kpi_kartlar["ort"].setText(f"{ort:.1f}")
        self.kpi_kartlar["format"].setText("Tek Puan" if formati == "tek_puan" else "Soru Bazlı")
        self.lbl_rapor_onizleme_baslik.setText(f"<b>📈 Canlı Önizleme — {html_mod.escape(self.sinav_baslik(sinav))}</b>")

        self.tablo_rapor_onizleme.setRowCount(len(onizleme_satirlari))
        kalin = QFont(); kalin.setBold(True)
        for r, (sube_s, soru_s, puan_s, kaz_s, yuzde) in enumerate(onizleme_satirlari):
            it0 = QTableWidgetItem(sube_s); it0.setTextAlignment(Qt.AlignmentFlag.AlignCenter); it0.setFont(kalin); it0.setForeground(QColor("#74561D"))
            it1 = QTableWidgetItem(soru_s); it1.setTextAlignment(Qt.AlignmentFlag.AlignCenter); it1.setFont(kalin)
            it2 = QTableWidgetItem(puan_s); it2.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            it3 = QTableWidgetItem(kaz_s)
            it4 = QTableWidgetItem(f"%{yuzde:.1f}" if formati == "soru_bazli" else f"{yuzde:.1f}p")
            it4.setTextAlignment(Qt.AlignmentFlag.AlignCenter); it4.setFont(kalin)
            if yuzde >= 70:
                it4.setBackground(QColor("#E5F0EA")); it4.setForeground(QColor("#2D6246"))
            elif yuzde >= 50:
                it4.setBackground(QColor("#F3EAD6")); it4.setForeground(QColor("#74561D"))
            else:
                it4.setBackground(QColor("#F5E6E6")); it4.setForeground(QColor("#8F3D3D"))
            for c_i, it in enumerate([it0, it1, it2, it3, it4]):
                self.tablo_rapor_onizleme.setItem(r, c_i, it)

    def _tek_sinav_rapor_uret(self, sinav, hedef_klasor):
        subeler = [s for s in sinav.get("subeler", []) if s in self.sinif_havuzu]
        if not subeler:
            return False

        os.makedirs(hedef_klasor, exist_ok=True)
        formati = sinav.get("formati", "soru_bazli")
        notlar_map = sinav.get("notlar", {})
        okul_ad = self.kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ"
        ogrt_ad = self.kurum.get("ogretmen") or self.kullanici_adi
        mudur_ad = self.kurum.get("mudur") or ""
        ders_ad = sinav.get("ders", "Ders")
        sinav_ad = sinav.get("sinav_adi", "Sınav")

        excel_yolu = os.path.join(hedef_klasor, "Sinav_Analiz_Genel.xlsx")
        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        header_fill = PatternFill(start_color="2F333B", end_color="2F333B", fill_type="solid")
        header_font = XlsFont(name="Calibri", size=11, bold=True, color="F4E6C3")
        title_font = XlsFont(name="Calibri", size=13, bold=True, color="2B2E35")
        subtitle_font = XlsFont(name="Calibri", size=11, bold=True, color="5C626E")
        center_align = Alignment(horizontal="center", vertical="center")
        left_align = Alignment(horizontal="left", vertical="center")
        thin_border = Border(
            left=Side(style="thin", color="DDD6C7"), right=Side(style="thin", color="DDD6C7"),
            top=Side(style="thin", color="DDD6C7"), bottom=Side(style="thin", color="DDD6C7")
        )

        if formati == "soru_bazli":
            ws_k = wb.create_sheet(title="Kazanim_Listesi")
            ws_k.append(["Şube", "Soru No", "Soru Puanı", "İlgili MEB Kazanımı"])
            for h in ws_k[1]:
                h.fill = header_fill; h.font = header_font; h.alignment = center_align
            for s_adi in subeler:
                for k in self.sinav_sube_kazanimlarini_al(sinav, s_adi):
                    ws_k.append([s_adi, f"Soru {k['soru_no']}", k["puan"], k["kazanim"]])
            for r_i in range(1, ws_k.max_row + 1):
                for cell in ws_k[r_i]:
                    cell.border = thin_border
                    if r_i > 1:
                        cell.alignment = left_align if cell.column == 4 else center_align
            ws_k.column_dimensions["A"].width = 14
            ws_k.column_dimensions["B"].width = 14
            ws_k.column_dimensions["C"].width = 14
            ws_k.column_dimensions["D"].width = 62

        for sube_adi in subeler:
            ogrenciler = self.sinif_havuzu[sube_adi]
            s_not = notlar_map.get(sube_adi, {})
            ws = wb.create_sheet(title=sube_adi[:30])
            ws.cell(row=1, column=1, value=okul_ad.upper()).font = title_font
            ws.cell(row=2, column=1, value=f"{ders_ad.upper()} — {sinav_ad.upper()}").font = subtitle_font
            ws.cell(row=3, column=1, value=f"ŞUBE: {sube_adi} ({'TEK PUANLI' if formati == 'tek_puan' else 'SORU BAZLI'})").font = subtitle_font

            if formati == "soru_bazli":
                s_kaz = self.sinav_sube_kazanimlarini_al(sinav, sube_adi)
                headers = ["Öğrenci No", "Adı Soyadı", "Durum"] + [f"S{k['soru_no']} ({k['puan']}p)" for k in s_kaz] + ["Ek (+/-)", "SON NOT"]
            else:
                s_kaz = []
                headers = ["Öğrenci No", "Adı Soyadı", "Durum", "SINAV NOTU (100)"]

            ws.append([])
            ws.append(headers)
            for h in ws[5]:
                h.fill = header_fill; h.font = header_font; h.alignment = center_align

            giren = 0
            soru_toplamlari = [0.0] * len(s_kaz)
            not_toplami = 0.0

            for o in ogrenciler:
                kayit = s_not.get(o["no"], {})
                durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"
                ad_xl = o["ad_soyad"] + (" [BEP]" if o.get("bep") else "")
                row_vals = [o["no"], ad_xl, durum]
                girildi, ham, ek_v, son_not = ogrenci_son_notu_hesapla(kayit, formati, len(s_kaz) if formati == "soru_bazli" else None)
                if formati == "soru_bazli":
                    scores = kayit.get("scores", []) if isinstance(kayit, dict) else []
                    for idx_s in range(len(s_kaz)):
                        fv = puan_sayiya(scores[idx_s]) if idx_s < len(scores) else None
                        if durum == "Girdi" and fv is not None:
                            row_vals.append(int(fv) if abs(fv - round(fv)) < 1e-6 else fv)
                            soru_toplamlari[idx_s] += fv
                        else:
                            row_vals.append("")
                    if girildi:
                        row_vals.append(ek_v if abs(ek_v) > 1e-6 else "")
                        row_vals.append(son_not)
                        not_toplami += son_not
                        giren += 1
                    else:
                        row_vals.extend(["", ""])
                else:
                    if girildi:
                        row_vals.append(son_not)
                        not_toplami += son_not
                        giren += 1
                    else:
                        row_vals.append("")
                ws.append(row_vals)

            if formati == "soru_bazli":
                toplam_maks = sum(k["puan"] for k in s_kaz) or 100
                yuzde_row = ["---", "BAŞARI YÜZDESİ (%)", ""]
                for idx_s, k in enumerate(s_kaz):
                    y = (soru_toplamlari[idx_s] / (giren * k["puan"]) * 100) if giren > 0 and k["puan"] > 0 else 0.0
                    yuzde_row.append(f"%{y:.1f}")
                yuzde_row.append("")
                ort_s = (not_toplami / giren) if giren > 0 else 0.0
                yuzde_row.append(round(ort_s, 1))
                ws.append(yuzde_row)
            else:
                ort = (not_toplami / giren) if giren > 0 else 0.0
                ws.append(["---", "SINIF ORTALAMASI", "", round(ort, 1)])

            for r_idx in range(5, ws.max_row + 1):
                for cell in ws[r_idx]:
                    cell.border = thin_border
                    cell.alignment = left_align if cell.column == 2 else center_align

            # Excel Alt İmza Blokları ve Otomatik Sütun Genişlikleri
            imza_satir = ws.max_row + 3
            ws.cell(row=imza_satir, column=2, value=ogrt_ad).font = XlsFont(name="Calibri", size=11, bold=True)
            ws.cell(row=imza_satir + 1, column=2, value="Ders Öğretmeni").font = XlsFont(name="Calibri", size=10, italic=True)
            ws.cell(row=imza_satir + 3, column=2, value="İmza").font = XlsFont(name="Calibri", size=10, color="686E7A")

            sag_kol = max(len(headers), 4)
            ws.cell(row=imza_satir, column=sag_kol, value=mudur_ad).font = XlsFont(name="Calibri", size=11, bold=True)
            ws.cell(row=imza_satir + 1, column=sag_kol, value="Okul Müdürü").font = XlsFont(name="Calibri", size=10, italic=True)
            ws.cell(row=imza_satir + 3, column=sag_kol, value="Uygundur / İmza").font = XlsFont(name="Calibri", size=10, color="686E7A")

            ws.column_dimensions["A"].width = 14
            ws.column_dimensions["B"].width = 28
            ws.column_dimensions["C"].width = 12
            for col_c in range(4, len(headers) + 1):
                ws.column_dimensions[openpyxl.utils.get_column_letter(col_c)].width = 14

            # Grafikli Resmî MEB Analiz PDF (Histogram + Kazanım Çubuk Grafiği)
            pdf_yolu = os.path.join(hedef_klasor, f"{sube_adi}_Grafikli_Resmi_Analiz.pdf")
            grafikli_sube_pdf_uret(self.kurum, sinav, sube_adi, ogrenciler, s_kaz, pdf_yolu)

        # Zümre Değerlendirme & Telafi Tutanağı + Mazeret Sınavı Listesi PDF'leri
        zumre_yol = os.path.join(hedef_klasor, "Zumre_Degerlendirme_ve_Telafi_Tutanagi.pdf")
        zumre_telafi_tutanagi_pdf_uret(self.kurum, sinav, self.sinif_havuzu, self.sinav_sube_kazanimlarini_al, zumre_yol)

        mazeret_yol = os.path.join(hedef_klasor, "Mazeret_Sinavi_Listesi_ve_Imza_Tutanagi.pdf")
        mazeret_sinavi_listesi_pdf_uret(self.kurum, sinav, self.sinif_havuzu, mazeret_yol)

        wb.save(excel_yolu)
        return True

    def ogrenci_karneleri_uret(self):
        sinav = self.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        subeler = [s for s in sinav.get("subeler", []) if s in self.sinif_havuzu]
        if not subeler:
            QMessageBox.warning(self, "Uyarı", "Bu sınava dahil şube bulunmuyor!")
            return
        self.veritabanini_kaydet(force=True)
        klasor_ad = f"Ogrenci_Karneleri_{dosya_adi_temizle(self.sinav_baslik(sinav))}"
        hedef = os.path.join(os.path.expanduser("~/Desktop"), klasor_ad)
        os.makedirs(hedef, exist_ok=True)
        toplam = 0
        for s in subeler:
            kaz = self.sinav_sube_kazanimlarini_al(sinav, s) if sinav.get("formati") == "soru_bazli" else []
            yol = os.path.join(hedef, f"{s}_Ogrenci_Karneleri.pdf")
            toplam += ogrenci_bireysel_karneleri_pdf_uret(self.kurum, sinav, s, self.sinif_havuzu[s], kaz, yol)
        QMessageBox.information(self, "Karneler Hazır 🎓", f"Toplam <b>{toplam}</b> sayfalık bireysel öğrenci karnesi kaydedildi:\n\n📁 <b>{klasor_ad}</b>")
        if platform.system() == "Darwin":
            subprocess.run(["open", hedef])
        elif platform.system() == "Windows":
            os.startfile(hedef)

    def iki_sinav_karsilastir(self):
        if len(self.sinavlar) < 2:
            QMessageBox.warning(self, "Uyarı", "Gelişim karşılaştırması için en az 2 sınav oluşturmuş olmalısınız!")
            return
        sinav_adlari = [self.sinav_baslik(s) for s in self.sinavlar.values()]
        sinav_idleri = list(self.sinavlar.keys())
        sec1, ok1 = QInputDialog.getItem(self, "1. Sınavı Seç", "Karşılaştırılacak 1. (Önceki) Sınav:", sinav_adlari, 0, False)
        if not ok1:
            return
        sec2, ok2 = QInputDialog.getItem(self, "2. Sınavı Seç", "Karşılaştırılacak 2. (Sonraki) Sınav:", sinav_adlari, min(1, len(sinav_adlari) - 1), False)
        if not ok2:
            return
        s1 = self.sinavlar[sinav_idleri[sinav_adlari.index(sec1)]]
        s2 = self.sinavlar[sinav_idleri[sinav_adlari.index(sec2)]]
        yol = os.path.join(os.path.expanduser("~/Desktop"), f"Sinav_Gelisim_Karsilastirma_{self.raw_kullanici}.pdf")
        sayi = sinav_gelisim_karsilastirma_pdf_uret(self.kurum, s1, s2, self.sinif_havuzu, self.sinav_sube_kazanimlarini_al, yol)
        QMessageBox.information(self, "Karşılaştırma Hazır 📈", f"<b>{sayi}</b> ortak şube için gelişim karşılaştırma PDF'si masaüstüne kaydedildi!")

    def idareye_ozet_gonder(self):
        sinav = self.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturun!")
            return
        ayarlar = gizli_ayarlari_yukle(self.raw_kullanici)
        if not ayarlar.get("apps_script_url"):
            QMessageBox.information(
                self, "Apps Script Adresi Gerekli 📊",
                "Okul idaresinin OYSS Google Tablosuna canlı özet göndermek için önce proje klasöründeki "
                "<code>apps_script_idare.gs</code> kodunu Google Tablonuza ekleyin ve çıkan Web App URL'sini Ayarlar'a yapıştırın."
            )
            ac_ayarlar_penceresi(self, self.raw_kullanici)
            return
        self.veritabanini_kaydet(force=True)
        try:
            sonuc = idare_ozet_gonder(ayarlar["apps_script_url"], self.raw_kullanici, self.kullanici_adi, self.kurum, sinav, self.sinif_havuzu)
            QMessageBox.information(self, "İdareye İletildi ✅", f"<b>{sonuc['gonderilen_sube']}</b> şubenin sınav özeti OYSS İdare Takip Tablosuna gönderildi!")
        except Exception as e:
            QMessageBox.critical(self, "Gönderim Hatası", f"İdare tablosuna ulaşılamadı:\n{e}")

    def toplu_raporlari_masaustune_kaydet(self):
        sinav = self.aktif_sinav()
        if not sinav:
            QMessageBox.warning(self, "Uyarı", "Önce bir sınav oluşturmalısınız!")
            return
        self.veritabanini_kaydet(force=True)
        masaustu = os.path.expanduser("~/Desktop")
        temiz_ad = re.sub(r'[^A-Za-z0-9ÇĞİÖŞÜçğıöşü_\- ]', '', self.sinav_baslik(sinav)).replace(" ", "_")
        klasor_adi = f"Sinav_Raporlari_{temiz_ad}"
        hedef_klasor = os.path.join(masaustu, klasor_adi)

        try:
            ok = self._tek_sinav_rapor_uret(sinav, hedef_klasor)
            if not ok:
                QMessageBox.warning(self, "Uyarı", "Bu sınava dahil edilmiş şube bulunmuyor!")
                return
            QMessageBox.information(self, "Kayıt Başarılı 🎉", f"Aktif sınav raporları masaüstüne kaydedildi:\n\n📁 <b>{klasor_adi}</b>")
            if platform.system() == "Darwin":
                subprocess.run(["open", hedef_klasor])
            elif platform.system() == "Windows":
                os.startfile(hedef_klasor)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Rapor kaydedilirken hata oluştu: {e}")

    def tum_sinavlari_toplu_raporla(self):
        if not self.sinavlar:
            QMessageBox.warning(self, "Uyarı", "Raporlanacak hiç sınav bulunmuyor!")
            return
        self.veritabanini_kaydet(force=True)
        masaustu = os.path.expanduser("~/Desktop")
        ana_klasor_adi = f"Arslanoglu_Tum_Raporlar_{self.raw_kullanici}"
        ana_klasor = os.path.join(masaustu, ana_klasor_adi)
        os.makedirs(ana_klasor, exist_ok=True)

        uretilen = 0
        try:
            for sid, s_obj in self.sinavlar.items():
                temiz = re.sub(r'[^A-Za-z0-9ÇĞİÖŞÜçğıöşü_\- ]', '', self.sinav_baslik(s_obj)).replace(" ", "_")
                alt_klasor = os.path.join(ana_klasor, f"{temiz}_{sid[-4:]}")
                if self._tek_sinav_rapor_uret(s_obj, alt_klasor):
                    uretilen += 1
            if uretilen == 0:
                QMessageBox.warning(self, "Uyarı", "Şube eklenmiş hiçbir sınav bulunamadı!")
                return
            QMessageBox.information(
                self, "Toplu Arşiv Hazır 🎉",
                f"Toplam <b>{uretilen}</b> sınavın Excel + Resmî PDF raporları ayrı alt klasörlerde oluşturuldu:\n\n📁 <b>{ana_klasor_adi}</b>"
            )
            if platform.system() == "Darwin":
                subprocess.run(["open", ana_klasor])
            elif platform.system() == "Windows":
                os.startfile(ana_klasor)
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Toplu raporlama hatası: {e}")

    # -----------------------------------------------------------------
    # E-OKUL'DAN ŞUBE ÇEKME SİHİRBAZI (SINIF HAVUZUNA EKLER)
    # -----------------------------------------------------------------
    def ac_akilli_ekleme_sihirbazi(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("e-Okul'dan Şube Çekme Masası")
        dialog.setGeometry(120, 80, 920, 640)
        dialog.setStyleSheet("QDialog { background-color: #F5F2EB; } QLabel { color: #2B2E35; }")
        dl = QVBoxLayout(dialog)

        ust = QHBoxLayout()
        ust.addWidget(QLabel("<b>Algılanan Şube Adı:</b>"))
        txt_sube = QLineEdit("9-A")
        txt_sube.setFixedWidth(120)
        txt_sube.setStyleSheet("background-color: #FCFBF8; color: #74561D; font-weight: bold; font-size: 14px; border: 1.5px solid #DCC89B; border-radius: 7px; padding: 5px;")
        ust.addWidget(txt_sube)

        btn_test = QPushButton("🧪 Örnek Sınıf Yükle")
        btn_test.setStyleSheet("background-color: #ECE7DD; color: #5C626E; border: 1px solid #DDD6C7; padding: 6px 10px; border-radius: 6px; font-weight: bold;")
        ust.addWidget(btn_test)
        ust.addStretch()
        dl.addLayout(ust)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        sol_w = QWidget(); sol_l = QVBoxLayout(sol_w); sol_l.setContentsMargins(0, 0, 0, 0)
        sol_l.addWidget(QLabel("<b>1. e-Okul'dan kopyaladığınız listeyi yapıştırın:</b>"))
        txt_ham = QTextEdit()
        txt_ham.setStyleSheet("background-color: #FCFBF8; color: #2B2E35; border: 1.5px solid #DDD6C7; border-radius: 8px; padding: 8px;")
        sol_l.addWidget(txt_ham)
        splitter.addWidget(sol_w)

        sag_w = QWidget(); sag_l = QVBoxLayout(sag_w); sag_l.setContentsMargins(0, 0, 0, 0)
        lbl_tespit = QLabel("<b>2. Algılanan Öğrenciler (0 Kişi):</b>")
        tablo_on = QTableWidget(0, 2)
        tablo_on.setHorizontalHeaderLabels(["Öğrenci No", "Adı Soyadı"])
        tablo_on.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tablo_on.setStyleSheet("QTableWidget { background-color: #FCFBF8; border: 1px solid #DDD6C7; border-radius: 8px; } QHeaderView::section { background-color: #ECE7DD; color: #4A4E57; font-weight: bold; padding: 6px; }")
        sag_l.addWidget(lbl_tespit)
        sag_l.addWidget(tablo_on)
        splitter.addWidget(sag_w)
        splitter.setSizes([430, 470])
        dl.addWidget(splitter)

        gecici = []
        YASAKLILAR = {
            "NO", "SIRA", "TC", "T.C.", "T.C", "KİMLİK", "ADI", "SOYADI",
            "DERS", "SINIF", "ŞUBE", "SINAV", "NOT", "NOTU", "OKUL",
            "ÖĞRENCİ", "YAZILI", "KAYDET", "DURUM", "CİNSİYET", "K", "E",
            "ERKEK", "KIZ", "AKTİF", "PASİF"
        }

        def cozumle():
            nonlocal gecici
            ham = txt_ham.toPlainText().strip()
            if not ham:
                tablo_on.setRowCount(0); gecici = []; return
            sube_e = re.search(r'(\d{1,2})\s*\.?\s*Sınıf\s*[/\\\-]?\s*([A-Za-zÇĞİÖŞÜ])\s*(?:Şubesi|Şube)?', ham, re.IGNORECASE)
            if not sube_e:
                sube_e = re.search(r'\b([1-9]|1[0-2])\s*[/\\\-]\s*([A-Za-zÇĞİÖŞÜ])\b', ham)
            if sube_e:
                txt_sube.setText(f"{sube_e.group(1)}-{sube_e.group(2).upper()}")

            ogrenciler = []
            satirlar = [s.strip().replace("\u00a0", " ") for s in ham.splitlines() if s.strip()]
            for sat in satirlar:
                if any(b in sat.upper() for b in ["ÖĞRENCİ NO", "OKUL NO", "ADI SOYADI", "T.C. KİMLİK"]):
                    continue
                parcalar = [p.strip() for p in sat.split("\t") if p.strip()] if "\t" in sat else [p.strip() for p in re.split(r'[\t;,]+|\s{2,}', sat) if p.strip()]
                if len(parcalar) == 1:
                    parcalar = sat.split()
                first_name_idx = next((idx for idx, p in enumerate(parcalar) if len(p) >= 2 and not re.search(r'\d', p) and p.upper() not in YASAKLILAR), None)
                if first_name_idx is not None:
                    nums = [p for p in parcalar[:first_name_idx] if re.fullmatch(r'\d{1,8}', p) and len(p) != 11]
                    names = [p for p in parcalar[first_name_idx:] if len(p) >= 2 and not re.search(r'\d', p) and p.upper() not in YASAKLILAR]
                    if nums and names:
                        st_no = nums[1] if len(nums) >= 2 else nums[0]
                        if not any(o["no"] == st_no for o in ogrenciler):
                            ogrenciler.append({"no": st_no, "ad_soyad": " ".join(names)})

            gecici = ogrenciler
            tablo_on.setRowCount(len(ogrenciler))
            f_k = QFont(); f_k.setBold(True)
            for r, o in enumerate(ogrenciler):
                i_no = QTableWidgetItem(o["no"]); i_no.setTextAlignment(Qt.AlignmentFlag.AlignCenter); i_no.setForeground(QColor("#74561D")); i_no.setFont(f_k)
                i_ad = QTableWidgetItem(o["ad_soyad"]); i_ad.setForeground(QColor("#2B2E35")); i_ad.setFont(f_k)
                tablo_on.setItem(r, 0, i_no); tablo_on.setItem(r, 1, i_ad)
            lbl_tespit.setText(f"<b>2. Algılanan Öğrenciler: <span style='color:#2D6246;'>{len(ogrenciler)} Kişi Hazır</span></b>")

        txt_ham.textChanged.connect(cozumle)
        btn_test.clicked.connect(lambda: txt_ham.setPlainText("9-A Sınıfı\n1\t101\tAli Yılmaz\n2\t102\tAyşe Kaya\n3\t103\tMehmet Demir\n4\t104\tZeynep Çelik\n5\t105\tBurak Şahin"))

        btn_ok = QPushButton("✅ Bu Şubeyi Sınıf Havuzuna Ekle")
        btn_ok.setStyleSheet("background-color: #4E8568; color: #FCFBF8; font-weight: bold; padding: 11px; border-radius: 8px; border: none;")

        def ekle():
            sube = txt_sube.text().strip().upper()
            if not sube or not gecici:
                QMessageBox.warning(dialog, "Uyarı", "Şube adı ve öğrenci listesi boş olamaz!")
                return
            if sube in self.sinif_havuzu:
                cevap = QMessageBox.question(dialog, "Üzerine Yaz", f"<b>{sube}</b> zaten havuzda var. Öğrenci listesi güncellensin mi?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if cevap != QMessageBox.StandardButton.Yes:
                    return
            self.sinif_havuzu[sube] = gecici
            aktif = self.aktif_sinav()
            if aktif and sube not in aktif.get("subeler", []):
                aktif["subeler"].append(sube)
            self.veritabanini_kaydet(force=True)
            self.tum_gorunumu_tazele()
            QMessageBox.information(self, "Eklendi 🎉", f"<b>{sube}</b> ({len(gecici)} öğrenci) sınıf havuzunuza eklendi!")
            dialog.accept()

        btn_ok.clicked.connect(ekle)
        dl.addWidget(btn_ok)
        if QApplication.clipboard().text():
            txt_ham.setPlainText(QApplication.clipboard().text())
        dialog.exec()


# =====================================================================
# BAŞLATICI (KULLANICI DEĞİŞTİRME DÖNGÜSÜ DESTEKLİ)
# =====================================================================
if __name__ == "__main__":
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    otomatik_doldur = True
    while True:
        giris = GirisPenceresi(otomatik_doldur=otomatik_doldur)
        if giris.exec() != QDialog.DialogCode.Accepted:
            sys.exit(0)

        pencere = OrtakSinavUygulamasi(
            kullanici_adi=giris.giris_yapan_ad,
            raw_kullanici=giris.giris_yapan_kullanici,
            oda_kodu=giris.giris_oda_kodu
        )
        pencere.show()
        app.exec()

        if pencere.kullanici_degistir_istendi:
            otomatik_doldur = False
            continue
        break
    sys.exit(0)
