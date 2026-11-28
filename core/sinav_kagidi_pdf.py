import os
import html as html_mod
from datetime import datetime

from PyQt6.QtGui import QTextDocument, QPdfWriter, QPageSize, QPageLayout
from PyQt6.QtCore import QMarginsF


VARSAYILAN_DUZEN_AYARLARI = {
    "yazi_boyutu": 9.8,
    "soru_araligi": 10,
    "satir_yuksekligi": 21,
    "kazanim_goster": True,
    "sinav_suresi": "40 Dakika",
}


def duzen_ayarlarini_al(duzen_ayarlari=None):
    ayar = dict(VARSAYILAN_DUZEN_AYARLARI)
    if isinstance(duzen_ayarlari, dict):
        ayar.update({k: v for k, v in duzen_ayarlari.items() if v is not None})
    return ayar


def _html_pdf_yaz(html_icerik, pdf_yolu):
    doc = QTextDocument()
    doc.setHtml(html_icerik)
    writer = QPdfWriter(pdf_yolu)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageMargins(QMarginsF(12, 12, 12, 12), QPageLayout.Unit.Millimeter)
    doc.print(writer)


def _egitim_yili_metni():
    simdi = datetime.now()
    if simdi.month >= 9:
        return f"{simdi.year}–{simdi.year + 1}"
    return f"{simdi.year - 1}–{simdi.year}"


def tr_upper(metin):
    return str(metin or "").replace("i", "İ").replace("ı", "I").upper()


