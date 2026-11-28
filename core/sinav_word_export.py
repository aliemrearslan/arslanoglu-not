"""
Sıfır dış bağımlılıkla (yalnızca Python standart kütüphanesi)
Microsoft Word / Pages / LibreOffice / Google Docs üzerinde tam düzenlenebilir
resmî .docx (OOXML) sınav belgeleri üreten modül.
"""

import os
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape as xml_escape

from core.sinav_kagidi_pdf import duzen_ayarlarini_al, _egitim_yili_metni, tr_upper

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"


def _t(metin):
    return xml_escape(str(metin or ""))


def _run_xml(metin, bold=False, italic=False, size_pt=10.0, color="1F2228", font="Calibri"):
    sz = int(round(float(size_pt) * 2))
    rpr = [f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>']
    if bold:
        rpr.append("<w:b/>")
    if italic:
        rpr.append("<w:i/>")
    if color:
        rpr.append(f'<w:color w:val="{color}"/>')
    rpr.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')

    satirlar = str(metin or "").split("\n")
    parcalar = []
    for idx, sat in enumerate(satirlar):
        if idx > 0:
            parcalar.append("<w:br/>")
        parcalar.append(f'<w:t xml:space="preserve">{_t(sat)}</w:t>')
    return f"<w:r><w:rPr>{''.join(rpr)}</w:rPr>{''.join(parcalar)}</w:r>"


def _p_xml(runs_xml, align="left", before=0, after=80, border_bottom=None, keep_next=False, keep_lines=True, shading=None):
    ppr = []
    if align in ("center", "right", "both"):
        ppr.append(f'<w:jc w:val="{align}"/>')
    if keep_next:
        ppr.append("<w:keepNext/>")
    if keep_lines:
        ppr.append("<w:keepLines/>")
    ppr.append(f'<w:spacing w:before="{int(before)}" w:after="{int(after)}" w:line="260" w:lineRule="auto"/>')
    if border_bottom:
        stil, kalinlik, renk = border_bottom
        ppr.append(
            f'<w:pBdr><w:bottom w:val="{stil}" w:sz="{kalinlik}" w:space="2" w:color="{renk}"/></w:pBdr>'
        )
    if shading:
        ppr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shading}"/>')
    return f"<w:p><w:pPr>{''.join(ppr)}</w:pPr>{runs_xml}</w:p>"


def _tablo_xml(satirlar_hucreler, genislikler_dxa, kenarlik_renk="999999", kenarliksiz=False):
    """
    satirlar_hucreler: list of rows; each row is list of dicts:
      {"runs": xml_str, "align": "left"|"center"|"right", "fill": None|"ECE7DD", "span": 1}
    """
    if kenarliksiz:
        borders = (
            '<w:tblBorders>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            '</w:tblBorders>'
        )
    else:
        borders = (
            '<w:tblBorders>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{kenarlik_renk}"/>'
            f'<w:left w:val="single" w:sz="6" w:space="0" w:color="{kenarlik_renk}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{kenarlik_renk}"/>'
            f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{kenarlik_renk}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{kenarlik_renk}"/>'
            f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{kenarlik_renk}"/>'
            '</w:tblBorders>'
        )

    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in genislikler_dxa)
    top_w = sum(genislikler_dxa)
    tbl_pr = (
        f'<w:tblPr>'
        f'<w:tblW w:w="{top_w}" w:type="dxa"/>'
        f'{borders}'
        '<w:tblCellMar>'
        '<w:top w:w="70" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
        '<w:bottom w:w="70" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
        '</w:tblCellMar>'
        '</w:tblPr>'
    )

    tr_list = []
    for row in satirlar_hucreler:
        tc_list = []
        col_i = 0
        for cell in row:
            span = int(cell.get("span", 1))
            w_cell = sum(genislikler_dxa[col_i:col_i + span])
            col_i += span
            tc_pr = [f'<w:tcW w:w="{w_cell}" w:type="dxa"/>']
            if span > 1:
                tc_pr.append(f'<w:gridSpan w:val="{span}"/>')
            if cell.get("fill"):
                tc_pr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{cell["fill"]}"/>')
            tc_pr.append('<w:vAlign w:val="top"/>')
            ic_p = cell.get("paragraphs_xml")
            if not ic_p:
                ic_p = _p_xml(cell.get("runs", ""), align=cell.get("align", "left"), before=20, after=20)
            tc_list.append(f"<w:tc><w:tcPr>{''.join(tc_pr)}</w:tcPr>{ic_p}</w:tc>")
        tr_list.append(f"<w:tr><w:trPr><w:cantSplit/></w:trPr>{''.join(tc_list)}</w:tr>")

    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(tr_list)}</w:tbl>"


