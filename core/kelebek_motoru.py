import os
import random
import html as html_mod
from collections import deque
from datetime import datetime

from PyQt6.QtGui import QTextDocument, QPdfWriter, QPageSize


def _html_pdf_yaz(html_icerik, pdf_yolu):
    doc = QTextDocument()
    doc.setHtml(html_icerik)
    writer = QPdfWriter(pdf_yolu)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    doc.print(writer)


def kelebek_dagit(secili_subeler, sinif_havuzu, salon_kapasiteleri, karistir_tohum=None):
    """
    Aynı şubeden öğrencilerin yan yana gelmesini en aza indiren karma Kelebek oturma algoritması.
    salon_kapasiteleri: [("Salon 1 (9-A Dersliği)", 24), ("Salon 2", 24), ...]
    """
    rng = random.Random(karistir_tohum)
    kuyruklar = {}
    for sube in secili_subeler:
        ogr_list = [dict(o, sube=sube) for o in sinif_havuzu.get(sube, [])]
        rng.shuffle(ogr_list)
        if ogr_list:
            kuyruklar[sube] = deque(ogr_list)

    # En kalabalık şubeden başlayarak aynı şubenin ardışık gelmesini önleyen yuvarlak dağıtım
    sirali_havuz = []
    son_sube = None
    while any(kuyruklar.values()):
        adaylar = sorted(
            [s for s, q in kuyruklar.items() if len(q) > 0],
            key=lambda s: (s == son_sube, -len(kuyruklar[s]), s)
        )
        secilen = adaylar[0]
        sirali_havuz.append(kuyruklar[secilen].popleft())
        son_sube = secilen

    # Salonlara sırayla yerleştir
    salon_planlari = []
    imlec = 0
    for salon_ad, kap in salon_kapasiteleri:
        kap = max(1, int(kap))
        salon_ogrenciler = []
        for sira_no in range(1, kap + 1):
            if imlec >= len(sirali_havuz):
                break
            ogr = dict(sirali_havuz[imlec])
            ogr["sira_no"] = sira_no
            salon_ogrenciler.append(ogr)
            imlec += 1
        if salon_ogrenciler:
            salon_planlari.append({"salon_adi": salon_ad, "kapasite": kap, "ogrenciler": salon_ogrenciler})

    # Kapasite yetmezse kalanları ek salona koy (veri kaybı olmasın)
    if imlec < len(sirali_havuz):
        kalan = []
        for idx, ogr in enumerate(sirali_havuz[imlec:], 1):
            o = dict(ogr)
            o["sira_no"] = idx
            kalan.append(o)
        salon_planlari.append({"salon_adi": "Ek Salon (Taşan Öğrenciler)", "kapasite": len(kalan), "ogrenciler": kalan})

    return salon_planlari


