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


def not_dilimi_hesapla(puanlar):
    """MEB 5'lik başarı dilimleri (0-49, 50-59, 60-69, 70-84, 85-100)."""
    dilimler = [
        {"ad": "0–49 (Başarısız)", "min": 0, "max": 49, "renk": "#B96363", "sayi": 0},
        {"ad": "50–59 (Geçer)", "min": 50, "max": 59, "renk": "#C49A45", "sayi": 0},
        {"ad": "60–69 (Orta)", "min": 60, "max": 69, "renk": "#8B9D63", "sayi": 0},
        {"ad": "70–84 (İyi / Teşekkür)", "min": 70, "max": 84, "renk": "#5278A3", "sayi": 0},
        {"ad": "85–100 (Pekiyi / Takdir)", "min": 85, "max": 100, "renk": "#4E8568", "sayi": 0},
    ]
    for p in puanlar:
        p_int = max(0, min(100, int(round(p))))
        for d in dilimler:
            if d["min"] <= p_int <= d["max"]:
                d["sayi"] += 1
                break
    toplam = len(puanlar)
    for d in dilimler:
        d["yuzde"] = (d["sayi"] / toplam * 100.0) if toplam > 0 else 0.0
    return dilimler


def _cubuk_html(yuzde, renk):
    """Qt QTextDocument uyumlu net yatay çubuk grafiği (matplotlib gerektirmez)."""
    genislik = max(0, min(100, int(round(yuzde))))
    kalan = 100 - genislik
    return (
        f"<table width='100%' cellspacing='0' cellpadding='0' style='border:1px solid #DDD6C7; background:#F5F2EB;'>"
        f"<tr>"
        f"<td width='{genislik}%' style='background:{renk}; height:11px; border:none; padding:0;'></td>"
        f"<td width='{kalan}%' style='background:#F5F2EB; height:11px; border:none; padding:0;'></td>"
        f"</tr></table>"
    )


def _sube_istatistik_hesapla(sinav, sube_adi, ogrenciler, kazanimlar):
    formati = sinav.get("formati", "soru_bazli")
    s_not = sinav.get("notlar", {}).get(sube_adi, {})
    giren_puanlar = []
    girmeyenler = []
    soru_toplamlari = [0] * len(kazanimlar)
    ogr_detay = []

    for o in ogrenciler:
        no = o["no"]
        ad = o["ad_soyad"]
        kayit = s_not.get(no, {})
        durum = kayit.get("durum", "Girdi") if isinstance(kayit, dict) else "Girdi"

        if durum == "Girmedi":
            girmeyenler.append({"no": no, "ad_soyad": ad, "sube": sube_adi})
            ogr_detay.append({"no": no, "ad_soyad": ad, "durum": "Girmedi", "toplam": None, "scores": []})
            continue

        if formati == "soru_bazli":
            sc_raw = kayit.get("scores", []) if isinstance(kayit, dict) else []
            girildi = any(str(x).strip().isdigit() for x in sc_raw)
            if not girildi:
                ogr_detay.append({"no": no, "ad_soyad": ad, "durum": "Bekliyor", "toplam": None, "scores": []})
                continue
            sc_int = []
            top = 0
            for idx_s in range(len(kazanimlar)):
                v_s = str(sc_raw[idx_s]).strip() if idx_s < len(sc_raw) else ""
                iv = int(v_s) if v_s.isdigit() else 0
                sc_int.append(iv)
                soru_toplamlari[idx_s] += iv
                top += iv
            giren_puanlar.append(top)
            ogr_detay.append({"no": no, "ad_soyad": ad, "durum": "Girdi", "toplam": top, "scores": sc_int})
        else:
            t_val = str(kayit.get("tek_not", "")).strip() if isinstance(kayit, dict) else ""
            if not t_val.isdigit():
                ogr_detay.append({"no": no, "ad_soyad": ad, "durum": "Bekliyor", "toplam": None, "scores": []})
                continue
            iv = int(t_val)
            giren_puanlar.append(iv)
            ogr_detay.append({"no": no, "ad_soyad": ad, "durum": "Girdi", "toplam": iv, "scores": [iv]})

    giren = len(giren_puanlar)
    ort = (sum(giren_puanlar) / giren) if giren > 0 else 0.0
    en_yuksek = max(giren_puanlar) if giren_puanlar else 0
    en_dusuk = min(giren_puanlar) if giren_puanlar else 0
    gecen = sum(1 for p in giren_puanlar if p >= 50)
    gecme_orani = (gecen / giren * 100.0) if giren > 0 else 0.0

    kazanim_analiz = []
    for idx_s, k in enumerate(kazanimlar):
        p_maks = k.get("puan", 10) or 10
        yuzde = (soru_toplamlari[idx_s] / (giren * p_maks) * 100.0) if giren > 0 else 0.0
        kazanim_analiz.append({
            "soru_no": k.get("soru_no", idx_s + 1),
            "puan": p_maks,
            "kazanim": str(k.get("kazanim", f"Kazanım {idx_s + 1}")),
            "yuzde": yuzde,
        })

    return {
        "sube": sube_adi,
        "toplam_ogr": len(ogrenciler),
        "giren": giren,
        "girmeyenler": girmeyenler,
        "ortalama": ort,
        "en_yuksek": en_yuksek,
        "en_dusuk": en_dusuk,
        "gecen": gecen,
        "gecme_orani": gecme_orani,
        "dilimler": not_dilimi_hesapla(giren_puanlar),
        "kazanim_analiz": kazanim_analiz,
        "ogr_detay": ogr_detay,
    }