def _gorsel_xml(rid, doc_pr_id, cx_emu=2800000, cy_emu=1800000):
    return (
        "<w:p><w:pPr><w:jc w:val=\"center\"/><w:spacing w:before=\"60\" w:after=\"60\"/></w:pPr>"
        "<w:r><w:drawing>"
        f'<wp:inline distT="0" distB="0" distL="0" distR="0" xmlns:wp="{WP_NS}">'
        f'<wp:extent cx="{cx_emu}" cy="{cy_emu}"/>'
        f'<wp:docPr id="{doc_pr_id}" name="SoruGorseli{doc_pr_id}"/>'
        "<wp:cNvGraphicFramePr>"
        f'<a:graphicFrameLocks xmlns:a="{A_NS}" noChangeAspect="1"/>'
        "</wp:cNvGraphicFramePr>"
        f'<a:graphic xmlns:a="{A_NS}">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic xmlns:pic="{PIC_NS}">'
        "<pic:nvPicPr>"
        f'<pic:cNvPr id="{doc_pr_id}" name="SoruGorseli{doc_pr_id}"/>'
        "<pic:cNvPicPr/>"
        "</pic:nvPicPr>"
        "<pic:blipFill>"
        f'<a:blip r:embed="{rid}" xmlns:r="{R_NS}"/>'
        "<a:stretch><a:fillRect/></a:stretch>"
        "</pic:blipFill>"
        "<pic:spPr>"
        f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx_emu}" cy="{cy_emu}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        "</pic:spPr>"
        "</pic:pic>"
        "</a:graphicData>"
        "</a:graphic>"
        "</wp:inline>"
        "</w:drawing></w:r></w:p>"
    )


def _docx_yaz(dosya_yolu, govde_xml, medya_dosyalari=None):
    """
    medya_dosyalari: list of tuples (rid, filename_in_media, raw_bytes, ext)
    A4 sayfa: 11906 x 16838 twips, 850 twips (~1.5 cm) kenar boşluğu.
    """
    medya_dosyalari = medya_dosyalari or []

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
        "<w:body>"
        f"{govde_xml}"
        '<w:sectPr>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="850" w:right="850" w:bottom="850" w:left="850" w:header="450" w:footer="450" w:gutter="0"/>'
        '</w:sectPr>'
        "</w:body>"
        "</w:document>"
    )

    uzantilar = set(ext.lower().lstrip(".") for _, _, _, ext in medya_dosyalari)
    ek_tipler = []
    if "png" in uzantilar:
        ek_tipler.append('<Default Extension="png" ContentType="image/png"/>')
    if "jpg" in uzantilar or "jpeg" in uzantilar:
        ek_tipler.append('<Default Extension="jpg" ContentType="image/jpeg"/>')
        ek_tipler.append('<Default Extension="jpeg" ContentType="image/jpeg"/>')

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f"{''.join(ek_tipler)}"
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )

    doc_rels_items = "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{fname}"/>'
        for rid, fname, _, _ in medya_dosyalari
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{doc_rels_items}"
        "</Relationships>"
    )

    with zipfile.ZipFile(dosya_yolu, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types.encode("utf-8"))
        zf.writestr("_rels/.rels", root_rels.encode("utf-8"))
        zf.writestr("word/document.xml", document_xml.encode("utf-8"))
        zf.writestr("word/_rels/document.xml.rels", doc_rels.encode("utf-8"))
        for _, fname, raw, _ in medya_dosyalari:
            zf.writestr(f"word/media/{fname}", raw)


def _ust_baslik_bloklari(okul, alt_satir, pt):
    return (
        _p_xml(_run_xml("T.C. MİLLÎ EĞİTİM BAKANLIĞI", bold=True, size_pt=pt + 0.5), align="center", before=0, after=20)
        + _p_xml(_run_xml(okul, bold=True, size_pt=pt + 3.0), align="center", before=0, after=20)
        + _p_xml(
            _run_xml(alt_satir, bold=True, size_pt=pt),
            align="center", before=0, after=120,
            border_bottom=("single", 12, "2B2E35"),
        )
    )


