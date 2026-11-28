import os
import re
import json
import math
import hashlib

# =====================================================================
# SİSTEM ENTEGRASYON BAĞLANTILARI (OYSS SINAV PROGRAMI TAKİP)
# =====================================================================
GOOGLE_SHEET_ID = "1gMF4IbsJ3BddSKxiNBCUXeJj5Ast6wyPSoF4wH7CeVM"
GOOGLE_TABLO_CSV_LINKI = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vQHR18JHvCFYZF1yWinW1iilYM4kngTgFqb8enAuEf_PBwFflPGxwT2scB54fnFxfg3OgVcQC8HB9LS"
    "/pub?output=csv"
)
GOOGLE_TABLO_EXPORT_CSV = f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/export?format=csv"
GOOGLE_TABLO_EDIT_LINKI = f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/edit"
GITHUB_MOBIL_LINK = "https://aliemrearslan.github.io/arslanoglu-not/"

VERI_KLASORU = os.path.expanduser("~/Desktop/Arslanoglu_Veriler")
OTURUM_DOSYASI = os.path.expanduser("~/Desktop/.aslanoglu_oturum_v3.json")


def normalize_tr_lower(metin):
    return str(metin or "").replace("İ", "i").replace("I", "ı").lower().strip()


def sanitize_topic_part(metin):
    ceviri = str.maketrans("İIıĞğÜüŞşÖöÇç", "iiigguussoocc")
    temiz = str(metin or "").translate(ceviri).lower()
    return re.sub(r"[^a-z0-9]", "", temiz)


def hash_kimlik(kullanici, sifre):
    ham = f"ars_v3:{normalize_tr_lower(kullanici)}:{sifre.strip()}".encode("utf-8")
    return hashlib.sha256(ham).hexdigest()


def kullanici_db_yolu(raw_kullanici):
    temiz = sanitize_topic_part(raw_kullanici) or "kullanici"
    os.makedirs(VERI_KLASORU, exist_ok=True)
    return os.path.join(VERI_KLASORU, f"veritabani_{temiz}.json")


def kullanici_gizli_ayar_yolu(raw_kullanici):
    """Gemini API anahtarı ve Apps Script URL gibi yerel gizli ayarlar (GitHub'a asla gitmez)."""
    temiz = sanitize_topic_part(raw_kullanici) or "kullanici"
    os.makedirs(VERI_KLASORU, exist_ok=True)
    return os.path.join(VERI_KLASORU, f".ayarlar_{temiz}.json")


def gizli_ayarlari_yukle(raw_kullanici):
    yol = kullanici_gizli_ayar_yolu(raw_kullanici)
    varsayilan = {
        "gemini_api_key": os.environ.get("GEMINI_API_KEY", ""),
        "gemini_model": "gemini-2.5-flash",
        "apps_script_url": "",
    }
    if not os.path.exists(yol):
        return varsayilan
    try:
        with open(yol, "r", encoding="utf-8") as f:
            veri = json.load(f)
        if isinstance(veri, dict):
            varsayilan.update(veri)
    except Exception:
        pass
    return varsayilan


def gizli_ayarlari_kaydet(raw_kullanici, ayarlar):
    yol = kullanici_gizli_ayar_yolu(raw_kullanici)
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    tmp = yol + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(ayarlar, f, ensure_ascii=False, indent=2)
    os.replace(tmp, yol)


def dosya_adi_temizle(metin):
    temiz = re.sub(r"[^A-Za-z0-9ÇĞİÖŞÜçğıöşü_\- ]", "", str(metin or "")).strip()
    return re.sub(r"\s+", "_", temiz) or "Rapor"


def puan_sayiya(val):
    """'7.5', '7,5', '+2', '-3', 10 gibi puan değerlerini float'a çevirir; boş/geçersizse None."""
    if val is None:
        return None
    s = str(val).strip().replace(",", ".")
    if not s or s in ("+", "-", ".", "+.", "-."):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def puan_metni(val):
    """10.0 -> '10', 7.5 -> '7.5' biçiminde temiz puan metni döndürür."""
    if val is None:
        return ""
    if isinstance(val, str):
        v = puan_sayiya(val)
        if v is None:
            return ""
        val = v
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.2f}".rstrip("0").rstrip(".")


def ogrenci_son_notu_hesapla(kayit, formati="soru_bazli", soru_sayisi=None, yukari_yuvarla=True):
    """
    Öğrencinin kayıt sözlüğünden (girildi, ham_toplam, ek_puan, son_not_int) döndürür.
    Buçuklu (0.5) puanları ve manuel ek/kanaat puanlarını (ek_puan) eksiksiz destekler.
    """
    if not isinstance(kayit, dict) or kayit.get("durum", "Girdi") == "Girmedi":
        return False, 0.0, 0.0, 0

    ek = puan_sayiya(kayit.get("ek_puan", 0))
    ek = ek if ek is not None else 0.0

    if formati == "soru_bazli":
        sc = kayit.get("scores", [])
        lim = len(sc) if soru_sayisi is None else min(len(sc), soru_sayisi)
        sayilar = [puan_sayiya(sc[i]) for i in range(lim)]
        girildi = any(v is not None for v in sayilar) or (abs(ek) > 1e-6)
        if not girildi:
            return False, 0.0, 0.0, 0
        ham = sum(v for v in sayilar if v is not None)
    else:
        v = puan_sayiya(kayit.get("tek_not", ""))
        if v is None:
            return False, 0.0, 0.0, 0
        ham = v
        girildi = True

    toplam_ham = max(0.0, min(100.0, ham + ek))
    if yukari_yuvarla:
        son = int(math.ceil(toplam_ham - 1e-9))
    else:
        son = int(round(toplam_ham))
    son = max(0, min(100, son))
    return True, ham, ek, son