def grafikli_sube_pdf_uret(kurum, sinav, sube_adi, ogrenciler, kazanimlar, pdf_yolu):
    """Not dağılım histogramı + kazanım çubuk grafikli resmî MEB PDF raporu üretir."""
    esc = html_mod.escape
    st = _sube_istatistik_hesapla(sinav, sube_adi, ogrenciler, kazanimlar)
    okul = esc((kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ").upper())
    ogrt = esc(kurum.get("ogretmen") or "")
    mudur = esc(kurum.get("mudur") or "")
    ders = esc(sinav.get("ders", "Ders"))
    sinav_ad = esc(sinav.get("sinav_adi", "Sınav"))
    tarih = datetime.now().strftime("%d.%m.%Y")
    formati = sinav.get("formati", "soru_bazli")

    # Not dağılım grafiği tablosu
    dilim_rows = ""
    for d in st["dilimler"]:
        dilim_rows += (
            f"<tr>"
            f"<td style='text-align:left; width:34%;'>{esc(d['ad'])}</td>"
            f"<td style='width:12%;'><b>{d['sayi']}</b></td>"
            f"<td style='width:14%;'>%{d['yuzde']:.1f}</td>"
            f"<td style='width:40%;'>{_cubuk_html(d['yuzde'], d['renk'])}</td>"
            f"</tr>"
        )

    if formati == "soru_bazli":
        kaz_rows = ""
        for ka in st["kazanim_analiz"]:
            renk = "#4E8568" if ka["yuzde"] >= 70 else ("#C49A45" if ka["yuzde"] >= 50 else "#B96363")
            kaz_rows += (
                f"<tr>"
                f"<td width='10%'><b>S{ka['soru_no']}</b></td>"
                f"<td width='8%'>{ka['puan']}p</td>"
                f"<td style='text-align:left;' width='46%'>{esc(ka['kazanim'])}</td>"
                f"<td width='12%'><b>%{ka['yuzde']:.1f}</b></td>"
                f"<td width='24%'>{_cubuk_html(ka['yuzde'], renk)}</td>"
                f"</tr>"
            )
        ana_tablo = f"""
            <div class="sec-title">1. SORU VE MEB KAZANIM BAŞARI ANALİZİ</div>
            <table class="data-table">
                <tr><th>Soru</th><th>Puan</th><th>Ölçülen MEB Kazanımı</th><th>Başarı</th><th>Grafik</th></tr>
                {kaz_rows}
            </table>
        """
    else:
        ogr_rows = ""
        for od in st["ogr_detay"]:
            puan_txt = str(od["toplam"]) if od["toplam"] is not None else "-"
            ogr_rows += f"<tr><td>{esc(od['no'])}</td><td style='text-align:left;'>{esc(od['ad_soyad'])}</td><td>{esc(od['durum'])}</td><td><b>{puan_txt}</b></td></tr>"
        ana_tablo = f"""
            <div class="sec-title">1. ÖĞRENCİ SINAV NOTU ÇİZELGESİ</div>
            <table class="data-table">
                <tr><th width="16%">Okul No</th><th width="46%">Adı Soyadı</th><th width="18%">Durum</th><th width="20%">Sınav Notu</th></tr>
                {ogr_rows}
            </table>
        """

    html_doc = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9.5pt; color: #2B2E35; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .meta {{ width: 100%; margin-top: 10px; border-collapse: collapse; background: #F5F2EB; }}
        .meta td {{ padding: 5px 8px; border: 1px solid #DDD6C7; font-size: 9pt; }}
        .kpi {{ width: 100%; margin-top: 8px; border-collapse: collapse; }}
        .kpi td {{ width: 25%; text-align: center; border: 1px solid #DDD6C7; padding: 6px; background: #FCFBF8; }}
        .sec-title {{ margin-top: 14px; font-weight: bold; color: #74561D; font-size: 10pt; border-bottom: 1.5px solid #A8833D; padding-bottom: 3px; }}
        .data-table {{ width: 100%; margin-top: 6px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #CFC6B5; padding: 5px; text-align: center; font-size: 8.8pt; }}
        .data-table th {{ background-color: #ECE7DD; color: #2B2E35; }}
        .imza {{ width: 100%; margin-top: 30px; text-align: center; font-size: 9.5pt; }}
        .footer {{ text-align: center; font-size: 8pt; color: #7A7F8A; margin-top: 20px; border-top: 1px dashed #CFC6B5; padding-top: 4px; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{okul}</h2>
        <h4>GRAFİKLİ SINAV VE MEB KAZANIM ANALİZ RAPORU</h4>
        <table class="meta">
            <tr><td><b>Ders:</b> {ders}</td><td><b>Sınav:</b> {sinav_ad}</td><td><b>Şube:</b> {esc(sube_adi)}</td><td><b>Tarih:</b> {tarih}</td></tr>
        </table>
        <table class="kpi">
            <tr>
                <td><span style='color:#686E7A; font-size:8pt;'>SINAVA GİREN</span><br><b>{st['giren']} / {st['toplam_ogr']}</b></td>
                <td><span style='color:#686E7A; font-size:8pt;'>SINIF ORTALAMASI</span><br><b style='color:#34577D;'>{st['ortalama']:.1f}</b></td>
                <td><span style='color:#686E7A; font-size:8pt;'>GEÇME ORANI (≥50)</span><br><b style='color:#2D6246;'>%{st['gecme_orani']:.1f} ({st['gecen']} kişi)</b></td>
                <td><span style='color:#686E7A; font-size:8pt;'>EN DÜŞÜK / EN YÜKSEK</span><br><b>{st['en_dusuk']} / {st['en_yuksek']}</b></td>
            </tr>
        </table>
        {ana_tablo}
        <div class="sec-title">2. NOT DAĞILIM HİSTOGRAMI (5'LİK BAŞARI DİLİMLERİ)</div>
        <table class="data-table">
            <tr><th>Not Dilimi</th><th>Öğrenci</th><th>Oran</th><th>Dağılım Grafiği</th></tr>
            {dilim_rows}
        </table>
        <table class="imza">
            <tr>
                <td width="50%"><b>{ogrt}</b><br>Ders Öğretmeni<br><br><br>İmza</td>
                <td width="50%"><b>{mudur}</b><br>Okul Müdürü<br><br><br>Uygundur / Mühür - İmza</td>
            </tr>
        </table>
        <div class="footer">ARSLANOĞLU GROUP · Ölçme ve Değerlendirme Sistemi</div>
    </body></html>
    """
    _html_pdf_yaz(html_doc, pdf_yolu)
    return st


def zumre_telafi_tutanagi_pdf_uret(kurum, sinav, sinif_havuzu, kazanim_al_fn, pdf_yolu):
    """%50 altında kalan kazanımları otomatik tespit eden resmî MEB Zümre Değerlendirme & Telafi Tutanağı."""
    esc = html_mod.escape
    okul = esc((kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ").upper())
    ogrt = esc(kurum.get("ogretmen") or "")
    mudur = esc(kurum.get("mudur") or "")
    ders = esc(sinav.get("ders", "Ders"))
    sinav_ad = esc(sinav.get("sinav_adi", "Sınav"))
    tarih = datetime.now().strftime("%d.%m.%Y")

    subeler = [s for s in sinav.get("subeler", []) if s in sinif_havuzu]
    telafi_satirlari = []
    sube_ozet_rows = ""

    for s in subeler:
        kaz = kazanim_al_fn(sinav, s) if sinav.get("formati") == "soru_bazli" else []
        st = _sube_istatistik_hesapla(sinav, s, sinif_havuzu[s], kaz)
        sube_ozet_rows += (
            f"<tr><td><b>{esc(s)}</b></td><td>{st['giren']} / {st['toplam_ogr']}</td>"
            f"<td><b>{st['ortalama']:.1f}</b></td><td>%{st['gecme_orani']:.1f}</td><td>{len(st['girmeyenler'])}</td></tr>"
        )
        for ka in st["kazanim_analiz"]:
            if st["giren"] > 0 and ka["yuzde"] < 50.0:
                telafi_satirlari.append((s, ka["soru_no"], ka["kazanim"], ka["yuzde"]))

    if telafi_satirlari:
        telafi_html = "<table class='data-table'><tr><th>Şube</th><th>Soru</th><th>Telafi Gerektiren MEB Kazanımı</th><th>Başarı (%)</th><th>Önerilen Eylem</th></tr>"
        for s, sno, kmetin, y in telafi_satirlari:
            telafi_html += (
                f"<tr><td><b>{esc(s)}</b></td><td>Soru {sno}</td><td style='text-align:left;'>{esc(kmetin)}</td>"
                f"<td style='color:#8F3D3D;'><b>%{y:.1f}</b></td>"
                f"<td style='text-align:left;'>Konu tekrarı, örnek soru çözümü ve çalışma kâğıdı ile telafi planlanması</td></tr>"
            )
        telafi_html += "</table>"
        karar_metni = (
            f"Yukarıdaki tabloda sınıf başarısı %50'nin altında kalan toplam <b>{len(telafi_satirlari)}</b> kazanım maddesi tespit edilmiştir. "
            "İlgili şubelerde bir sonraki haftalık ders planına konu tekrarı, ek soru çözümü ve bireysel geri bildirim çalışmalarının "
            "eklenmesine zümre kararı olarak oy birliğiyle karar verilmiştir."
        )
    else:
        telafi_html = "<p style='background:#E5F0EA; color:#2D6246; padding:10px; border:1px solid #B9D4C5;'><b>Tüm kazanımlarda başarı oranı %50 ve üzerindedir.</b> Acil telafi gerektiren kritik kazanım bulunmamaktadır.</p>"
        karar_metni = "Sınav sonuçları genel olarak hedeflenen başarı düzeyinde gerçekleşmiştir. Öğrencilerin mevcut başarılarını pekiştirmek üzere üst düzey soru pratiklerine devam edilmesine karar verilmiştir."

    html_doc = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9.8pt; color: #2B2E35; line-height: 1.45; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .sec {{ margin-top: 14px; font-weight: bold; color: #74561D; border-bottom: 1.5px solid #A8833D; padding-bottom: 3px; }}
        .data-table {{ width: 100%; margin-top: 8px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #CFC6B5; padding: 6px; text-align: center; font-size: 9pt; }}
        .data-table th {{ background: #ECE7DD; }}
        .karar {{ margin-top: 12px; padding: 10px; background: #F5F2EB; border-left: 4px solid #A8833D; }}
        .imza {{ width: 100%; margin-top: 38px; text-align: center; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{okul}</h2>
        <h4>ORTAK SINAV ZÜMRE DEĞERLENDİRME VE TELAFİ TUTANAĞI</h4>
        <p style='text-align:center; font-size:9.5pt;'><b>Ders:</b> {ders} &nbsp;|&nbsp; <b>Sınav:</b> {sinav_ad} &nbsp;|&nbsp; <b>Tarih:</b> {tarih}</p>
        <div class="sec">1. ŞUBELER GENEL BAŞARI ÖZETİ</div>
        <table class="data-table">
            <tr><th>Şube</th><th>Sınava Giren</th><th>Ortalama</th><th>Geçme Oranı</th><th>Mazeret (Girmedi)</th></tr>
            {sube_ozet_rows}
        </table>
        <div class="sec">2. %50 ALTI KRİTİK KAZANIMLAR VE TELAFİ PLANI</div>
        {telafi_html}
        <div class="karar"><b>Zümre Değerlendirme Kararı:</b><br>{karar_metni}</div>
        <table class="imza">
            <tr>
                <td width="50%"><b>{ogrt}</b><br>Ders / Zümre Öğretmeni<br><br><br>İmza</td>
                <td width="50%"><b>{mudur}</b><br>Okul Müdürü<br><br><br>Görüldü / İmza - Mühür</td>
            </tr>
        </table>
    </body></html>
    """
    _html_pdf_yaz(html_doc, pdf_yolu)
    return len(telafi_satirlari)


def mazeret_sinavi_listesi_pdf_uret(kurum, sinav, sinif_havuzu, pdf_yolu):
    """Sınava 'Girmedi' olarak işaretlenen tüm öğrenciler için resmî Mazeret Sınavı Listesi & İmza Tutanağı."""
    esc = html_mod.escape
    okul = esc((kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ").upper())
    ogrt = esc(kurum.get("ogretmen") or "")
    mudur = esc(kurum.get("mudur") or "")
    ders = esc(sinav.get("ders", "Ders"))
    sinav_ad = esc(sinav.get("sinav_adi", "Sınav"))
    tarih = datetime.now().strftime("%d.%m.%Y")

    girmeyenler = []
    for s in sinav.get("subeler", []):
        if s not in sinif_havuzu:
            continue
        s_not = sinav.get("notlar", {}).get(s, {})
        for o in sinif_havuzu[s]:
            k = s_not.get(o["no"], {})
            if isinstance(k, dict) and k.get("durum") == "Girmedi":
                girmeyenler.append({"sube": s, "no": o["no"], "ad_soyad": o["ad_soyad"]})

    if girmeyenler:
        rows = ""
        for idx, g in enumerate(girmeyenler, 1):
            rows += (
                f"<tr><td>{idx}</td><td><b>{esc(g['sube'])}</b></td><td>{esc(g['no'])}</td>"
                f"<td style='text-align:left;'>{esc(g['ad_soyad'])}</td><td></td><td></td></tr>"
            )
        tablo_html = f"""
            <table class="data-table">
                <tr><th width="7%">Sıra</th><th width="12%">Şube</th><th width="14%">Okul No</th><th width="33%">Adı Soyadı</th><th width="16%">Telafi Puanı</th><th width="18%">Öğrenci İmza</th></tr>
                {rows}
            </table>
        """
    else:
        tablo_html = "<p style='text-align:center; padding:18px; background:#E5F0EA; color:#2D6246;'><b>Bu sınavda 'Girmedi' olarak işaretlenen öğrenci bulunmamaktadır.</b></p>"

    html_doc = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10pt; color: #2B2E35; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .data-table {{ width: 100%; margin-top: 14px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #999; padding: 7px; text-align: center; font-size: 9.5pt; }}
        .data-table th {{ background: #ECE7DD; }}
        .imza {{ width: 100%; margin-top: 42px; text-align: center; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{okul}</h2>
        <h4>MAZERET SINAVINA GİRECEK ÖĞRENCİLER LİSTESİ VE İMZA TUTANAĞI</h4>
        <p style='text-align:center;'><b>Ders:</b> {ders} &nbsp;|&nbsp; <b>Sınav:</b> {sinav_ad} &nbsp;|&nbsp; <b>Düzenleme Tarihi:</b> {tarih} &nbsp;|&nbsp; <b>Toplam:</b> {len(girmeyenler)} Öğrenci</p>
        {tablo_html}
        <table class="imza">
            <tr>
                <td width="50%"><b>{ogrt}</b><br>Ders Öğretmeni<br><br><br>İmza</td>
                <td width="50%"><b>{mudur}</b><br>Okul Müdürü<br><br><br>Uygundur / İmza - Mühür</td>
            </tr>
        </table>
    </body></html>
    """
    _html_pdf_yaz(html_doc, pdf_yolu)
    return len(girmeyenler)


def ogrenci_bireysel_karneleri_pdf_uret(kurum, sinav, sube_adi, ogrenciler, kazanimlar, pdf_yolu):
    """Şubedeki her öğrenci için güçlü/geliştirilmesi gereken kazanımları gösteren bireysel karne PDF'si."""
    esc = html_mod.escape
    st = _sube_istatistik_hesapla(sinav, sube_adi, ogrenciler, kazanimlar)
    okul = esc((kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ").upper())
    ogrt = esc(kurum.get("ogretmen") or "")
    ders = esc(sinav.get("ders", "Ders"))
    sinav_ad = esc(sinav.get("sinav_adi", "Sınav"))
    formati = sinav.get("formati", "soru_bazli")

    sayfalar = []
    for idx, od in enumerate(st["ogr_detay"]):
        if od["durum"] != "Girdi" or od["toplam"] is None:
            continue
        puan = od["toplam"]
        durum_rozet = "PEKİYİ / TAKDİR DÜZEYİ" if puan >= 85 else ("İYİ DÜZEY" if puan >= 70 else ("GELİŞTİRİLEBİLİR" if puan >= 50 else "TELAFİ ÖNERİLİR"))
        rozet_renk = "#2D6246" if puan >= 70 else ("#74561D" if puan >= 50 else "#8F3D3D")

        if formati == "soru_bazli" and kazanimlar:
            satirlar = ""
            zayiflar = []
            for i_s, k in enumerate(kazanimlar):
                alinan = od["scores"][i_s] if i_s < len(od["scores"]) else 0
                maks = k.get("puan", 10) or 10
                oran = alinan / maks * 100.0
                if oran < 50:
                    zayiflar.append(k.get("kazanim", f"Kazanım {i_s + 1}"))
                renk_s = "#2D6246" if oran >= 70 else ("#74561D" if oran >= 50 else "#8F3D3D")
                satirlar += (
                    f"<tr><td>S{k.get('soru_no', i_s + 1)}</td><td style='text-align:left;'>{esc(str(k.get('kazanim', '')))}</td>"
                    f"<td><b>{alinan} / {maks}</b></td><td style='color:{renk_s};'><b>%{oran:.0f}</b></td></tr>"
                )
            detay_html = f"<table class='data-table'><tr><th width='10%'>Soru</th><th width='58%'>MEB Kazanımı</th><th width='16%'>Puan</th><th width='16%'>Başarı</th></tr>{satirlar}</table>"
            oneri = (
                "<b>Öncelikli Tekrar Edilmesi Gereken Kazanımlar:</b> " + "; ".join(esc(z) for z in zayiflar)
                if zayiflar else
                "<b>Tebrikler!</b> Tüm kazanımlarda dengeli ve başarılı bir performans gösterilmiştir."
            )
        else:
            detay_html = f"<p style='padding:10px; background:#F5F2EB;'>Sınav Puanı: <b>{puan} / 100</b> &nbsp;|&nbsp; Sınıf Ortalaması: <b>{st['ortalama']:.1f}</b></p>"
            oneri = "Sınav performansı sınıf ortalamasıyla birlikte değerlendirilmiştir."

        sayfa_kir = "page-break-before: always;" if sayfalar else ""
        sayfalar.append(f"""
        <div style="{sayfa_kir} border:1.5px solid #CFC6B5; padding:14px; background:#FFFFFF;">
            <div style="text-align:center; font-weight:bold; font-size:11pt;">{okul}</div>
            <div style="text-align:center; color:#74561D; font-weight:bold; font-size:10pt; margin-bottom:8px;">ÖĞRENCİ SINAV VE KAZANIM GERİ BİLDİRİM KARNESİ</div>
            <table class="meta">
                <tr>
                    <td><b>Öğrenci:</b> {esc(od['ad_soyad'])}</td>
                    <td><b>Okul No:</b> {esc(od['no'])}</td>
                    <td><b>Şube:</b> {esc(sube_adi)}</td>
                </tr>
                <tr>
                    <td><b>Ders / Sınav:</b> {ders} — {sinav_ad}</td>
                    <td><b>Alınan Puan:</b> <b style="color:{rozet_renk}; font-size:11pt;">{puan}</b></td>
                    <td><b>Sınıf Ort.:</b> {st['ortalama']:.1f}</td>
                </tr>
            </table>
            <p style="margin:8px 0; color:{rozet_renk}; font-weight:bold; font-size:9.5pt;">Değerlendirme: {durum_rozet}</p>
            {detay_html}
            <div style="margin-top:10px; padding:8px; background:#F5F2EB; border-left:3px solid #A8833D; font-size:9pt;">{oneri}</div>
            <table style="width:100%; margin-top:24px; text-align:center; font-size:9pt;">
                <tr><td width="50%"><b>{ogrt}</b><br>Ders Öğretmeni</td><td width="50%"><b>Veli Adı Soyadı / İmza</b><br>Bilgilendirildim</td></tr>
            </table>
        </div>
        """)

    if not sayfalar:
        sayfalar.append("<p style='text-align:center; padding:30px;'>Bu şubede henüz notu girilmiş öğrenci bulunmuyor.</p>")

    html_doc = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 9.5pt; color: #2B2E35; }}
        .meta {{ width: 100%; border-collapse: collapse; background: #F5F2EB; }}
        .meta td {{ border: 1px solid #DDD6C7; padding: 5px; font-size: 9pt; }}
        .data-table {{ width: 100%; margin-top: 6px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #CFC6B5; padding: 5px; text-align: center; font-size: 8.8pt; }}
        .data-table th {{ background: #ECE7DD; }}
    </style></head><body>{"".join(sayfalar)}</body></html>
    """
    _html_pdf_yaz(html_doc, pdf_yolu)
    return len(sayfalar)


def sinav_gelisim_karsilastirma_pdf_uret(kurum, sinav1, sinav2, sinif_havuzu, kazanim_al_fn, pdf_yolu):
    """İki sınav (örn. 1. Yazılı vs 2. Yazılı) arasındaki şube ortalama gelişimini kıyaslayan PDF raporu."""
    esc = html_mod.escape
    okul = esc((kurum.get("okul") or "OKUL ADI BELİRTİLMEDİ").upper())
    ogrt = esc(kurum.get("ogretmen") or "")
    mudur = esc(kurum.get("mudur") or "")
    s1_ad = esc(f"{sinav1.get('ders', '')} — {sinav1.get('sinav_adi', '')}")
    s2_ad = esc(f"{sinav2.get('ders', '')} — {sinav2.get('sinav_adi', '')}")

    ortak_subeler = sorted(set(sinav1.get("subeler", [])) & set(sinav2.get("subeler", [])) & set(sinif_havuzu.keys()))
    rows = ""
    for s in ortak_subeler:
        st1 = _sube_istatistik_hesapla(sinav1, s, sinif_havuzu[s], kazanim_al_fn(sinav1, s))
        st2 = _sube_istatistik_hesapla(sinav2, s, sinif_havuzu[s], kazanim_al_fn(sinav2, s))
        fark = st2["ortalama"] - st1["ortalama"]
        renk = "#2D6246" if fark >= 0 else "#8F3D3D"
        isaret = "+" if fark >= 0 else ""
        rows += (
            f"<tr><td><b>{esc(s)}</b></td><td>{st1['ortalama']:.1f} (%{st1['gecme_orani']:.0f})</td>"
            f"<td>{st2['ortalama']:.1f} (%{st2['gecme_orani']:.0f})</td>"
            f"<td style='color:{renk};'><b>{isaret}{fark:.1f} puan</b></td></tr>"
        )

    if not rows:
        rows = "<tr><td colspan='4'>Seçilen iki sınavda ortak şube bulunamadı.</td></tr>"

    html_doc = f"""
    <html><head><style>
        body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10pt; color: #2B2E35; }}
        h2, h3, h4 {{ text-align: center; margin: 2px; }}
        .data-table {{ width: 100%; margin-top: 16px; border-collapse: collapse; }}
        .data-table th, .data-table td {{ border: 1px solid #CFC6B5; padding: 8px; text-align: center; }}
        .data-table th {{ background: #ECE7DD; }}
        .imza {{ width: 100%; margin-top: 40px; text-align: center; }}
    </style></head><body>
        <h3>T.C. MİLLÎ EĞİTİM BAKANLIĞI</h3>
        <h2>{okul}</h2>
        <h4>SINAVLAR ARASI GELİŞİM KARŞILAŞTIRMA RAPORU</h4>
        <p style='text-align:center;'><b>1. Sınav:</b> {s1_ad}<br><b>2. Sınav:</b> {s2_ad}</p>
        <table class="data-table">
            <tr><th>Şube</th><th>1. Sınav Ort. (Geçme)</th><th>2. Sınav Ort. (Geçme)</th><th>Gelişim Farkı</th></tr>
            {rows}
        </table>
        <table class="imza">
            <tr>
                <td width="50%"><b>{ogrt}</b><br>Ders Öğretmeni</td>
                <td width="50%"><b>{mudur}</b><br>Okul Müdürü</td>
            </tr>
        </table>
    </body></html>
    """
    _html_pdf_yaz(html_doc, pdf_yolu)
    return len(ortak_subeler)