def sinav_word_paketi_uret(kurum, sinav, sorular_detay, hedef_klasor, duzen_ayarlari=None, kitapcik_tipi="", dosya_onek=""):
    """
    4'lü tam düzenlenebilir Microsoft Word (.docx) paketini üretir:
      1_Sinav_Soru_Kitapcigi.docx  (Her sorunun üstünde soluk renkte kazanım + puan kutuları + öğretmen adı)
      2_Cevap_Anahtari.docx
      3_Puanlama_Olcegi_Rubrik.docx
      4_Mudur_Onay_ve_Uygunluk_Belgesi.docx
    """
    os.makedirs(hedef_klasor, exist_ok=True)
    ay = duzen_ayarlarini_al(duzen_ayarlari)
    pt = float(ay["yazi_boyutu"])
    kazanim_goster = bool(ay["kazanim_goster"])
    sure = str(ay.get("sinav_suresi") or "40 Dakika")
    kt = str(kitapcik_tipi or "").strip().upper()
    kt_baslik = f" · KİTAPÇIK TÜRÜ: {kt}" if kt in ("A", "B") else (" · BEP SINAVI" if kt == "BEP" else "")

    okul = tr_upper(kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ")
    ogrt = kurum.get("ogretmen") or "Ders Öğretmeni"
    mudur = kurum.get("mudur") or "Okul Müdürü"
    ders = sinav.get("ders", "Ders")
    ders_ust = tr_upper(ders)
    sinav_ad = sinav.get("sinav_adi", "Sınav")
    sinav_ad_ust = tr_upper(sinav_ad)
    egitim_yili = _egitim_yili_metni()
    tarih = datetime.now().strftime("%d.%m.%Y")
    normal_top = sum(int(s.get("puan", 0) or 0) for s in sorular_detay if not s.get("bonus"))
    toplam_puan = normal_top if normal_top > 0 else sum(int(s.get("puan", 0) or 0) for s in sorular_detay)

    # -----------------------------------------------------------------
    # 1. SINAV SORU KİTAPÇIĞI (.docx)
    # -----------------------------------------------------------------
    parcalar = [
        _ust_baslik_bloklari(
            okul,
            f"{egitim_yili} EĞİTİM-ÖĞRETİM YILI · {ders_ust} DERSİ {sinav_ad_ust}{kt_baslik}",
            pt,
        ),
        _tablo_xml(
            [[
                {"runs": _run_xml("Adı Soyadı: ", bold=True, size_pt=max(8.5, pt - 0.5))},
                {"runs": _run_xml("Sınıf / Şube: ", bold=True, size_pt=max(8.5, pt - 0.5))},
                {"runs": _run_xml("Okul No: ", bold=True, size_pt=max(8.5, pt - 0.5))},
                {
                    "runs": _run_xml(f"ALDIĞI PUAN\n_____ / {toplam_puan}", bold=True, size_pt=max(8.5, pt - 0.3)),
                    "align": "center",
                    "fill": "F5F2EB",
                },
            ]],
            [4300, 2000, 1800, 2106],
            kenarlik_renk="2B2E35",
        ),
        _p_xml(_run_xml("", size_pt=6), before=0, after=60),
    ]

    medya = []
    img_sayac = 0
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        kazanim_txt = (s.get("kazanim") or "").strip()
        metin = s.get("metin") or f"({sno}. soru metni buraya eklenecektir)"
        satir_say = max(1, min(14, int(s.get("cevap_satir", 5) or 5)))

        kutu_p = []
        if kazanim_goster and kazanim_txt:
            kutu_p.append(
                _p_xml(
                    _run_xml(f"Öğrenme Çıktısı / Kazanım: {kazanim_txt}", italic=True, size_pt=max(7.5, pt - 2.0), color="8F939D"),
                    before=20, after=40,
                    border_bottom=("dashed", 4, "E0DBD0"),
                    keep_next=True,
                )
            )

        kutu_p.append(
            _tablo_xml(
                [[
                    {"runs": _run_xml(f"Soru {sno})", bold=True, size_pt=pt + 0.3, color="1F2228")},
                    {
                        "runs": (
                            _run_xml(f"[{'BONUS +' if s.get('bonus') else ''}{puan} Puan]   ", bold=True, size_pt=max(8.0, pt - 1.0), color="74561D")
                            + _run_xml(f"Alınan: ____ / {puan}", size_pt=max(8.0, pt - 1.0), color="555555")
                        ),
                        "align": "right",
                    },
                ]],
                [6000, 4006],
                kenarliksiz=True,
            )
        )
        kutu_p.append(_p_xml(_run_xml(metin, size_pt=pt), before=50, after=70, keep_next=True))

        g_yol = s.get("gorsel_yolu", "")
        if g_yol and os.path.exists(g_yol):
            try:
                ext = os.path.splitext(g_yol)[1].lower().lstrip(".")
                if ext in ("png", "jpg", "jpeg"):
                    img_sayac += 1
                    rid = f"rIdImg{img_sayac}"
                    fname = f"soru_{img_sayac}.{ext}"
                    with open(g_yol, "rb") as f:
                        medya.append((rid, fname, f.read(), ext))
                    kutu_p.append(_gorsel_xml(rid, img_sayac))
            except Exception:
                pass

        for _ in range(satir_say):
            kutu_p.append(
                _p_xml(
                    _run_xml(" ", size_pt=max(8.5, pt - 0.5)),
                    before=60, after=40,
                    border_bottom=("dotted", 4, "BDB7AB"),
                )
            )

        parcalar.append(
            _tablo_xml(
                [[{"paragraphs_xml": "".join(kutu_p)}]],
                [10206],
                kenarlik_renk="CFC6B5",
            )
        )
        parcalar.append(_p_xml(_run_xml("", size_pt=5), before=0, after=int(ay["soru_araligi"]) * 8))

    parcalar.append(
        _tablo_xml(
            [[
                {"runs": _run_xml(f"Sınav Süresi: {sure} · Başarılar Dilerim.", italic=True, size_pt=max(8.5, pt - 0.8), color="555555")},
                {"runs": _run_xml(f"{ogrt}\nDers Öğretmeni", bold=True, size_pt=pt), "align": "right"},
            ]],
            [6200, 4006],
            kenarliksiz=True,
        )
    )

    onek = f"{dosya_onek}_" if dosya_onek else ""
    yol_kitapcik = os.path.join(hedef_klasor, f"{onek}1_Sinav_Soru_Kitapcigi.docx")
    _docx_yaz(yol_kitapcik, "".join(parcalar), medya)

    # -----------------------------------------------------------------
    # 2. CEVAP ANAHTARI (.docx)
    # -----------------------------------------------------------------
    c_parcalar = [
        _ust_baslik_bloklari(okul, f"{ders_ust} DERSİ {sinav_ad_ust} — CEVAP ANAHTARI{kt_baslik}", pt),
    ]
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        kaz = (s.get("kazanim") or "").strip()
        cevap = s.get("cevap") or "Cevap anahtarı girilmedi."
        ref = (s.get("kitap_referans") or "").strip()
        ic = [
            _p_xml(_run_xml(f"Öğrenme Çıktısı / Kazanım: {kaz}", italic=True, size_pt=max(7.5, pt - 2.0), color="8F939D"), before=10, after=30),
            _p_xml(_run_xml(f"Soru {sno} Cevabı ({puan} Puan)", bold=True, size_pt=pt, color="74561D"), before=10, after=40),
            _p_xml(_run_xml(cevap, size_pt=pt), before=10, after=40),
        ]
        if ref:
            ic.append(_p_xml(_run_xml(f"Kaynak / Referans: {ref}", italic=True, size_pt=max(8.0, pt - 1.2), color="686E7A"), before=10, after=20))
        c_parcalar.append(_tablo_xml([[{"paragraphs_xml": "".join(ic)}]], [10206], kenarlik_renk="CFC6B5"))
        c_parcalar.append(_p_xml(_run_xml("", size_pt=4), before=0, after=60))

    c_parcalar.append(
        _tablo_xml(
            [[
                {"runs": _run_xml(f"{ogrt}\nDers Öğretmeni\n\nİmza", bold=True, size_pt=pt), "align": "center"},
                {"runs": _run_xml(f"{mudur}\nOkul Müdürü\n\nUygundur / İmza - Mühür", bold=True, size_pt=pt), "align": "center"},
            ]],
            [5103, 5103],
            kenarliksiz=True,
        )
    )
    yol_cevap = os.path.join(hedef_klasor, f"{onek}2_Cevap_Anahtari.docx")
    _docx_yaz(yol_cevap, "".join(c_parcalar))

    # -----------------------------------------------------------------
    # 3. PUANLAMA ÖLÇEĞİ / RUBRİK (.docx)
    # -----------------------------------------------------------------
    r_satirlar = [[
        {"runs": _run_xml("Soru", bold=True, size_pt=pt - 0.4), "align": "center", "fill": "ECE7DD"},
        {"runs": _run_xml("Puan", bold=True, size_pt=pt - 0.4), "align": "center", "fill": "ECE7DD"},
        {"runs": _run_xml("Öğrenme Çıktısı / Kazanım", bold=True, size_pt=pt - 0.4), "align": "center", "fill": "ECE7DD"},
        {"runs": _run_xml("Adım Adım Puanlama Kriterleri", bold=True, size_pt=pt - 0.4), "align": "center", "fill": "ECE7DD"},
    ]]
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        rubrik = s.get("rubrik") or [{"kriter": "Tam ve doğru çözüm", "puan": puan}]
        k_metin = "\n".join(f"• {r.get('kriter', '')} ({r.get('puan', 0)}p)" for r in rubrik)
        r_satirlar.append([
            {"runs": _run_xml(f"Soru {sno}", bold=True, size_pt=pt - 0.5), "align": "center"},
            {"runs": _run_xml(str(puan), bold=True, size_pt=pt - 0.5), "align": "center"},
            {"runs": _run_xml(s.get("kazanim", ""), size_pt=pt - 0.6)},
            {"runs": _run_xml(k_metin, size_pt=pt - 0.6)},
        ])
    r_satirlar.append([
        {"runs": _run_xml(f"TOPLAM: {toplam_puan} PUAN", bold=True, size_pt=pt - 0.4), "align": "center", "span": 2, "fill": "F5F2EB"},
        {"runs": _run_xml("Kısmi doğru çözümlerde ilgili basamak puanları öğrenciye verilir.", size_pt=pt - 0.6), "span": 2, "fill": "F5F2EB"},
    ])
    r_parcalar = [
        _ust_baslik_bloklari(okul, f"{ders_ust} DERSİ {sinav_ad_ust} — PUANLAMA ÖLÇEĞİ (RUBRİK)", pt),
        _tablo_xml(r_satirlar, [1050, 950, 3600, 4606], kenarlik_renk="999999"),
        _p_xml(_run_xml("", size_pt=8), before=0, after=140),
        _tablo_xml(
            [[
                {"runs": _run_xml(f"{ogrt}\nDers Öğretmeni\n\nİmza", bold=True, size_pt=pt), "align": "center"},
                {"runs": _run_xml(f"{mudur}\nOkul Müdürü\n\nUygundur / İmza - Mühür", bold=True, size_pt=pt), "align": "center"},
            ]],
            [5103, 5103],
            kenarliksiz=True,
        ),
    ]
    yol_rubrik = os.path.join(hedef_klasor, f"{onek}3_Puanlama_Olcegi_Rubrik.docx")
    _docx_yaz(yol_rubrik, "".join(r_parcalar))

    # -----------------------------------------------------------------
    # 4. MÜDÜR ONAY VE UYGUNLUK BELGESİ (.docx)
    # -----------------------------------------------------------------
    o_satirlar = [[
        {"runs": _run_xml("Soru", bold=True, size_pt=pt - 0.5), "align": "center", "fill": "ECE7DD"},
        {"runs": _run_xml("Puan", bold=True, size_pt=pt - 0.5), "align": "center", "fill": "ECE7DD"},
        {"runs": _run_xml("Ölçülen Öğrenme Çıktısı / Kazanım", bold=True, size_pt=pt - 0.5), "align": "center", "fill": "ECE7DD"},
        {"runs": _run_xml("Cevap Anahtarı Özeti", bold=True, size_pt=pt - 0.5), "align": "center", "fill": "ECE7DD"},
    ]]
    for s in sorular_detay:
        sno = s.get("soru_no", 1)
        puan = int(s.get("puan", 10) or 10)
        ozet = (s.get("cevap") or "").strip()
        if len(ozet) > 220:
            ozet = ozet[:217] + "..."
        o_satirlar.append([
            {"runs": _run_xml(f"S{sno}", bold=True, size_pt=pt - 0.6), "align": "center"},
            {"runs": _run_xml(f"{puan}p", bold=True, size_pt=pt - 0.6), "align": "center"},
            {"runs": _run_xml(s.get("kazanim", ""), size_pt=pt - 0.7)},
            {"runs": _run_xml(ozet or "Ekli Cevap Anahtarında", size_pt=pt - 0.7)},
        ])

    o_parcalar = [
        _ust_baslik_bloklari(okul, "YAZILI SINAV SORULARI, CEVAP ANAHTARI VE PUANLAMA ÖLÇEĞİ UYGUNLUK BELGESİ", pt),
        _tablo_xml(
            [
                [
                    {"runs": _run_xml(f"Eğitim-Öğretim Yılı: {egitim_yili}", bold=True, size_pt=pt - 0.5), "fill": "F5F2EB"},
                    {"runs": _run_xml(f"Ders: {ders}", bold=True, size_pt=pt - 0.5), "fill": "F5F2EB"},
                    {"runs": _run_xml(f"Sınav: {sinav_ad}", bold=True, size_pt=pt - 0.5), "fill": "F5F2EB"},
                ],
                [
                    {"runs": _run_xml(f"Ders Öğretmeni: {ogrt}", size_pt=pt - 0.5), "fill": "F5F2EB"},
                    {"runs": _run_xml(f"Soru / Toplam Puan: {len(sorular_detay)} Soru / {toplam_puan} Puan", size_pt=pt - 0.5), "fill": "F5F2EB"},
                    {"runs": _run_xml(f"Tarih: {tarih}", size_pt=pt - 0.5), "fill": "F5F2EB"},
                ],
            ],
            [3402, 3402, 3402],
            kenarlik_renk="CFC6B5",
        ),
        _p_xml(_run_xml("", size_pt=5), before=0, after=60),
        _tablo_xml(o_satirlar, [850, 850, 4100, 4406], kenarlik_renk="999999"),
        _p_xml(_run_xml("", size_pt=6), before=0, after=80),
        _tablo_xml(
            [[{
                "runs": (
                    _run_xml("ONAY VE UYGUNLUK BEYANI:\n", bold=True, size_pt=pt - 0.3)
                    + _run_xml(
                        f"Yukarıda öğrenme çıktısı dağılımı ve cevap özeti sunulan {ders} — {sinav_ad} yazılı sınav soruları, "
                        "ekli cevap anahtarı ve dereceli puanlama ölçeği; MEB öğretim programına, ölçme-değerlendirme ilkelerine "
                        "ve ilgili sınıf düzeyi öğrenme çıktılarına UYGUNDUR. Sınavın çoğaltılarak uygulanması arz olunur.",
                        size_pt=pt - 0.4,
                    )
                ),
                "fill": "FCFBF8",
            }]],
            [10206],
            kenarlik_renk="2B2E35",
        ),
        _p_xml(_run_xml("", size_pt=8), before=0, after=140),
        _tablo_xml(
            [[
                {"runs": _run_xml(f"{ogrt}\nDers Öğretmeni\n\n\nİmza", bold=True, size_pt=pt - 0.3), "align": "center"},
                {"runs": _run_xml("Zümre Başkanı\nİncelendi / Uygundur\n\n\nAdı Soyadı - İmza", bold=True, size_pt=pt - 0.3), "align": "center"},
                {"runs": _run_xml(f"UYGUNDUR\n{mudur}\nOkul Müdürü\n\nİmza - Mühür ({tarih})", bold=True, size_pt=pt - 0.3), "align": "center"},
            ]],
            [3402, 3402, 3402],
            kenarliksiz=True,
        ),
    ]
    yol_onay = os.path.join(hedef_klasor, f"{onek}4_Mudur_Onay_ve_Uygunluk_Belgesi.docx")
    _docx_yaz(yol_onay, "".join(o_parcalar))

    return [yol_kitapcik, yol_cevap, yol_rubrik, yol_onay]
