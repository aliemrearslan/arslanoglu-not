import os
import html as html_mod
from datetime import datetime

from PyQt6.QtGui import QTextDocument, QPdfWriter, QPageSize


def _html_pdf_yaz(html_icerik, pdf_yolu):
    doc = QTextDocument()
    doc.setHtml(html_icerik)
    writer = QPdfWriter(pdf_yolu)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    doc.print(writer)


def _egitim_yili_metni():
    simdi = datetime.now()
    if simdi.month >= 9:
        return f"{simdi.year}–{simdi.year + 1}"
    return f"{simdi.year - 1}–{simdi.year}"


def sinav_hazirlik_paketi_uret(kurum, sinav, sorular_detay, hedef_klasor):
    """
    Tek tıkla 4 resmî baskı dosyasını aynı klasörde üretir:
      1_Sinav_Soru_Kitapcigi.pdf
      2_Cevap_Anahtari.pdf
      3_Puanlama_Olcegi_Rubrik.pdf
      4_Mudur_Onay_ve_Uygunluk_Belgesi.pdf
    """
    os.makedirs(hedef_klasor, exist_ok=True)
    esc = html_mod.escape

    okul = esc((kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ").upper())
    ogrt = esc(kurum.get("ogretmen") or "Ders Öğretmeni")
    mudur = esc(kurum.get("mudur") or "Okul Müdürü")
    ders = esc(sinav.get("ders", "Ders"))
    sinav_ad = esc(sinav.get("sinav_adi", "Sınav"))
    egitim_yili = _egitim_yili_metni()
    tarih = datetime.now().strftime("%d.%m.%Y")
    toplam_puan = sum(int(s.get("puan", 0) or 0) for s in sorular_detay)

    # -----------------------------------------------------------------
    # 1. SINAV SORU KİTAPÇIĞI PDF (Başa Okul Adı, Puan Kutuları, Sona Öğretmen Adı)
    # -----------------------------------------------------------------
    soru_bloklari = []
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        metin = esc(s.get("metin") or f"({sno}. soru metni buraya eklenecektir)").replace("\n", "<br>")
        satir_say = max(2, min(14, int(s.get("cevap_satir", 5) or 5)))
        bos_satirlar = "".join(
            "<div style='border-bottom: 1px dotted #B8B2A6; height: 21px;'></div>"
            for _ in range(satir_say)
        )
        gorsel_html = ""
        g_yol = s.get("gorsel_yolu", "")
        if g_yol and os.path.exists(g_yol):
            gorsel_html = f"<div style='margin:6px 0; text-align:center;'><img src='file://{g_yol}' width='260'></div>"

        soru_bloklari.append(f"""
        <div class="q-box">
            <table width="100%" cellspacing="0" cellpadding="0">
                <tr>
                    <td style="border:none; text-align:left; font-weight:bold; font-size:10pt; color:#1F2228;">
                        Soru {sno})
                    </td>
                    <td style="border:none; text-align:right; width:190px;">
                        <span class="puan-badge">{puan} Puan</span>
                        <span class="alindi-badge">Alınan: ____ / {puan}</span>
                    </td>
                </tr>
            </table>
            <div style="margin-top:5px; font-size:9.8pt; line-height:1.45;">{metin}</div>
            {gorsel_html}
            <div style="margin-top:6px;">{bos_satirlar}</div>
        </div>
        """)

    kitapcik_html = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10pt; color: #1F2228; }}
        .ust-baslik {{ text-align: center; border-bottom: 2px solid #2B2E35; padding-bottom: 6px; margin-bottom: 8px; }}
        .ust-baslik h3 {{ margin: 1px; font-size: 10.5pt; }}
        .ust-baslik h2 {{ margin: 2px; font-size: 13pt; }}
        .ust-baslik h4 {{ margin: 2px; font-size: 10pt; font-weight: normal; }}
        .ogr-bilgi {{ width: 100%; border-collapse: collapse; margin-bottom: 12px; }}
        .ogr-bilgi td {{ border: 1.2px solid #2B2E35; padding: 6px 8px; font-size: 9.2pt; }}
        .q-box {{ border: 1px solid #CFC6B5; border-radius: 4px; padding: 9px 11px; margin-bottom: 10px; page-break-inside: avoid; }}
        .puan-badge {{ background: #ECE7DD; border: 1px solid #A8833D; padding: 2px 6px; font-weight: bold; font-size: 8.5pt; }}
        .alindi-badge {{ border: 1px solid #888; padding: 2px 6px; font-size: 8.5pt; margin-left: 4px; }}
        .alt-imza {{ margin-top: 18px; border-top: 1.5px solid #2B2E35; padding-top: 8px; width: 100%; }}
    </style></head><body>
        <div class="ust-baslik">
            <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
            <h2>{okul}</h2>
            <h4><b>{egitim_yili} EĞİTİM-ÖĞRETİM YILI · {ders.upper()} DERSİ {sinav_ad.upper()}</b></h4>
        </div>
        <table class="ogr-bilgi">
            <tr>
                <td width="42%"><b>Adı Soyadı:</b> </td>
                <td width="20%"><b>Sınıf / Şube:</b> </td>
                <td width="18%"><b>Okul No:</b> </td>
                <td width="20%" style="background:#F5F2EB; text-align:center;"><b>ALDIĞI PUAN</b><br><span style="font-size:12pt;">_____ / {toplam_puan}</span></td>
            </tr>
        </table>
        {"".join(soru_bloklari)}
        <table class="alt-imza">
            <tr>
                <td style="border:none; text-align:left; font-size:9pt; color:#555;">Sınav Süresi: 40 Dakika · Başarılar Dilerim.</td>
                <td style="border:none; text-align:right; font-size:9.5pt;"><b>{ogrt}</b><br>Ders Öğretmeni</td>
            </tr>
        </table>
    </body></html>
    """
    yol_kitapcik = os.path.join(hedef_klasor, "1_Sinav_Soru_Kitapcigi.pdf")
    _html_pdf_yaz(kitapcik_html, yol_kitapcik)

    # -----------------------------------------------------------------
    # 2. CEVAP ANAHTARI PDF
    # -----------------------------------------------------------------
    cevap_bloklari = []
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        cevap = esc(s.get("cevap") or "Cevap anahtarı girilmedi.").replace("\n", "<br>")
        ref = esc(s.get("kitap_referans") or "")
        ref_html = f"<div style='font-size:8.5pt; color:#686E7A; margin-top:4px;'><i>Kaynak / Referans: {ref}</i></div>" if ref else ""
        cevap_bloklari.append(f"""
        <div style="border:1px solid #CFC6B5; padding:9px 11px; margin-bottom:9px; page-break-inside:avoid;">
            <div style="font-weight:bold; color:#74561D; margin-bottom:4px;">Soru {sno} Cevabı ({puan} Puan) — {esc(s.get('kazanim', ''))}</div>
            <div style="font-size:9.5pt; line-height:1.45;">{cevap}</div>
            {ref_html}
        </div>
        """)

    cevap_html = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9.8pt; color: #2B2E35; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .imza {{ width: 100%; margin-top: 30px; text-align: center; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{okul}</h2>
        <h4>{ders.upper()} DERSİ {sinav_ad.upper()} — CEVAP ANAHTARI</h4>
        <hr>
        {"".join(cevap_bloklari)}
        <table class="imza">
            <tr>
                <td width="50%"><b>{ogrt}</b><br>Ders Öğretmeni<br><br>İmza</td>
                <td width="50%"><b>{mudur}</b><br>Okul Müdürü<br><br>Uygundur / İmza - Mühür</td>
            </tr>
        </table>
    </body></html>
    """
    yol_cevap = os.path.join(hedef_klasor, "2_Cevap_Anahtari.pdf")
    _html_pdf_yaz(cevap_html, yol_cevap)

    # -----------------------------------------------------------------
    # 3. PUANLAMA ÖLÇEĞİ (DERECELİ RUBRİK) PDF
    # -----------------------------------------------------------------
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

    rubrik_html = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9.5pt; color: #2B2E35; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .data-table {{ width: 100%; margin-top: 12px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #999; padding: 6px; text-align: center; font-size: 9pt; vertical-align: top; }}
        .data-table th {{ background: #ECE7DD; }}
        .imza {{ width: 100%; margin-top: 34px; text-align: center; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{okul}</h2>
        <h4>{ders.upper()} DERSİ {sinav_ad.upper()} — PUANLAMA ÖLÇEĞİ (RUBRİK)</h4>
        <table class="data-table">
            <tr><th width="10%">Soru</th><th width="9%">Puan</th><th width="34%">MEB Kazanımı</th><th width="47%">Adım Adım Puanlama Kriterleri</th></tr>
            {rubrik_rows}
            <tr><td colspan="2"><b>TOPLAM: {toplam_puan} PUAN</b></td><td colspan="2" style="text-align:left;">Kısmi doğru çözümlerde ilgili basamak puanları öğrenciye verilir.</td></tr>
        </table>
        <table class="imza">
            <tr>
                <td width="50%"><b>{ogrt}</b><br>Ders Öğretmeni<br><br>İmza</td>
                <td width="50%"><b>{mudur}</b><br>Okul Müdürü<br><br>Uygundur / İmza - Mühür</td>
            </tr>
        </table>
    </body></html>
    """
    yol_rubrik = os.path.join(hedef_klasor, "3_Puanlama_Olcegi_Rubrik.pdf")
    _html_pdf_yaz(rubrik_html, yol_rubrik)

    # -----------------------------------------------------------------
    # 4. MÜDÜR ONAY VE UYGUNLUK BELGESİ PDF (Sorular + Cevap Özeti + UYGUNDUR)
    # -----------------------------------------------------------------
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

    onay_html = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9.5pt; color: #2B2E35; line-height: 1.45; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .meta {{ width: 100%; border-collapse: collapse; margin-top: 10px; background: #F5F2EB; }}
        .meta td {{ border: 1px solid #CFC6B5; padding: 6px; font-size: 9pt; }}
        .data-table {{ width: 100%; margin-top: 12px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #999; padding: 5px; text-align: center; font-size: 8.8pt; vertical-align: top; }}
        .data-table th {{ background: #ECE7DD; }}
        .uygun-kutu {{ margin-top: 16px; padding: 12px; border: 1.5px solid #2B2E35; background: #FCFBF8; }}
        .imza {{ width: 100%; margin-top: 32px; text-align: center; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{okul}</h2>
        <h4>YAZILI SINAV SORULARI, CEVAP ANAHTARI VE PUANLAMA ÖLÇEĞİ UYGUNLUK BELGESİ</h4>
        <table class="meta">
            <tr>
                <td><b>Eğitim-Öğretim Yılı:</b> {egitim_yili}</td>
                <td><b>Ders:</b> {ders}</td>
                <td><b>Sınav:</b> {sinav_ad}</td>
            </tr>
            <tr>
                <td><b>Ders Öğretmeni:</b> {ogrt}</td>
                <td><b>Soru Sayısı / Toplam Puan:</b> {len(sorular_detay)} Soru / {toplam_puan} Puan</td>
                <td><b>Düzenleme Tarihi:</b> {tarih}</td>
            </tr>
        </table>
        <table class="data-table">
            <tr><th width="8%">Soru</th><th width="9%">Puan</th><th width="40%">Ölçülen MEB Kazanımı</th><th width="43%">Cevap Anahtarı Özeti</th></tr>
            {onay_rows}
        </table>
        <div class="uygun-kutu">
            <b>ONAY VE UYGUNLUK BEYANI:</b><br>
            Yukarıda kazanım dağılımı ve cevap özeti sunulan <b>{ders} — {sinav_ad}</b> yazılı sınav soruları, ekli cevap anahtarı ve dereceli puanlama ölçeği;
            MEB öğretim programına, ölçme-değerlendirme ilkelerine ve ilgili sınıf düzeyi kazanımlarına <b>UYGUNDUR</b>. Sınavın çoğaltılarak uygulanması arz olunur.
        </div>
        <table class="imza">
            <tr>
                <td width="33%"><b>{ogrt}</b><br>Ders Öğretmeni<br><br><br>İmza</td>
                <td width="33%"><b>Zümre Başkanı</b><br>İncelendi / Uygundur<br><br><br>Adı Soyadı - İmza</td>
                <td width="34%"><b>UYGUNDUR</b><br><b>{mudur}</b><br>Okul Müdürü<br><br>İmza - Mühür ({tarih})</td>
            </tr>
        </table>
    </body></html>
    """
    yol_onay = os.path.join(hedef_klasor, "4_Mudur_Onay_ve_Uygunluk_Belgesi.pdf")
    _html_pdf_yaz(onay_html, yol_onay)

    return [yol_kitapcik, yol_cevap, yol_rubrik, yol_onay]
