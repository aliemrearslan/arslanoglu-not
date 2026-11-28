import os
import re
import json
import zlib
import uuid
import shutil
import base64
import zipfile
import ssl
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

from core.ayarlar import VERI_KLASORU, sanitize_topic_part, normalize_tr_lower


def _docx_metin_cikar(dosya_yolu):
    parcalar = []
    with zipfile.ZipFile(dosya_yolu, "r") as zf:
        with zf.open("word/document.xml") as f:
            tree = ET.parse(f)
            root = tree.getroot()
            for elem in root.iter():
                if elem.tag.endswith("}t") and elem.text:
                    parcalar.append(elem.text)
                elif elem.tag.endswith("}p"):
                    parcalar.append("\n")
    return re.sub(r"\n{3,}", "\n\n", "".join(parcalar)).strip()


def _pdf_metin_cikar(dosya_yolu):
    """Önce pypdf/fitz dener; yoksa saf Python PDF metin akışı ayıklayıcıya düşer."""
    # 1. pypdf
    try:
        import pypdf
        reader = pypdf.PdfReader(dosya_yolu)
        sayfalar = []
        for idx, page in enumerate(reader.pages, 1):
            t = (page.extract_text() or "").strip()
            if t:
                sayfalar.append(f"[Sayfa {idx}]\n{t}")
        if sayfalar:
            return "\n\n".join(sayfalar)
    except Exception:
        pass

    # 2. PyMuPDF (fitz)
    try:
        import fitz
        doc = fitz.open(dosya_yolu)
        sayfalar = []
        for idx, page in enumerate(doc, 1):
            t = (page.get_text() or "").strip()
            if t:
                sayfalar.append(f"[Sayfa {idx}]\n{t}")
        if sayfalar:
            return "\n\n".join(sayfalar)
    except Exception:
        pass

    # 3. Harici kütüphanesiz temel PDF akış metni ayıklayıcı
    try:
        raw = open(dosya_yolu, "rb").read()
        parcalar = []
        for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
            blok = match.group(1)
            try:
                cozulmus = zlib.decompress(blok)
            except Exception:
                cozulmus = blok
            metinler = re.findall(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", cozulmus)
            for m in metinler:
                try:
                    s = m.decode("utf-8", errors="ignore").replace("\\(", "(").replace("\\)", ")").strip()
                    if len(s) >= 2:
                        parcalar.append(s)
                except Exception:
                    pass
        if parcalar:
            return " ".join(parcalar)
    except Exception:
        pass
    return ""


def dosya_metni_oku(dosya_yolu):
    ext = os.path.splitext(dosya_yolu)[1].lower()
    if ext in (".txt", ".md", ".csv"):
        with open(dosya_yolu, "r", encoding="utf-8", errors="ignore") as f:
            return f.read().strip()
    if ext == ".docx":
        return _docx_metin_cikar(dosya_yolu)
    if ext == ".pdf":
        return _pdf_metin_cikar(dosya_yolu)
    return ""


class KitapKutuphanesi:
    """Kullanıcıya özel izole Ders Kitabı bilgi bankası (metin indeksleme + yerel PDF saklama)."""

    def __init__(self, raw_kullanici):
        self.raw_kullanici = sanitize_topic_part(raw_kullanici) or "kullanici"
        self.klasor = os.path.join(VERI_KLASORU, f"kitaplar_{self.raw_kullanici}")
        self.indeks_dosyasi = os.path.join(self.klasor, "kitap_indeksi.json")
        os.makedirs(self.klasor, exist_ok=True)
        self.kitaplar = self._yukle()

    def _yukle(self):
        if not os.path.exists(self.indeks_dosyasi):
            return {}
        try:
            with open(self.indeks_dosyasi, "r", encoding="utf-8") as f:
                veri = json.load(f)
            return veri if isinstance(veri, dict) else {}
        except Exception:
            return {}

    def _kaydet(self):
        tmp = self.indeks_dosyasi + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.kitaplar, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.indeks_dosyasi)

    def kitap_ekle(self, kaynak_yol, ders_adi, kitap_adi=""):
        if not os.path.exists(kaynak_yol):
            raise FileNotFoundError("Kaynak dosya bulunamadı.")
        kid = "kitap_" + uuid.uuid4().hex[:8]
        ext = os.path.splitext(kaynak_yol)[1].lower()
        hedef_dosya = os.path.join(self.klasor, f"{kid}{ext}")
        shutil.copy2(kaynak_yol, hedef_dosya)

        metin = dosya_metni_oku(hedef_dosya)
        parcalar = self._parcala(metin, parca_boyutu=1400) if metin else []

        self.kitaplar[kid] = {
            "id": kid,
            "ad": kitap_adi.strip() or os.path.basename(kaynak_yol),
            "ders": ders_adi.strip() or "Genel",
            "dosya_yolu": hedef_dosya,
            "uzanti": ext,
            "boyut_kb": round(os.path.getsize(hedef_dosya) / 1024.0, 1),
            "eklenme": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "parca_sayisi": len(parcalar),
            "parcalar": parcalar,
        }
        self._kaydet()
        return self.kitaplar[kid]

    def kitap_sil(self, kitap_id):
        k = self.kitaplar.pop(kitap_id, None)
        if k and k.get("dosya_yolu") and os.path.exists(k["dosya_yolu"]):
            try:
                os.remove(k["dosya_yolu"])
            except Exception:
                pass
        self._kaydet()

    def _parcala(self, metin, parca_boyutu=1400):
        temiz = re.sub(r"\s+", " ", metin).strip()
        if not temiz:
            return []
        parcalar = []
        bas = 0
        while bas < len(temiz):
            parcalar.append(temiz[bas : bas + parca_boyutu])
            bas += parca_boyutu - 150
        return parcalar

    def ilgili_parcalari_bul(self, kitap_id, sorgu_metni, limit=6):
        k = self.kitaplar.get(kitap_id)
        if not k or not k.get("parcalar"):
            return []
        kelimeler = [w for w in re.findall(r"[a-zçğıöşü0-9]{3,}", normalize_tr_lower(sorgu_metni))]
        if not kelimeler:
            return k["parcalar"][:limit]

        skorlu = []
        for idx, p in enumerate(k["parcalar"]):
            p_low = normalize_tr_lower(p)
            skor = sum(p_low.count(w) for w in set(kelimeler))
            if skor > 0:
                skorlu.append((skor, idx, p))
        skorlu.sort(key=lambda x: (-x[0], x[1]))
        if not skorlu:
            return k["parcalar"][:min(3, limit)]
        return [x[2] for x in skorlu[:limit]]


