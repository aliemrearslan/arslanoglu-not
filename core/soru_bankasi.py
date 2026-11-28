"""
Grup B Modülü:
- Kullanıcıya izole Kişisel Soru Bankası (ekle, ara, filtrele, sil, sınava aktar)
- A / B Kitapçığı deterministik soru karıştırma ve A↔B eşleme haritası
- BEP (Kaynaştırma) soru filtreleme ve otomatik 100 puan ölçekleme
"""

import os
import json
import uuid
import random
from datetime import datetime

from core.ayarlar import VERI_KLASORU, sanitize_topic_part, normalize_tr_lower


class SoruBankasi:
    def __init__(self, raw_kullanici):
        self.raw_kullanici = sanitize_topic_part(raw_kullanici) or "kullanici"
        os.makedirs(VERI_KLASORU, exist_ok=True)
        self.dosya_yolu = os.path.join(VERI_KLASORU, f"soru_bankasi_{self.raw_kullanici}.json")
        self.sorular = []
        self.yukle()

    def yukle(self):
        if not os.path.exists(self.dosya_yolu):
            self.sorular = []
            return
        try:
            with open(self.dosya_yolu, "r", encoding="utf-8") as f:
                veri = json.load(f)
            self.sorular = veri if isinstance(veri, list) else []
        except Exception:
            self.sorular = []

    def kaydet(self):
        os.makedirs(os.path.dirname(self.dosya_yolu), exist_ok=True)
        tmp = self.dosya_yolu + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.sorular, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.dosya_yolu)

    def soru_ekle(self, ders, soru_dict, zorluk="Orta"):
        metin = str(soru_dict.get("metin") or "").strip()
        if not metin:
            raise ValueError("Soru bankasına kaydetmek için soru metni boş olamaz.")
        kayit = {
            "id": str(uuid.uuid4())[:8],
            "tarih": datetime.now().strftime("%Y-%m-%d"),
            "ders": str(ders or "Genel").strip(),
            "zorluk": zorluk,
            "puan": int(soru_dict.get("puan", 10) or 10),
            "kazanim": str(soru_dict.get("kazanim") or "").strip(),
            "metin": metin,
            "cevap": str(soru_dict.get("cevap") or "").strip(),
            "rubrik": list(soru_dict.get("rubrik") or []),
            "cevap_satir": int(soru_dict.get("cevap_satir", 5) or 5),
            "gorsel_yolu": str(soru_dict.get("gorsel_yolu") or ""),
            "bep_uygun": bool(soru_dict.get("bep_uygun", False)),
            "bonus": bool(soru_dict.get("bonus", False)),
        }
        self.sorular.insert(0, kayit)
        self.kaydet()
        return kayit

    def soru_sil(self, soru_id):
        self.sorular = [s for s in self.sorular if s.get("id") != soru_id]
        self.kaydet()

    def ara(self, sorgu="", ders_filtre="Tümü", sadece_bep=False):
        q = normalize_tr_lower(sorgu)
        df = normalize_tr_lower(ders_filtre)
        sonuc = []
        for s in self.sorular:
            if sadece_bep and not s.get("bep_uygun"):
                continue
            if df and df != "tümü" and normalize_tr_lower(s.get("ders", "")) != df:
                continue
            if q:
                blob = normalize_tr_lower(f"{s.get('ders', '')} {s.get('kazanim', '')} {s.get('metin', '')} {s.get('cevap', '')}")
                if q not in blob:
                    continue
            sonuc.append(s)
        return sonuc

    def ders_listesi(self):
        return sorted({s.get("ders", "Genel") for s in self.sorular if s.get("ders")})


def b_kitapcigi_sirasi_olustur(soru_sayisi, mevcut_sira=None, tohum=None):
    """
    A kitapçığındaki [0..N-1] indekslerinden farklı bir B kitapçığı permütasyonu üretir.
    b_sirasi[b_idx] = a_idx  (B'deki (b_idx+1). soru, A'daki (a_idx+1). sorudur).
    """
    n = int(soru_sayisi)
    if n <= 1:
        return list(range(n))
    if isinstance(mevcut_sira, list) and len(mevcut_sira) == n and sorted(mevcut_sira) == list(range(n)):
        return list(mevcut_sira)

    rng = random.Random(tohum if tohum is not None else 20261128 + n)
    sira = list(range(n))
    for _ in range(25):
        rng.shuffle(sira)
        if sira != list(range(n)) and sum(1 for i, v in enumerate(sira) if i == v) <= max(1, n // 4):
            break
    if sira == list(range(n)):
        sira = sira[1:] + sira[:1]
    return sira


def b_kitapcigi_sorularini_olustur(a_sorulari, b_sirasi):
    """
    A kitapçığı soru listesinden B kitapçığı soru listesini (soru_no=1..N, a_soru_no referanslı) üretir.
    """
    b_list = []
    for yeni_idx, a_idx in enumerate(b_sirasi):
        if 0 <= a_idx < len(a_sorulari):
            kopya = dict(a_sorulari[a_idx])
            kopya["a_soru_no"] = a_sorulari[a_idx].get("soru_no", a_idx + 1)
            kopya["soru_no"] = yeni_idx + 1
            b_list.append(kopya)
    return b_list


def bep_sorularini_hazirla(sorular_detay, yuze_olcekle=True):
    """
    BEP işaretli soruları seçer (hiç işaretlenmemişse ilk yarısını/en temel 4 soruyu önerir),
    istenirse toplam puanı 100'e orantılar ve daha rahat cevap satırı verir.
    """
    secilen = [dict(s) for s in sorular_detay if s.get("bep_uygun")]
    if not secilen:
        adet = max(1, min(4, (len(sorular_detay) + 1) // 2))
        secilen = [dict(s) for s in sorular_detay[:adet]]

    for idx, s in enumerate(secilen):
        s["soru_no"] = idx + 1
        s["cevap_satir"] = max(5, int(s.get("cevap_satir", 5) or 5))

    if yuze_olcekle and secilen:
        esit = max(1, 100 // len(secilen))
        for s in secilen:
            s["puan"] = esit
        fark = 100 - sum(s["puan"] for s in secilen)
        secilen[-1]["puan"] += fark
    return secilen