def kelebek_pdf_paketi_uret(kurum, sinav_baslik, salon_planlari, hedef_klasor):
    """Salon Yoklama/İmza, Kapı Listesi ve Görsel Oturma Planı PDF'lerini tek klasörde üretir."""
    os.makedirs(hedef_klasor, exist_ok=True)
    esc = html_mod.escape
    okul = esc((kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ").upper())
    mudur = esc(kurum.get("mudur") or "")
    tarih = datetime.now().strftime("%d.%m.%Y")
    baslik = esc(sinav_baslik)

    # 1. Salon Yoklama ve İmza Listeleri
    yoklama_sayfalari = []
    for idx, salon in enumerate(salon_planlari):
        pb = "page-break-before: always;" if idx > 0 else ""
        rows = ""
        for o in salon["ogrenciler"]:
            rows += (
                f"<tr><td><b>{o['sira_no']}</b></td><td>{esc(o['sube'])}</td><td>{esc(o['no'])}</td>"
                f"<td style='text-align:left;'>{esc(o['ad_soyad'])}</td><td></td></tr>"
            )
        yoklama_sayfalari.append(f"""
        <div style="{pb}">
            <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI — {okul}</h3>
            <h4>ORTAK SINAV SALON YOKLAMA VE İMZA LİSTESİ</h4>
            <p style="text-align:center;"><b>Sınav:</b> {baslik} &nbsp;|&nbsp; <b>Salon:</b> {esc(salon['salon_adi'])} &nbsp;|&nbsp; <b>Öğrenci:</b> {len(salon['ogrenciler'])} &nbsp;|&nbsp; <b>Tarih:</b> {tarih}</p>
            <table class="data-table">
                <tr><th width="10%">Sıra</th><th width="14%">Şube</th><th width="16%">Okul No</th><th width="40%">Adı Soyadı</th><th width="20%">Öğrenci İmza</th></tr>
                {rows}
            </table>
            <table style="width:100%; margin-top:28px; text-align:center; font-size:9.5pt;">
                <tr><td width="50%"><b>Salon Gözetmeni</b><br><br>Adı Soyadı / İmza</td><td width="50%"><b>{mudur}</b><br>Okul Müdürü</td></tr>
            </table>
        </div>
        """)

    yoklama_html = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9.5pt; color: #2B2E35; }}
        h3, h4 {{ text-align: center; margin: 2px; }}
        .data-table {{ width: 100%; margin-top: 10px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #999; padding: 5px; text-align: center; font-size: 9pt; }}
        .data-table th {{ background: #ECE7DD; }}
    </style></head><body>{"".join(yoklama_sayfalari)}</body></html>
    """
    yoklama_yol = os.path.join(hedef_klasor, "1_Salon_Yoklama_Imza_Listeleri.pdf")
    _html_pdf_yaz(yoklama_html, yoklama_yol)

    # 2. Salon Kapı Listeleri (Büyük Punto)
    kapi_sayfalari = []
    for idx, salon in enumerate(salon_planlari):
        pb = "page-break-before: always;" if idx > 0 else ""
        rows = ""
        for o in salon["ogrenciler"]:
            rows += f"<tr><td><b>{o['sira_no']}</b></td><td><b>{esc(o['sube'])}</b></td><td>{esc(o['no'])}</td><td style='text-align:left;'>{esc(o['ad_soyad'])}</td></tr>"
        kapi_sayfalari.append(f"""
        <div style="{pb}">
            <div style="text-align:center; font-size:16pt; font-weight:bold; color:#74561D; border:2px solid #A8833D; padding:8px; background:#F5F2EB;">
                {esc(salon['salon_adi']).upper()} — KAPI LİSTESİ
            </div>
            <p style="text-align:center; font-size:10.5pt; margin:6px 0;"><b>{okul}</b> · {baslik} ({tarih})</p>
            <table class="data-table">
                <tr><th width="12%">Sıra No</th><th width="16%">Şube</th><th width="20%">Okul No</th><th width="52%">Adı Soyadı</th></tr>
                {rows}
            </table>
        </div>
        """)
    kapi_html = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10pt; color: #2B2E35; }}
        .data-table {{ width: 100%; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #999; padding: 6px; text-align: center; }}
        .data-table th {{ background: #ECE7DD; }}
    </style></head><body>{"".join(kapi_sayfalari)}</body></html>
    """
    kapi_yol = os.path.join(hedef_klasor, "2_Salon_Kapi_Listeleri.pdf")
    _html_pdf_yaz(kapi_html, kapi_yol)

    # 3. Görsel Kelebek Oturma Planı (Çift Sıralı Düzen)
    plan_sayfalari = []
    for idx, salon in enumerate(salon_planlari):
        pb = "page-break-before: always;" if idx > 0 else ""
        ogrler = salon["ogrenciler"]
        grid_rows = ""
        for i in range(0, len(ogrler), 2):
            sol = ogrler[i]
            sag = ogrler[i + 1] if i + 1 < len(ogrler) else None
            sol_cell = f"<b>Sıra {sol['sira_no']}</b> [{esc(sol['sube'])}]<br>{esc(sol['no'])} — {esc(sol['ad_soyad'])}"
            sag_cell = f"<b>Sıra {sag['sira_no']}</b> [{esc(sag['sube'])}]<br>{esc(sag['no'])} — {esc(sag['ad_soyad'])}" if sag else "<i>Boş</i>"
            grid_rows += f"<tr><td width='48%' style='background:#FCFBF8;'>{sol_cell}</td><td width='4%' style='border:none; background:#fff;'></td><td width='48%' style='background:#FCFBF8;'>{sag_cell}</td></tr>"
        plan_sayfalari.append(f"""
        <div style="{pb}">
            <h3 style="text-align:center;">{esc(salon['salon_adi']).upper()} — KELEBEK OTURMA PLANI</h3>
            <p style="text-align:center; font-size:9.5pt;">{okul} · {baslik}</p>
            <div style="text-align:center; background:#2F333B; color:#F4E6C3; padding:6px; font-weight:bold; margin-bottom:10px;">TAHTA / ÖĞRETMEN MASASI</div>
            <table class="grid-table">{grid_rows}</table>
        </div>
        """)
    plan_html = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9pt; color: #2B2E35; }}
        .grid-table {{ width: 100%; border-collapse: separate; border-spacing: 4px; }}
        .grid-table td {{ border: 1.5px solid #CFC6B5; padding: 7px; text-align: center; }}
    </style></head><body>{"".join(plan_sayfalari)}</body></html>
    """
    plan_yol = os.path.join(hedef_klasor, "3_Kelebek_Oturma_Planlari.pdf")
    _html_pdf_yaz(plan_html, plan_yol)

    return [yoklama_yol, kapi_yol, plan_yol]


# =====================================================================
# PERFORMANS / PROJE RUBRİK HESAPLAYICI
# =====================================================================
VARSAYILAN_PERFORMANS_KRITERLERI = [
    {"ad": "Derse Hazırlık & Araç-Gereç", "maks": 20},
    {"ad": "Ders İçi Aktif Katılım", "maks": 25},
    {"ad": "Ödev / Uygulama Tamamlama", "maks": 25},
    {"ad": "Sorumluluk & İş Birliği", "maks": 15},
    {"ad": "Düzen, Sunum ve Özgünlük", "maks": 15},
]