def gemini_cevap_ve_rubrik_uret(api_key, model, ders, sinav_adi, sorular, kitap_baglami="", pdf_yolu=None):
    """
    Google Gemini API (REST) kullanarak ders kitabı bağlamı + sorular üzerinden
    otomatik Cevap Anahtarı ve adım adım Puanlama Ölçeği (Rubrik) üretir.
    """
    api_key = (api_key or "").strip()
    if not api_key:
        raise ValueError("Gemini API anahtarı tanımlı değil! Lütfen 'Ayarlar (API)' ekranından Gemini API anahtarınızı girin.")

    model = (model or "gemini-2.5-flash").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    soru_blok = []
    for s in sorular:
        soru_blok.append(
            f"Soru {s['soru_no']} ({s['puan']} Puan) | MEB Kazanımı: {s.get('kazanim', '')}\n"
            f"Soru Metni: {s.get('metin', '').strip() or '(Soru metni girilmemiş, kazanıma göre örnek çözüm oluştur)'}"
        )

    sistem_yonergesi = (
        "Sen deneyimli bir Türk MEB öğretmenisin. Sana verilen sınav soruları ve (varsa) MEB ders kitabı içeriğine dayanarak "
        "her soru için eksiksiz, anlaşılır, adım adım Türkçe CEVAP ANAHTARI ve her sorunun puanına tam eşit olacak şekilde "
        "PUANLAMA ÖLÇEĞİ (RUBRİK) oluşturacaksın.\n"
        "Çıktıyı SADECE geçerli bir JSON dizisi olarak döndür. Şema:\n"
        '[{"soru_no": 1, "cevap": "Adım adım çözüm...", "rubrik": [{"kriter": "Doğru formülü yazma", "puan": 5}], "kitap_referans": "İlgili konu/sayfa veya Genel Müfredat"}]\n'
        "KURAL: Her sorudaki rubrik kriter puanlarının toplamı o sorunun puanına TAM EŞİT olmalıdır."
    )

    kullanici_istemi = (
        f"Ders: {ders}\nSınav: {sinav_adi}\n\n"
        f"=== SINAV SORULARI ===\n" + "\n\n".join(soru_blok)
    )
    if kitap_baglami:
        kullanici_istemi += f"\n\n=== DERS KİTABINDAN İLGİLİ BÖLÜMLER ===\n{kitap_baglami[:16000]}"

    parts = [{"text": sistem_yonergesi + "\n\n" + kullanici_istemi}]

    # Eğer PDF ders kitabı metni çıkarılamadıysa ve dosya <= 12 MB ise Gemini'nin yerel PDF okuyucusuna doğrudan gönder
    if pdf_yolu and os.path.exists(pdf_yolu) and pdf_yolu.lower().endswith(".pdf") and not kitap_baglami:
        if os.path.getsize(pdf_yolu) <= 12 * 1024 * 1024:
            with open(pdf_yolu, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            parts.append({"inline_data": {"mime_type": "application/pdf", "data": b64}})

    istek_govdesi = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(istek_govdesi, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, timeout=45, context=ctx) as res:
        ham = json.loads(res.read().decode("utf-8"))

    adaylar = ham.get("candidates", [])
    if not adaylar:
        raise RuntimeError("Gemini API boş yanıt döndürdü.")
    metin_yanit = adaylar[0]["content"]["parts"][0]["text"].strip()

    # Olası ```json ... ``` sarmalayıcılarını temizle
    metin_yanit = re.sub(r"^```(?:json)?\s*|\s*```$", "", metin_yanit, flags=re.S).strip()
    sonuc = json.loads(metin_yanit)
    if not isinstance(sonuc, list):
        raise ValueError("Gemini yanıtı beklenen JSON listesi formatında değil.")
    return sonuc
