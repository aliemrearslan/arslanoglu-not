import json
import ssl
import urllib.request
from datetime import datetime

from core.ayarlar import normalize_tr_lower

# =====================================================================
# HAZIR MEB & TYMM (2026) ÖĞRENME ÇIKTILARI / KAZANIM BANKASI
# Kaynak: [TYMM] DİN KÜLTÜRÜ VE AHLAK BİLGİSİ DERSİ (9-12) (2026) + MEB
# =====================================================================
MEB_KAZANIM_BANKASI = {
    "TYMM Din Kültürü ve Ahlak Bilgisi — 9. Sınıf (2026)": [
        "DKAB.9.1.1. İnsanın yaratılışını ve özelliklerini ayetlerden hareketle müşahede edebilme.",
        "DKAB.9.1.2. İnsanın doğruyu arayan bir varlık olarak bilgiye ulaşma yolları hakkında eleştirel düşünebilme.",
        "DKAB.9.1.3. Allah (cc) ile iletişimin ibadet ve dua ile sağlandığını yansıtabilme.",
        "DKAB.9.1.4. Rum suresinin 17-27. ayetlerinin mesajlarını anlamada temel kaynakları kullanabilme.",
        "DKAB.9.2.1. İmanın mahiyetini müşahede edebilme.",
        "DKAB.9.2.2. İslam’ın iman esaslarını ayet ve hadisler bağlamında özetleyebilme.",
        "DKAB.9.2.3. İmanın bireye ve topluma kazandırdıklarını idrak edebilme.",
        "DKAB.9.2.4. Bakara suresinin 177. ayetindeki mesajları anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.9.3.1. İslam’da ibadet ve ibadetin temel ilkeleri hakkında bilgi toplayabilme.",
        "DKAB.9.3.2. İslam’da temel ibadetleri sınıflandırabilme.",
        "DKAB.9.3.3. İnsan ve ibadet ilişkisini yorumlayabilme.",
        "DKAB.9.3.4. Bakara suresinin 21, Zariyat suresinin 56 ve Hicr suresinin 99. ayetlerinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.9.4.1. İslam’da ahlakın mahiyetini müşahede edebilme.",
        "DKAB.9.4.2. Ahlakın temel unsurlarını sentezleyebilme.",
        "DKAB.9.4.3. Ahlaki tutum ve davranışları idrak edebilme.",
        "DKAB.9.4.4. İsra suresinin 23-29. ayetlerinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.9.5.1. Hz. Muhammed’in (sav) beşerî ve peygamberlik yönünü özetleyebilme.",
        "DKAB.9.5.2. Hz. Muhammed’in (sav) örnekliğini esas alarak kendi bakış açısını yapılandırabilme.",
        "DKAB.9.5.3. Kültürümüzde Hz. Muhammed (sav) ve Ehlibeyt sevgisini yorumlayabilme.",
        "DKAB.9.5.4. Ahzab suresinin 45-46 ve Nahl suresinin 43-44. ayetlerinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
    ],
    "TYMM Din Kültürü ve Ahlak Bilgisi — 10. Sınıf (2026)": [
        "DKAB.10.1.1. İslam’da bilginin yerini ve kaynaklarını çözümleyebilme.",
        "DKAB.10.1.2. Allah-âlem ilişkisini müşahede edebilme.",
        "DKAB.10.1.3. İsra suresinin 36 ve Mülk suresinin 23. ayetlerinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.10.2.1. Allah’ın (cc) varlığının delillerini müşahede edebilme.",
        "DKAB.10.2.2. Allah’ı (cc) gereği gibi tanıyabilmek için O’nun isim ve sıfatlarını bağlamına uygun kullanabilme.",
        "DKAB.10.2.3. Haşr suresinin 22-24. ayetlerindeki mesajları anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.10.3.1. İslam’ın evrensel mesajlarından biri olan tevhit ilkesi hakkında bilgi toplayabilme.",
        "DKAB.10.3.2. İslam’da adalet ve eşitlik kavramlarını bağlamına uygun kullanabilme.",
        "DKAB.10.3.3. İslam ve barış ilişkisini yorumlayabilme.",
        "DKAB.10.3.4. Nahl suresinin 90, Nisa suresinin 58 ve Bakara suresinin 208. ayetlerinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.10.4.1. İnsan, çevre ve ahlak arasındaki ilişkiyi yorumlayabilme.",
        "DKAB.10.4.2. Teknoloji ve ahlak ilişkisini çözümleyebilme.",
        "DKAB.10.4.3. Çevre ve teknoloji ilişkisini özetleyebilme.",
        "DKAB.10.4.4. Rum suresinin 41. ayetinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.10.5.1. Dinî yorum farklılıklarının ortaya çıkış sebeplerini sentezleyebilme.",
        "DKAB.10.5.2. İslam düşüncesindeki itikadi-siyasi ve fıkhi yorumları irdeleyebilme.",
        "DKAB.10.5.3. Hucurat suresinin 13. ayetinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
    ],
    "TYMM Din Kültürü ve Ahlak Bilgisi — 11. Sınıf (2026)": [
        "DKAB.11.1.1. Kader ve kaderle ilgili kavramları yapılandırabilme.",
        "DKAB.11.1.2. İnsan, akıl, irade ve sorumluluk kavramları arasındaki ilişki hakkında eleştirel düşünebilme.",
        "DKAB.11.1.3. Bakara suresinin 286. ayetinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.11.2.1. Din tanımlarını ve farklı disiplinlerin dine yaklaşımları arasında mukayese yapabilme.",
        "DKAB.11.2.2. Dinin felsefe ve bilimle ilişkisini sorgulayabilme.",
        "DKAB.11.2.3. Din ve sanat arasındaki ilişkiyi çözümleyebilme.",
        "DKAB.11.2.4. Âl-i İmrân suresinin 190-191. ayetlerindeki mesajları anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.11.3.1. Medeniyetin oluşumuna etki eden unsurları çözümleyebilme.",
        "DKAB.11.3.2. İslam medeniyetinin izlerini özetleyebilme.",
        "DKAB.11.3.3. İslam medeniyetinin bugünü ve geleceği hakkında akıl yürütebilme.",
        "DKAB.11.3.4. Rum suresinin 9. ayetinin mesajlarını yorumlayabilme.",
        "DKAB.11.4.1. İnançla ilgili felsefi yaklaşımları sorgulayabilme.",
        "DKAB.11.4.2. Kötülük problemi hakkında eleştirel düşünebilme.",
        "DKAB.11.4.3. Din istismarının ve yeni dinî hareketlerin ortaya çıkış sebeplerini ve sonuçlarını sorgulayabilme.",
        "DKAB.11.4.4. Hadid suresinin 1-5. ayetlerinin mesajlarını tahlil edebilme.",
        "DKAB.11.5.1. Yahudilik ve Hristiyanlık dinlerinin tarihini ve temel özelliklerini özetleyebilme.",
    ],
    "TYMM Din Kültürü ve Ahlak Bilgisi — 12. Sınıf (2026)": [
        "DKAB.12.1.1. Kur’an-ı Kerim’in tarihî süreci hakkında bilgi toplayabilme.",
        "DKAB.12.1.2. Kur’an-ı Kerim’in ana konularını ve temel özelliklerini sentezleyebilme.",
        "DKAB.12.1.3. Kur’an-ı Kerim’in anlaşılmasında temel ilkeleri özetleyebilme.",
        "DKAB.12.1.4. Kur’an-ı Kerim’in kültürümüze etkisini yorumlayabilme.",
        "DKAB.12.1.5. İsra suresinin 9. ayetinin mesajlarını anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.12.2.1. İslam’ın aile kurumuna verdiği önemi yorumlayabilme.",
        "DKAB.12.2.2. Aile içi iletişim ve etkileşim sürecini çözümleyebilme.",
        "DKAB.12.2.3. Aile hayatında dikkat edilmesi gereken ahlaki değerleri özetleyebilme.",
        "DKAB.12.2.4. Ahkaf suresinin 15. ayetindeki mesajları anlamak için Kur’an-ı Kerim meallerine başvurabilme.",
        "DKAB.12.3.1. Güncel dinî meselelerin çözümünde temel ilke ve yöntemleri özetleyebilme.",
        "DKAB.12.3.2. Gıda maddeleriyle ilgili meseleleri yorumlayabilme.",
        "DKAB.12.3.3. Bağımlılıkla ilgili meseleleri sorgulayabilme.",
        "DKAB.12.3.4. Günlük hayatla ilgili meseleleri sorgulayabilme.",
        "DKAB.12.3.5. Enam suresinin 151-152. ayetlerinin mesajlarını yorumlayabilme.",
        "DKAB.12.4.1. Tasavvufi düşüncenin oluşum sürecini çözümleyebilme.",
        "DKAB.12.4.2. Tasavvufi düşüncenin ahlaki boyutunu özetleyebilme.",
        "DKAB.12.4.3. Kültürümüzde etkin olan tasavvufi görüşleri irdeleyebilme.",
        "DKAB.12.4.4. Alevilik-Bektaşilikte temel kavramlar ve cem erkânını sentezleyebilme.",
        "DKAB.12.4.5. Hucurat suresinin 10. ayetinin mesajlarını tahlil edebilme.",
        "DKAB.12.5.1. Hinduizm, Budizm, Sihizm, Konfüçyanizm, Taoizm dinlerinin tarihini ve temel özelliklerini özetleyebilme.",
    ],
    "Matematik — 9. Sınıf": [
        "MAT.9.1.1. Gerçek sayıların üslü ve köklü gösterimleri ile yapılan işlemlere dair muhakeme yapabilme.",
        "MAT.9.1.2. Gerçek sayı aralıklarının gösteriminde ve aralıklarla ilgili işlemlerde küme sembol ve işlemlerinden yararlanabilme.",
        "MAT.9.1.3. Farklı sayı kümelerinin özellikleri hakkında muhakeme yapabilme.",
        "MAT.9.1.4. Gerçek sayıların işlem özelliklerini cebirsel olarak ifade etmede analojik akıl yürütebilme.",
        "MAT.9.2.1. Gerçek sayılarda tanımlı doğrusal fonksiyonlar ve mutlak değer fonksiyonlarının nitel özelliklerini inceleyebilme.",
        "MAT.9.2.2. Doğrusal fonksiyonlarla ifade edilebilen denklem ve eşitsizlikler içeren problem çözebilme.",
        "MAT.9.3.1. Algoritma temelli problemlerin çözümünde akış şeması ve sözde kod kullanabilme.",
        "MAT.9.3.2. Mantık bağlaçları ve niceleyicileri içeren önermelerin doğruluk değerlerini belirleyebilme.",
        "MAT.9.4.1. Geometrik dönüşümleri (öteleme, yansıma, dönme) kullanarak eşlik ve benzerlik ilişkilerini açıklayabilme.",
        "MAT.9.4.2. Üçgenlerde eşlik ve benzerlik koşullarını kullanarak problem çözebilme.",
    ],
    "Matematik — 10. Sınıf": [
        "MAT.10.1.1. Sayma stratejilerini (toplama, çarpma, permütasyon, kombinasyon) kullanarak problem çözebilme.",
        "MAT.10.1.2. Binom açılımını yaparak terim ve katsayıları belirleyebilme.",
        "MAT.10.1.3. Basit olayların olasılıklarını hesaplayabilme ve deneysel/teorik olasılığı ilişkilendirebilme.",
        "MAT.10.2.1. Fonksiyon kavramını, bire bir, örten, ters ve bileşke fonksiyon işlemlerini uygulayabilme.",
        "MAT.10.3.1. Polinomlarla toplama, çıkarma, çarpma ve bölme işlemlerini yapabilme.",
        "MAT.10.3.2. Bir polinomu çarpanlarına ayırabilme ve rasyonel ifadeleri sadeleştirebilme.",
        "MAT.10.4.1. İkinci dereceden bir bilinmeyenli denklemleri çözebilme ve kök-katsayı ilişkilerini kullanabilme.",
        "MAT.10.5.1. Çokgenler ve özel dörtgenlerin açı, kenar ve alan özelliklerini problem çözümünde kullanabilme.",
    ],
    "Matematik — 8. Sınıf (LGS)": [
        "M.8.1.1.1. Verilen pozitif tam sayıların pozitif tam sayı çarpanlarını bulur, üslü ifadelerin çarpımı şeklinde yazar.",
        "M.8.1.1.2. İki doğal sayının en büyük ortak bölenini (EBOB) ve en küçük ortak katını (EKOK) hesaplar, problemler çözer.",
        "M.8.1.2.2. Üslü ifadelerle ilgili temel kuralları anlar, birbirine denk ifadeler oluşturur.",
        "M.8.1.3.3. Kareköklü bir ifadeyi a√b şeklinde yazar ve a√b şeklindeki ifadede katsayıyı kök içine alır.",
        "M.8.2.1.2. Cebirsel ifadelerin çarpımını yapar ve özdeşlikleri modellerle açıklar.",
        "M.8.2.2.1. Birinci dereceden bir bilinmeyenli denklemleri çözer ve doğrusal ilişkileri grafikle gösterir.",
        "M.8.3.1.3. Üçgende kenar uzunlukları arasındaki ilişkileri ve Pisagor bağıntısını problem çözümünde kullanır.",
        "M.8.5.1.3. Basit bir olayın olma olasılığını hesaplar.",
    ],
    "Türk Dili ve Edebiyatı — 9. Sınıf": [
        "TDE.9.1.1. Edebiyatın güzel sanatlarla ve diğer bilim dallarıyla ilişkisini açıklar.",
        "TDE.9.1.2. Metinleri yazılış amaçlarına, gerçeklikle ilişkilerine ve anlatım türlerine göre sınıflandırır.",
        "TDE.9.2.1. Hikâyenin yapı unsurlarını (kişi, olay örgüsü, mekân, zaman) metin üzerinde belirler.",
        "TDE.9.2.2. Metindeki anlatıcı ve bakış açısının işlevini değerlendirir.",
        "TDE.9.3.1. Şiirde ahenk unsurlarını (ölçü, kafiye, redif, aliterasyon, asonans) tespit eder.",
        "TDE.9.3.2. Şiirdeki edebî sanatları (teşbih, istiare, mecazımürsel, teşhis) ve anlam etkisini açıklar.",
        "TDE.9.4.1. İsim, sıfat ve zamir türlerinin cümledeki görevlerini belirler.",
        "TDE.9.5.1. Yazım kuralları ve noktalama işaretlerini doğru kullanarak tutarlı bir paragraf yazar.",
    ],
    "Fizik — 9. Sınıf": [
        "FİZ.9.1.1. Fizik biliminin alt dallarını ve diğer disiplinlerle ilişkisini günlük yaşam örnekleriyle açıklar.",
        "FİZ.9.1.2. Temel ve türetilmiş, skaler ve vektörel büyüklükleri sınıflandırarak SI birimleriyle ifade eder.",
        "FİZ.9.2.1. Özkütle kavramını açıklayarak günlük yaşam ve mühendislik uygulamalarıyla ilişkilendirir.",
        "FİZ.9.2.2. Adezyon, kohezyon, yüzey gerilimi ve kılcallık olaylarını örneklerle açıklar.",
        "FİZ.9.3.1. Konum, alınan yol, yer değiştirme, sürat ve hız kavramlarını grafiklerle analiz eder.",
        "FİZ.9.3.2. Newton'un hareket yasalarını kullanarak cisimlerin hareketini yorumlar.",
        "FİZ.9.4.1. İş, enerji ve güç kavramları arasındaki ilişkiyi ve mekanik enerjinin korunumunu açıklar.",
        "FİZ.9.5.1. Isı, sıcaklık, iç enerji ve hâl değişimi kavramlarını hesaplamalarla ilişkilendirir.",
    ],
    "Fen Bilimleri — 8. Sınıf": [
        "F.8.1.1.1. Mevsimlerin oluşumuna yönelik tahminlerde bulunur (eksen eğikliği ve Dünya'nın dolanma hareketi).",
        "F.8.1.2.1. İklim ve hava hareketleri arasındaki farkı açıklar.",
        "F.8.2.1.2. DNA'nın yapısını model üzerinde gösterir ve kendini eşlemesini açıklar.",
        "F.8.2.2.2. Tek karakter çaprazlamaları ile ilgili problemler çözerek sonuçlar hakkında yorum yapar.",
        "F.8.3.1.1. Katı, sıvı ve gaz basıncını etkileyen değişkenleri deneyerek keşfeder.",
        "F.8.4.1.1. Periyodik sistemde grup ve periyotların nasıl oluşturulduğunu açıklar.",
        "F.8.4.2.1. Fiziksel ve kimyasal değişimler arasındaki farkları örneklerle açıklar.",
        "F.8.5.1.1. Basit makinelerin sağladığı avantajları örnekler üzerinden açıklar.",
    ],
    "Tarih — 9. Sınıf": [
        "TAR.9.1.1. Tarih biliminin konusunu, yöntemini ve diğer bilim dallarıyla ilişkisini açıklar.",
        "TAR.9.1.2. Tarihsel olayları kronolojik bağlamda zaman ve takvim sistemleriyle ilişkilendirir.",
        "TAR.9.2.1. Tarih öncesi dönemlerdeki insan yaşamı ve tarım devriminin etkilerini analiz eder.",
        "TAR.9.2.2. İlk Çağ'da Anadolu ve Mezopotamya uygarlıklarının insanlığa katkılarını değerlendirir.",
        "TAR.9.3.1. İlk Türk devletlerinin siyasi, sosyal ve kültürel yapısını (kut, töre, kurultay) açıklar.",
        "TAR.9.4.1. İslamiyet'in doğuşu ve yayılış sürecinin dünya tarihine etkilerini değerlendirir.",
    ],
    "İngilizce — 9. Sınıf": [
        "E9.1.R1. Identifies specific information in texts about personal details, countries, and daily routines.",
        "E9.2.W1. Writes a short paragraph describing their room, house, or neighborhood using prepositions of place.",
        "E9.3.R1. Scans texts about movies, free time activities, and hobbies for specific details.",
        "E9.4.G1. Uses Simple Present Tense and adverbs of frequency accurately in context.",
        "E9.5.W1. Describes people's physical appearance and personality traits in written form.",
        "E9.6.R1. Understands short texts about world heritage, travel, and cultural traditions.",
    ],
}


