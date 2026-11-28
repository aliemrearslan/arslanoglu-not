import os
import re
import json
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
