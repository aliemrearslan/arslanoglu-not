"""
Grup C Modülü:
- e-Okul Öncesi Akıllı Kontrol (Sınırda kalanlar, eksik notlar, önceki sınava göre ani düşüş, mazeret/BEP)
- Kibar ve Kişiselleştirilmiş Veli Bilgilendirme Mesajları (WhatsApp / SMS)
- Tek Tıkla Tam Müfettiş & İdare Arşiv Klasörü
"""

import os
from datetime import datetime

from core.ayarlar import ogrenci_son_notu_hesapla, puan_sayiya, dosya_adi_temizle, normalize_tr_lower
from core.sinav_kagidi_pdf import sinav_hazirlik_paketi_uret
from core.sinav_word_export import sinav_word_paketi_uret
from core.rapor_motoru import (
    grafikli_sube_pdf_uret, zumre_telafi_tutanagi_pdf_uret,
    mazeret_sinavi_listesi_pdf_uret, ogrenci_bireysel_karneleri_pdf_uret,
)


def eokul_akilli_kontrol_yap(sinav, sube_adi, sinif_havuzu, tum_sinavlar=None, aktif_sinav_id=""):
    """
    e-Okul aktarımından önce öğretmenin gözünden kaçabilecek kritik durumları tarar.
    Döndürür: dict(sinirda, bos_eksik, ani_dusus, girmedi, bep_sayisi, giren_sayisi, ortalama)
    """
    ogrenciler = sinif_havuzu.get(sube_adi, [])
    formati = sinav.get("formati", "soru_bazli")
    not_map = sinav.get("notlar", {}).get(sube_adi, {})

    sinirda = []
    bos_eksik = []
    girmedi = []
    ani_dusus = []
    puanlar = []
    bep_sayisi = sum(1 for o in ogrenciler if o.get("bep"))

    # Aynı ders + şubenin bir önceki sınavını bul (ani düşüş karşılaştırması için)
    onceki_notlar = {}
    if isinstance(tum_sinavlar, dict):
        aktif_ders = normalize_tr_lower(sinav.get("ders", ""))
        for sid, diger in tum_sinavlar.items():
            if sid == aktif_sinav_id:
                continue
            if normalize_tr_lower(diger.get("ders", "")) == aktif_ders and sube_adi in diger.get("subeler", []):
                d_form = diger.get("formati", "soru_bazli")
                d_map = diger.get("notlar", {}).get(sube_adi, {})
                for o in ogrenciler:
                    g, _, _, sn = ogrenci_son_notu_hesapla(d_map.get(o["no"], {}), d_form)
                    if g:
                        onceki_notlar[o["no"]] = sn
                if onceki_notlar:
                    break

    for o in ogrenciler:
        no = o["no"]
        ad = o["ad_soyad"]
        k = not_map.get(no, {})
        durum = k.get("durum", "Girdi") if isinstance(k, dict) else "Girdi"
        if durum == "Girmedi":
            girmedi.append({"no": no, "ad_soyad": ad})
            continue

        girildi, _, ek, son_not = ogrenci_son_notu_hesapla(k, formati)
        if not girildi:
            bos_eksik.append({"no": no, "ad_soyad": ad})
            continue

        puanlar.append(son_not)
        if son_not in (45, 46, 47, 48, 49, 68, 69, 83, 84):
            hedef = 50 if son_not < 50 else (70 if son_not < 70 else 85)
            sinirda.append({"no": no, "ad_soyad": ad, "not": son_not, "hedef": hedef})

        if no in onceki_notlar and (onceki_notlar[no] - son_not) >= 25:
            ani_dusus.append({
                "no": no, "ad_soyad": ad,
                "onceki": onceki_notlar[no], "yeni": son_not,
                "fark": onceki_notlar[no] - son_not,
            })

    ort = (sum(puanlar) / len(puanlar)) if puanlar else 0.0
    return {
        "sinirda": sinirda,
        "bos_eksik": bos_eksik,
        "ani_dusus": ani_dusus,
        "girmedi": girmedi,
        "bep_sayisi": bep_sayisi,
        "giren_sayisi": len(puanlar),
        "toplam_ogr": len(ogrenciler),
        "ortalama": round(ort, 1),
    }