def _ortak_meta(kurum, sinav, sorular_detay):
    esc = html_mod.escape
    normal_top = sum(int(s.get("puan", 0) or 0) for s in sorular_detay if not s.get("bonus"))
    bonus_top = sum(int(s.get("puan", 0) or 0) for s in sorular_detay if s.get("bonus"))
    return {
        "okul": esc(tr_upper(kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ")),
        "ogrt": esc(kurum.get("ogretmen") or "Ders Öğretmeni"),
        "mudur": esc(kurum.get("mudur") or "Okul Müdürü"),
        "ders": esc(sinav.get("ders", "Ders")),
        "ders_ust": esc(tr_upper(sinav.get("ders", "Ders"))),
        "sinav_ad": esc(sinav.get("sinav_adi", "Sınav")),
        "sinav_ad_ust": esc(tr_upper(sinav.get("sinav_adi", "Sınav"))),
        "egitim_yili": _egitim_yili_metni(),
        "tarih": datetime.now().strftime("%d.%m.%Y"),
        "toplam_puan": normal_top if normal_top > 0 else sum(int(s.get("puan", 0) or 0) for s in sorular_detay),
        "bonus_puan": bonus_top,
    }


def kitapcik_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari=None, kitapcik_tipi=""):
    """
    1. Sınav Soru Kitapçığı HTML:
    - Başta T.C. MEB + Okul Adı + Sınav başlığı (+ varsa A/B veya BEP rozeti) ve öğrenci bilgi/puan tablosu
    - Her sorunun üstünde SOLUK RENKTE seçili Kazanım / Öğrenme Çıktısı
    - Sağda puan (veya BONUS) ve 'Alınan: ____ / P' kutusu
    - Sonda sınav süresi ve Ders Öğretmeni adı-imzası
    """
    esc = html_mod.escape
    m = _ortak_meta(kurum, sinav, sorular_detay)
    ay = duzen_ayarlarini_al(duzen_ayarlari)
    pt = float(ay["yazi_boyutu"])
    soru_mb = int(ay["soru_araligi"])
    satir_h = int(ay["satir_yuksekligi"])
    kazanim_goster = bool(ay["kazanim_goster"])
    sure = esc(str(ay.get("sinav_suresi") or "40 Dakika"))
    kt = str(kitapcik_tipi or "").strip().upper()
    kt_rozet = ""
    if kt == "BEP":
        kt_rozet = "<div style='margin-top:4px;'><span style='background-color:#E5F0EA; color:#2D6246; border:1px solid #4E8568; padding:2px 10px; font-weight:bold; font-size:9pt;'>BİREYSELLEŞTİRİLMİŞ EĞİTİM PROGRAMI (BEP) SINAVI</span></div>"
    elif kt in ("A", "B"):
        kt_rozet = f"<div style='margin-top:4px;'><span style='background-color:#2F333B; color:#F4E6C3; padding:2px 12px; font-weight:bold; font-size:10pt;'>KİTAPÇIK TÜRÜ: {kt}</span></div>"

    soru_bloklari = []
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        is_bonus = bool(s.get("bonus", False))
        puan_etiket = f"BONUS +{puan} Puan" if is_bonus else f"{puan} Puan"
        kazanim_txt = (s.get("kazanim") or "").strip()
        kazanim_html = ""
        if kazanim_goster and kazanim_txt:
            kazanim_html = (
                f"<div class='kazanim-soluk'>"
                f"Öğrenme Çıktısı / Kazanım: {esc(kazanim_txt)}"
                f"</div>"
            )

        metin = esc(s.get("metin") or f"({sno}. soru metni buraya eklenecektir)").replace("\n", "<br>")
        satir_say = max(1, min(14, int(s.get("cevap_satir", 5) or 5)))
        bos_satirlar_rows = "".join(
            f"<tr><td style='border:none; border-bottom: 1px dotted #B8B2A6; padding-top: {satir_h}px; font-size: 2pt;'>&nbsp;</td></tr>"
            for _ in range(satir_say)
        )
        bos_satirlar = f"<table width='100%' cellspacing='0' cellpadding='0' style='margin-top:4px;'>{bos_satirlar_rows}</table>"
        gorsel_html = ""
        g_yol = s.get("gorsel_yolu", "")
        if g_yol and os.path.exists(g_yol):
            gorsel_html = f"<div style='margin:6px 0; text-align:center;'><img src='file://{g_yol}' width='260'></div>"

        soru_bloklari.append(f"""
        <table width="100%" cellspacing="0" cellpadding="0" style="border: 1px solid #CFC6B5; border-collapse: collapse; margin-bottom: {soru_mb}px; page-break-inside: avoid;">
            <tr>
                <td style="padding: 8px 11px; border: 1px solid #CFC6B5;">
                    {kazanim_html}
                    <table width="100%" cellspacing="0" cellpadding="0">
                        <tr>
                            <td align="left" style="border:none; font-weight:bold; font-size:{pt + 0.2:.1f}pt; color:#1F2228;">
                                Soru {sno})
                            </td>
                            <td align="right" width="230" style="border:none;">
                                <span class="puan-badge">{puan_etiket}</span>
                                <span class="alindi-badge">Alınan: ____ / {puan}</span>
                            </td>
                        </tr>
                    </table>
                    <div style="margin-top:4px; font-size:{pt:.1f}pt; line-height:1.45;">{metin}</div>
                    {gorsel_html}
                    {bos_satirlar}
                </td>
            </tr>
        </table>
        """)

    return f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: {pt:.1f}pt; color: #1F2228; }}
        .ust-baslik {{ text-align: center; border-bottom: 2px solid #2B2E35; padding-bottom: 6px; margin-bottom: 8px; }}
        .ust-baslik h3 {{ margin: 1px; font-size: {pt + 0.5:.1f}pt; }}
        .ust-baslik h2 {{ margin: 2px; font-size: {pt + 3.0:.1f}pt; }}
        .ust-baslik h4 {{ margin: 2px; font-size: {pt:.1f}pt; font-weight: normal; }}
        .ogr-bilgi {{ width: 100%; border-collapse: collapse; margin-bottom: 12px; }}
        .ogr-bilgi td {{ border: 1.2px solid #2B2E35; padding: 6px 8px; font-size: {max(8.2, pt - 0.6):.1f}pt; }}
        .kazanim-soluk {{ font-size: {max(7.2, pt - 2.1):.1f}pt; color: #90949E; font-style: italic; margin-bottom: 4px; padding-bottom: 3px; border-bottom: 1px dashed #E6E1D6; line-height: 1.25; }}
        .puan-badge {{ background-color: #ECE7DD; padding: 2px 6px; font-weight: bold; font-size: {max(7.8, pt - 1.3):.1f}pt; color: #74561D; }}
        .alindi-badge {{ font-size: {max(7.8, pt - 1.3):.1f}pt; color: #555555; }}
    </style></head><body>
        <div class="ust-baslik">
            <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
            <h2>{m['okul']}</h2>
            <h4><b>{m['egitim_yili']} EĞİTİM-ÖĞRETİM YILI · {m['ders_ust']} DERSİ {m['sinav_ad_ust']}</b></h4>
            {kt_rozet}
        </div>
        <table width="100%" class="ogr-bilgi">
            <tr>
                <td width="42%"><b>Adı Soyadı:</b> </td>
                <td width="20%"><b>Sınıf / Şube:</b> </td>
                <td width="18%"><b>Okul No:</b> </td>
                <td width="20%" align="center" style="background-color:#F5F2EB;"><b>ALDIĞI PUAN</b><br><span style="font-size:{pt + 1.8:.1f}pt;">_____ / {m['toplam_puan']}</span></td>
            </tr>
        </table>
        {"".join(soru_bloklari)}
        <table width="100%" cellspacing="0" cellpadding="0" style="margin-top: 14px; border-top: 1.5px solid #2B2E35; page-break-inside: avoid;">
            <tr>
                <td width="60%" align="left" style="border:none; padding-top: 8px; font-size:{max(8.2, pt - 0.8):.1f}pt; color:#555555;">Sınav Süresi: {sure} · Başarılar Dilerim.</td>
                <td width="40%" align="right" style="border:none; padding-top: 8px; font-size:{pt:.1f}pt;"><b>{m['ogrt']}</b><br>Ders Öğretmeni</td>
            </tr>
        </table>
    </body></html>
    """


def cevap_anahtari_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari=None, kitapcik_tipi=""):
    esc = html_mod.escape
    m = _ortak_meta(kurum, sinav, sorular_detay)
    ay = duzen_ayarlarini_al(duzen_ayarlari)
    pt = float(ay["yazi_boyutu"])
    kt = str(kitapcik_tipi or "").strip().upper()
    kt_ek = f" ({kt} KİTAPÇIĞI)" if kt in ("A", "B") else (" (BEP)" if kt == "BEP" else "")

    cevap_bloklari = []
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        a_ref = f" [A Kitapçığı S{s['a_soru_no']}]" if kt == "B" and s.get("a_soru_no") else ""
        puan = int(s.get("puan", 10) or 10)
        cevap = esc(s.get("cevap") or "Cevap anahtarı girilmedi.").replace("\n", "<br>")
        ref = esc(s.get("kitap_referans") or "")
        ref_html = f"<div style='font-size:{max(7.6, pt - 1.3):.1f}pt; color:#686E7A; margin-top:4px;'><i>Kaynak / Referans: {ref}</i></div>" if ref else ""
        kaz = esc(s.get("kazanim", ""))
        cevap_bloklari.append(f"""
        <div style="border:1px solid #CFC6B5; padding:9px 11px; margin-bottom:9px; page-break-inside:avoid;">
            <div style="font-size:{max(7.4, pt - 2.0):.1f}pt; color:#8A8E99; font-style:italic; margin-bottom:3px;">Öğrenme Çıktısı / Kazanım: {kaz}</div>
            <div style="font-weight:bold; color:#74561D; margin-bottom:4px;">Soru {sno} Cevabı ({puan} Puan){a_ref}</div>
            <div style="font-size:{pt:.1f}pt; line-height:1.45;">{cevap}</div>
            {ref_html}
        </div>
        """)

    return f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: {pt:.1f}pt; color: #2B2E35; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .imza {{ width: 100%; margin-top: 28px; text-align: center; page-break-inside: avoid; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{m['okul']}</h2>
        <h4>{m['ders_ust']} DERSİ {m['sinav_ad_ust']} — CEVAP ANAHTARI{kt_ek}</h4>
        <hr>
        {"".join(cevap_bloklari)}
        <table class="imza">
            <tr>
                <td width="50%"><b>{m['ogrt']}</b><br>Ders Öğretmeni<br><br>İmza</td>
                <td width="50%"><b>{m['mudur']}</b><br>Okul Müdürü<br><br>Uygundur / İmza - Mühür</td>
            </tr>
        </table>
    </body></html>
    """


def rubrik_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari=None):
    esc = html_mod.escape
    m = _ortak_meta(kurum, sinav, sorular_detay)
    ay = duzen_ayarlarini_al(duzen_ayarlari)
    pt = max(8.5, float(ay["yazi_boyutu"]) - 0.3)

    rubrik_rows = ""
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        rubrik = s.get("rubrik") or [{"kriter": "Tam ve doğru çözüm", "puan": puan}]
        kriter_html = "<br>".join(f"• {esc(str(r.get('kriter', '')))} (<b>{r.get('puan', 0)}p</b>)" for r in rubrik)
        rubrik_rows += (
            f"<tr><td><b>Soru {sno}</b></td><td><b>{puan}</b></td>"
            f"<td style='text-align:left;'>{esc(s.get('kazanim', ''))}</td>"
            f"<td style='text-align:left;'>{kriter_html}</td></tr>"
        )

    return f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: {pt:.1f}pt; color: #2B2E35; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .data-table {{ width: 100%; margin-top: 12px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #999; padding: 6px; text-align: center; font-size: {max(8.0, pt - 0.5):.1f}pt; vertical-align: top; }}
        .data-table th {{ background: #ECE7DD; }}
        .imza {{ width: 100%; margin-top: 30px; text-align: center; page-break-inside: avoid; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{m['okul']}</h2>
        <h4>{m['ders_ust']} DERSİ {m['sinav_ad_ust']} — PUANLAMA ÖLÇEĞİ (RUBRİK)</h4>
        <table class="data-table">
            <tr><th width="10%">Soru</th><th width="9%">Puan</th><th width="34%">Öğrenme Çıktısı / Kazanım</th><th width="47%">Adım Adım Puanlama Kriterleri</th></tr>
            {rubrik_rows}
            <tr><td colspan="2"><b>TOPLAM: {m['toplam_puan']} PUAN</b></td><td colspan="2" style="text-align:left;">Kısmi doğru çözümlerde ilgili basamak puanları öğrenciye verilir.</td></tr>
        </table>
        <table class="imza">
            <tr>
                <td width="50%"><b>{m['ogrt']}</b><br>Ders Öğretmeni<br><br>İmza</td>
                <td width="50%"><b>{m['mudur']}</b><br>Okul Müdürü<br><br>Uygundur / İmza - Mühür</td>
            </tr>
        </table>
    </body></html>
    """


def mudur_onay_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari=None):
    esc = html_mod.escape
    m = _ortak_meta(kurum, sinav, sorular_detay)
    ay = duzen_ayarlarini_al(duzen_ayarlari)
    pt = max(8.5, float(ay["yazi_boyutu"]) - 0.3)

    onay_rows = ""
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        cevap_ozet = (s.get("cevap") or "").strip()
        if len(cevap_ozet) > 220:
            cevap_ozet = cevap_ozet[:217] + "..."
        onay_rows += (
            f"<tr><td><b>S{sno}</b></td><td><b>{puan}p</b></td>"
            f"<td style='text-align:left;'>{esc(s.get('kazanim', ''))}</td>"
            f"<td style='text-align:left;'>{esc(cevap_ozet or 'Ekli Cevap Anahtarında')}</td></tr>"
        )

    return f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: {pt:.1f}pt; color: #2B2E35; line-height: 1.45; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .meta {{ width: 100%; border-collapse: collapse; margin-top: 10px; background: #F5F2EB; }}
        .meta td {{ border: 1px solid #CFC6B5; padding: 6px; font-size: {max(8.0, pt - 0.5):.1f}pt; }}
        .data-table {{ width: 100%; margin-top: 12px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #999; padding: 5px; text-align: center; font-size: {max(7.8, pt - 0.7):.1f}pt; vertical-align: top; }}
        .data-table th {{ background: #ECE7DD; }}
        .uygun-kutu {{ margin-top: 16px; padding: 12px; border: 1.5px solid #2B2E35; background: #FCFBF8; page-break-inside: avoid; }}
        .imza {{ width: 100%; margin-top: 28px; text-align: center; page-break-inside: avoid; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{m['okul']}</h2>
        <h4>YAZILI SINAV SORULARI, CEVAP ANAHTARI VE PUANLAMA ÖLÇEĞİ UYGUNLUK BELGESİ</h4>
        <table class="meta">
            <tr>
                <td><b>Eğitim-Öğretim Yılı:</b> {m['egitim_yili']}</td>
                <td><b>Ders:</b> {m['ders']}</td>
                <td><b>Sınav:</b> {m['sinav_ad']}</td>
            </tr>
            <tr>
                <td><b>Ders Öğretmeni:</b> {m['ogrt']}</td>
                <td><b>Soru Sayısı / Toplam Puan:</b> {len(sorular_detay)} Soru / {m['toplam_puan']} Puan</td>
                <td><b>Düzenleme Tarihi:</b> {m['tarih']}</td>
            </tr>
        </table>
        <table class="data-table">
            <tr><th width="8%">Soru</th><th width="9%">Puan</th><th width="40%">Ölçülen Öğrenme Çıktısı / Kazanım</th><th width="43%">Cevap Anahtarı Özeti</th></tr>
            {onay_rows}
        </table>
        <div class="uygun-kutu">
            <b>ONAY VE UYGUNLUK BEYANI:</b><br>
            Yukarıda kazanım dağılımı ve cevap özeti sunulan <b>{m['ders']} — {m['sinav_ad']}</b> yazılı sınav soruları, ekli cevap anahtarı ve dereceli puanlama ölçeği;
            MEB öğretim programına, ölçme-değerlendirme ilkelerine ve ilgili sınıf düzeyi öğrenme çıktılarına <b>UYGUNDUR</b>. Sınavın çoğaltılarak uygulanması arz olunur.
        </div>
        <table class="imza">
            <tr>
                <td width="33%"><b>{m['ogrt']}</b><br>Ders Öğretmeni<br><br><br>İmza</td>
                <td width="33%"><b>Zümre Başkanı</b><br>İncelendi / Uygundur<br><br><br>Adı Soyadı - İmza</td>
                <td width="34%"><b>UYGUNDUR</b><br><b>{m['mudur']}</b><br>Okul Müdürü<br><br>İmza - Mühür ({m['tarih']})</td>
            </tr>
        </table>
    </body></html>
    """


def sinav_hazirlik_paketi_uret(kurum, sinav, sorular_detay, hedef_klasor, duzen_ayarlari=None):
    """
    Tek tıkla 4 resmî baskı PDF dosyasını aynı klasörde üretir:
      1_Sinav_Soru_Kitapcigi.pdf
      2_Cevap_Anahtari.pdf
      3_Puanlama_Olcegi_Rubrik.pdf
      4_Mudur_Onay_ve_Uygunluk_Belgesi.pdf
    """
    os.makedirs(hedef_klasor, exist_ok=True)
    yol_kitapcik = os.path.join(hedef_klasor, "1_Sinav_Soru_Kitapcigi.pdf")
    yol_cevap = os.path.join(hedef_klasor, "2_Cevap_Anahtari.pdf")
    yol_rubrik = os.path.join(hedef_klasor, "3_Puanlama_Olcegi_Rubrik.pdf")
    yol_onay = os.path.join(hedef_klasor, "4_Mudur_Onay_ve_Uygunluk_Belgesi.pdf")

    _html_pdf_yaz(kitapcik_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari), yol_kitapcik)
    _html_pdf_yaz(cevap_anahtari_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari), yol_cevap)
    _html_pdf_yaz(rubrik_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari), yol_rubrik)
    _html_pdf_yaz(mudur_onay_html_uret(kurum, sinav, sorular_detay, duzen_ayarlari), yol_onay)
    return [yol_kitapcik, yol_cevap, yol_rubrik, yol_onay]


def ab_kitapcigi_pdf_paketi_uret(kurum, sinav, a_sorular, b_sorular, hedef_klasor, duzen_ayarlari=None):
    """Kopya önleyici A & B Kitapçıkları + A/B Cevap Anahtarları (4 PDF)."""
    os.makedirs(hedef_klasor, exist_ok=True)
    y_a = os.path.join(hedef_klasor, "1_A_Kitapcigi_Sorular.pdf")
    y_b = os.path.join(hedef_klasor, "2_B_Kitapcigi_Sorular.pdf")
    y_ca = os.path.join(hedef_klasor, "3_A_Kitapcigi_Cevap_Anahtari.pdf")
    y_cb = os.path.join(hedef_klasor, "4_B_Kitapcigi_Cevap_Anahtari.pdf")
    _html_pdf_yaz(kitapcik_html_uret(kurum, sinav, a_sorular, duzen_ayarlari, kitapcik_tipi="A"), y_a)
    _html_pdf_yaz(kitapcik_html_uret(kurum, sinav, b_sorular, duzen_ayarlari, kitapcik_tipi="B"), y_b)
    _html_pdf_yaz(cevap_anahtari_html_uret(kurum, sinav, a_sorular, duzen_ayarlari, kitapcik_tipi="A"), y_ca)
    _html_pdf_yaz(cevap_anahtari_html_uret(kurum, sinav, b_sorular, duzen_ayarlari, kitapcik_tipi="B"), y_cb)
    return [y_a, y_b, y_ca, y_cb]


def bep_sinav_pdf_uret(kurum, sinav, bep_sorular, hedef_klasor, duzen_ayarlari=None):
    """BEP öğrencileri için büyük puntolu ve ferah PDF soru kitapçığı + cevap anahtarı."""
    os.makedirs(hedef_klasor, exist_ok=True)
    bep_duzen = duzen_ayarlarini_al(duzen_ayarlari)
    bep_duzen["yazi_boyutu"] = max(11.0, float(bep_duzen.get("yazi_boyutu", 9.8)))
    bep_duzen["satir_yuksekligi"] = max(24, int(bep_duzen.get("satir_yuksekligi", 21)))
    y_s = os.path.join(hedef_klasor, "BEP_Sinav_Soru_Kitapcigi.pdf")
    y_c = os.path.join(hedef_klasor, "BEP_Cevap_Anahtari.pdf")
    _html_pdf_yaz(kitapcik_html_uret(kurum, sinav, bep_sorular, bep_duzen, kitapcik_tipi="BEP"), y_s)
    _html_pdf_yaz(cevap_anahtari_html_uret(kurum, sinav, bep_sorular, bep_duzen, kitapcik_tipi="BEP"), y_c)
    return [y_s, y_c]