def kazanim_ara(sorgu="", ders_filtre=""):
    q = normalize_tr_lower(sorgu)
    sonuclar = []
    for ders, liste in MEB_KAZANIM_BANKASI.items():
        if ders_filtre and ders_filtre != "Tümü" and ders != ders_filtre:
            continue
        for k in liste:
            if not q or q in normalize_tr_lower(k) or q in normalize_tr_lower(ders):
                sonuclar.append((ders, k))
    return sonuclar


def idare_ozet_gonder(apps_script_url, raw_kullanici, kullanici_ad, kurum, sinav, sinif_havuzu):
    """
    OYSS SINAV PROGRAMI TAKİP Google Tablosuna bağlı Apps Script Web App'e
    öğretmenin sınav tamamlama özetini gönderir.
    """
    if not apps_script_url or not apps_script_url.startswith("http"):
        raise ValueError("Önce Ayarlar'dan Google Apps Script Web App adresinizi kaydedin.")

    subeler = [s for s in sinav.get("subeler", []) if s in sinif_havuzu]
    formati = sinav.get("formati", "soru_bazli")
    notlar = sinav.get("notlar", {})
    sube_ozetleri = []

    for s in subeler:
        ogr_list = sinif_havuzu[s]
        s_not = notlar.get(s, {})
        giren, girmedi, top_puan = 0, 0, 0
        for o in ogr_list:
            k = s_not.get(o["no"], {})
            if not isinstance(k, dict):
                continue
            if k.get("durum") == "Girmedi":
                girmedi += 1
                continue
            if formati == "soru_bazli":
                sc = k.get("scores", [])
                if any(str(x).strip().isdigit() for x in sc):
                    top_puan += sum(int(x) for x in sc if str(x).strip().isdigit())
                    giren += 1
            else:
                t = str(k.get("tek_not", "")).strip()
                if t.isdigit():
                    top_puan += int(t)
                    giren += 1
        ort = round(top_puan / giren, 1) if giren > 0 else 0.0
        sube_ozetleri.append({
            "sube": s,
            "toplam": len(ogr_list),
            "giren": giren,
            "girmedi": girmedi,
            "ortalama": ort,
        })

    payload = {
        "tarih": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "kullanici": raw_kullanici,
        "ogretmen": kurum.get("ogretmen") or kullanici_ad,
        "okul": kurum.get("okul") or "",
        "ders": sinav.get("ders", ""),
        "sinav": sinav.get("sinav_adi", ""),
        "formati": formati,
        "subeler": sube_ozetleri,
    }

    req = urllib.request.Request(
        apps_script_url.strip(),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "ArslanogluNot/4.0"},
        method="POST",
    )
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, timeout=12, context=ctx) as res:
        yanit = res.read().decode("utf-8", errors="ignore")
    return {"status": "ok", "yanit": yanit, "gonderilen_sube": len(sube_ozetleri)}