def veli_mesajlari_uret(kurum, sinav, sube_adi, ogrenciler, kazanimlar, kategori="dusuk"):
    """
    kategori:
      - 'dusuk'   : 50 altı / destek gereken öğrenciler (eksik kazanımları yapıcı dille listeler)
      - 'girmedi' : Sınava girmeyen (mazeretli) öğrenciler
      - 'tumu'    : Notu girilen tüm öğrenciler için bilgi mesajı
    Döndürür: list of dict(no, ad_soyad, not_metni, mesaj)
    """
    formati = sinav.get("formati", "soru_bazli")
    s_not = sinav.get("notlar", {}).get(sube_adi, {})
    ders = sinav.get("ders", "Ders")
    sinav_ad = sinav.get("sinav_adi", "Sınav")
    ogrt = kurum.get("ogretmen") or "Ders Öğretmeni"
    okul = kurum.get("okul") or "Okulumuz"

    mesajlar = []
    for o in ogrenciler:
        no = o["no"]
        ad = o["ad_soyad"]
        k = s_not.get(no, {})
        durum = k.get("durum", "Girdi") if isinstance(k, dict) else "Girdi"

        if durum == "Girmedi":
            if kategori in ("girmedi", "tumu"):
                msg = (
                    f"Sayın Velimiz,\n"
                    f"{okul} {sube_adi} sınıfı öğrencimiz {ad}, {ders} dersi {sinav_ad} sınavına katılamamıştır. "
                    f"Mazeret sınavı takvimi ve rapor/izin işlemleri için okulumuzla iletişime geçmenizi rica eder, "
                    f"iyi günler dilerim.\n— {ogrt}"
                )
                mesajlar.append({"no": no, "ad_soyad": ad, "not_metni": "Girmedi", "mesaj": msg})
            continue

        girildi, _, _, son_not = ogrenci_son_notu_hesapla(k, formati, len(kazanimlar) if formati == "soru_bazli" else None)
        if not girildi:
            continue

        if kategori == "dusuk" and son_not >= 50:
            continue
        if kategori == "girmedi":
            continue

        zayif_kaz = []
        if formati == "soru_bazli":
            sc = k.get("scores", [])
            for idx_s, kz in enumerate(kazanimlar):
                maks = kz.get("puan", 10) or 10
                val = puan_sayiya(sc[idx_s]) if idx_s < len(sc) else 0.0
                val = val if val is not None else 0.0
                if (val / maks * 100.0) < 50.0:
                    zayif_kaz.append(kz.get("kazanim", f"Kazanım {idx_s + 1}"))

        if son_not < 50:
            ek_konu = ""
            if zayif_kaz:
                ek_konu = "\nÖzellikle tekrar etmesi faydalı olacak konular:\n• " + "\n• ".join(zayif_kaz[:3]) + "\n"
            msg = (
                f"Sayın Velimiz,\n"
                f"{sube_adi} sınıfı öğrencimiz {ad}, {ders} dersi {sinav_ad} sınavından {son_not} puan almıştır. "
                f"Bir sonraki sınavda başarısını yükseltmek için birlikte düzenli tekrar yapmamız çok faydalı olacaktır."
                f"{ek_konu}Destek ve görüşme için her zaman ulaşabilirsiniz.\n— {ogrt}"
            )
        else:
            msg = (
                f"Sayın Velimiz,\n"
                f"{sube_adi} sınıfı öğrencimiz {ad}, {ders} dersi {sinav_ad} sınavından {son_not} puan almıştır. "
                f"Gösterdiği gayret için öğrencimizi tebrik eder, başarılarının devamını dilerim.\n— {ogrt}"
            )
        mesajlar.append({"no": no, "ad_soyad": ad, "not_metni": f"{son_not}p", "mesaj": msg})
    return mesajlar


def tam_idare_arsivi_uret(kurum, sinav, sorular_detay, sinif_havuzu, kazanim_getir_fn, hedef_klasor, bep_haric=False):
    """
    Müfettiş ve okul idaresine teslime hazır tek klasörlük eksiksiz sınav arşivi üretir:
      01_Sinav_Evraklari_PDF/
      02_Sinav_Evraklari_Word/
      03_Analiz_ve_Tutanaklar/
    """
    os.makedirs(hedef_klasor, exist_ok=True)
    k_pdf = os.path.join(hedef_klasor, "01_Sinav_Evraklari_PDF")
    k_word = os.path.join(hedef_klasor, "02_Sinav_Evraklari_Word")
    k_analiz = os.path.join(hedef_klasor, "03_Analiz_ve_Tutanaklar")
    os.makedirs(k_analiz, exist_ok=True)

    uretilen = []
    duzen = sinav.get("baski_duzeni")
    if sorular_detay:
        uretilen.extend(sinav_hazirlik_paketi_uret(kurum, sinav, sorular_detay, k_pdf, duzen_ayarlari=duzen))
        uretilen.extend(sinav_word_paketi_uret(kurum, sinav, sorular_detay, k_word, duzen_ayarlari=duzen))

    subeler = [s for s in sinav.get("subeler", []) if s in sinif_havuzu]
    sube_kaz = {}
    for s in subeler:
        kz = kazanim_getir_fn(sinav, s)
        sube_kaz[s] = kz
        p_pdf = os.path.join(k_analiz, f"{dosya_adi_temizle(s)}_MEB_Grafikli_Analiz.pdf")
        grafikli_sube_pdf_uret(kurum, sinav, s, sinif_havuzu[s], kz, p_pdf)
        uretilen.append(p_pdf)

        p_karne = os.path.join(k_analiz, f"{dosya_adi_temizle(s)}_Ogrenci_Karneleri.pdf")
        ogrenci_bireysel_karneleri_pdf_uret(kurum, sinav, s, sinif_havuzu[s], kz, p_karne)
        uretilen.append(p_karne)

    if subeler:
        p_zumre = os.path.join(k_analiz, "Zumre_Telafi_Tutanagi.pdf")
        zumre_telafi_tutanagi_pdf_uret(kurum, sinav, sinif_havuzu, kazanim_getir_fn, p_zumre)
        uretilen.append(p_zumre)

        p_mazeret = os.path.join(k_analiz, "Mazeret_Sinavi_Listesi.pdf")
        mazeret_sinavi_listesi_pdf_uret(kurum, sinav, sinif_havuzu, p_mazeret)
        uretilen.append(p_mazeret)

    # Özet dizin metni
    ozet_yol = os.path.join(hedef_klasor, "00_ARSIV_ICINDEKILER.txt")
    with open(ozet_yol, "w", encoding="utf-8") as f:
        f.write(f"ARSLANOĞLU OKUL & ÖĞRETMEN SINAV ARŞİVİ\n")
        f.write(f"Okul: {kurum.get('okul', '-')}\n")
        f.write(f"Öğretmen: {kurum.get('ogretmen', '-')}\n")
        f.write(f"Sınav: {sinav.get('ders', '')} — {sinav.get('sinav_adi', '')}\n")
        f.write(f"Oluşturma Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n")
        f.write(f"Toplam Üretilen Belge: {len(uretilen)}\n\n")
        for p in uretilen:
            f.write(f"- {os.path.relpath(p, hedef_klasor)}\n")
    return uretilen
