"""Génération PDF professionnel — backend"""
from io import BytesIO
from pathlib import Path
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from num2words import num2words

PAGE_W, PAGE_H = A4
MARGIN = 15 * mm


def _hex(h):
    h = (h or "#17324D").lstrip("#")
    if len(h) != 6:
        h = "17324D"
    return colors.Color(int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)


def format_fcfa(n):
    try:
        return f"{int(round(float(n or 0))):,}".replace(",", " ") + " FCFA"
    except Exception:
        return "0 FCFA"


def amount_words(n):
    try:
        w = num2words(int(round(float(n or 0))), lang="fr")
        return (w[0].upper() + w[1:] if w else "Zéro") + " francs CFA"
    except Exception:
        return "Montant non convertible"


def generate_quote_pdf(company, quote, lines, lots) -> bytes:
    buf = BytesIO()
    primary = _hex(company.get("primary_color"))
    light = colors.Color(0.93, 0.95, 0.97)
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=12*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CoSub", fontSize=9, leading=12, alignment=TA_CENTER, fontName="Helvetica"))
    styles.add(ParagraphStyle(name="DocT", fontSize=12, leading=15, textColor=primary, alignment=TA_CENTER, fontName="Helvetica-Bold", spaceBefore=6, spaceAfter=6))
    styles.add(ParagraphStyle(name="B", fontSize=9, leading=12, fontName="Helvetica"))
    styles.add(ParagraphStyle(name="BR", fontSize=9, leading=12, fontName="Helvetica", alignment=TA_RIGHT))
    styles.add(ParagraphStyle(name="Lot", fontSize=9, leading=11, textColor=primary, fontName="Helvetica-Bold"))
    styles.add(ParagraphStyle(name="Words", fontSize=9, leading=12, fontName="Helvetica-Oblique", spaceBefore=4))
    styles.add(ParagraphStyle(name="Foot", fontSize=7, leading=9, textColor=colors.Color(0.4, 0.4, 0.4), alignment=TA_CENTER))

    story = []
    usable = PAGE_W - 2 * MARGIN

    # Header
    logo_img = None
    lp = company.get("logo_path") or ""
    if lp and Path(lp).exists():
        try:
            logo_img = Image(lp, width=28*mm, height=28*mm, kind="proportional")
        except Exception:
            pass

    name = (company.get("name") or "ENTREPRISE").upper()
    activity = (company.get("activity") or "TOUS TRAVAUX DE CONSTRUCTION BÂTIMENT").upper()
    phone = company.get("phone") or ""
    whatsapp = company.get("whatsapp") or ""
    tel = ""
    if phone and whatsapp and phone != whatsapp:
        tel = f"Tél : {phone} / {whatsapp}"
    elif phone or whatsapp:
        tel = f"Tél : {phone or whatsapp}"
    addr_parts = [x for x in [company.get("quartier"), company.get("arrondissement"), company.get("commune")] if x]
    addr = ", ".join(addr_parts) or (company.get("address") or "")
    country = f"({company.get('country') or 'RÉPUBLIQUE DU BÉNIN'})".upper()

    html = f"<b><font size='14'>{name}</font></b><br/><font size='9'>{activity}</font><br/>"
    if tel:
        html += f"<font size='9'>{tel}</font><br/>"
    if addr:
        html += f"<font size='8'>{addr}</font><br/>"
    html += f"<font size='8'>{country}</font>"

    if logo_img and company.get("logo_position") != "right":
        ht = Table([[logo_img, Paragraph(html, styles["CoSub"])]], colWidths=[30*mm, usable-30*mm])
    elif logo_img:
        ht = Table([[Paragraph(html, styles["CoSub"]), logo_img]], colWidths=[usable-30*mm, 30*mm])
    else:
        ht = Table([[Paragraph(html, styles["CoSub"])]], colWidths=[usable])
    ht.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1.5, primary),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(ht)
    story.append(Spacer(1, 8*mm))

    commune = company.get("commune") or quote.get("site_commune") or ""
    date_str = datetime.now().strftime("%d/%m/%Y")
    if quote.get("created_at"):
        try:
            date_str = datetime.fromisoformat(quote["created_at"]).strftime("%d/%m/%Y")
        except Exception:
            pass
    story.append(Paragraph(f"{commune}, le {date_str}" if commune else f"Le {date_str}", styles["BR"]))
    story.append(Spacer(1, 4*mm))

    objet = (quote.get("object") or quote.get("title") or "Travaux de construction").upper()
    client = quote.get("client_name") or ""
    if client:
        objet += f"<br/>POUR LE COMPTE DE {client.upper()}"
    story.append(Paragraph(objet, styles["DocT"]))
    story.append(Paragraph(f"<b>Devis N° {quote.get('number') or '—'}</b>", styles["B"]))
    story.append(Spacer(1, 3*mm))

    # Table
    header = [
        Paragraph("<b>N°</b>", styles["B"]),
        Paragraph("<b>Désignations</b>", styles["B"]),
        Paragraph("<b>Unité</b>", styles["B"]),
        Paragraph("<b>Qté</b>", styles["B"]),
        Paragraph("<b>Prix unitaire</b>", styles["B"]),
        Paragraph("<b>Montants</b>", styles["B"]),
    ]
    data = [header]
    cols = [12*mm, 70*mm, 18*mm, 18*mm, 30*mm, 32*mm]
    lots_map = {l["id"]: l for l in lots} if lots else {}
    by_lot = {}
    for ln in lines:
        by_lot.setdefault(ln.get("lot_id"), []).append(ln)
    ordered = [l["id"] for l in lots] if lots else [None]
    if None in by_lot and None not in ordered:
        ordered.append(None)

    num = 0
    for lot_id in ordered:
        lot_lines = by_lot.get(lot_id, [])
        if not lot_lines:
            continue
        if lot_id and lot_id in lots_map:
            lot = lots_map[lot_id]
            label = f"{lot.get('code') or ''} — {lot.get('title') or ''}".strip(" —")
            data.append(["", Paragraph(f"<b>{label}</b>", styles["Lot"]), "", "", "", ""])
        lot_total = 0
        for ln in lot_lines:
            num += 1
            qty = ln.get("quantity") or 0
            price = ln.get("unit_price") or 0
            amount = ln.get("amount") or (qty * price)
            lot_total += amount
            data.append([
                str(num),
                Paragraph(ln.get("designation") or "", styles["B"]),
                ln.get("unit") or "",
                f"{qty:g}" if qty else "",
                f"{int(round(price)):,}".replace(",", " ") if price else "",
                f"{int(round(amount)):,}".replace(",", " ") if amount else "",
            ])
        if lot_id:
            data.append(["", Paragraph("<b>Sous-total lot</b>", styles["B"]), "", "", "",
                         Paragraph(f"<b>{int(round(lot_total)):,}".replace(",", " ") + "</b>", styles["B"])])

    t = Table(data, colWidths=cols, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), light),
        ("TEXTCOLOR", (0, 0), (-1, 0), primary),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("ALIGN", (5, 0), (5, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.Color(0.7, 0.7, 0.7)),
        ("BOX", (0, 0), (-1, -1), 1, primary),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.97, 0.97, 0.98)]),
    ]))
    story.append(t)
    story.append(Spacer(1, 6*mm))

    # Recap
    total_gen = quote.get("total_general") or 0
    recap = []
    if quote.get("total_materials"):
        recap.append(["Total matériaux", format_fcfa(quote["total_materials"])])
    if quote.get("total_labor"):
        recap.append(["Total main-d'œuvre", format_fcfa(quote["total_labor"])])
    if quote.get("transport"):
        recap.append(["Transport", format_fcfa(quote["transport"])])
    if quote.get("divers"):
        recap.append(["Frais divers", format_fcfa(quote["divers"])])
    if quote.get("discount"):
        recap.append(["Remise", f"- {format_fcfa(quote['discount'])}"])
    recap.append(["Sous-total", format_fcfa(quote.get("subtotal") or 0)])
    if quote.get("tva_enabled"):
        tva = (quote.get("subtotal") or 0) * (quote.get("tva_rate") or 18) / 100
        recap.append([f"TVA ({quote.get('tva_rate') or 18:g} %)", format_fcfa(tva)])
    recap.append(["TOTAL GÉNÉRAL", format_fcfa(total_gen)])
    rt = Table(recap, colWidths=[50*mm, 45*mm])
    rt.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, -1), (-1, -1), primary),
        ("LINEABOVE", (0, -1), (-1, -1), 1, primary),
        ("BACKGROUND", (0, -1), (-1, -1), light),
    ]))
    wrap = Table([[rt]], colWidths=[usable])
    wrap.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "RIGHT")]))
    story.append(wrap)
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph(f"<b>Arrêté le présent devis à la somme de :</b> {amount_words(total_gen)}.", styles["Words"]))
    story.append(Spacer(1, 6*mm))

    if quote.get("execution_delay") or quote.get("validity_days") or quote.get("observations"):
        story.append(Paragraph("<b>Conditions</b>", styles["B"]))
        if quote.get("execution_delay"):
            story.append(Paragraph(f"• Délai d'exécution : {quote['execution_delay']}", styles["B"]))
        if quote.get("validity_days"):
            story.append(Paragraph(f"• Validité : {quote['validity_days']} jours", styles["B"]))
        if quote.get("observations"):
            story.append(Paragraph(f"• {quote['observations']}", styles["B"]))
        story.append(Spacer(1, 6*mm))

    sig = Table([[
        Paragraph("<b>L'entreprise</b><br/><br/><br/><br/>Signature &amp; cachet", styles["B"]),
        Paragraph("<b>Le client</b><br/><br/><br/><br/>Signature", styles["B"]),
    ]], colWidths=[usable/2, usable/2])
    sig.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOX", (0, 0), (0, 0), 0.5, colors.Color(0.7, 0.7, 0.7)),
        ("BOX", (1, 0), (1, 0), 0.5, colors.Color(0.7, 0.7, 0.7)),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(sig)

    legal = []
    if company.get("ifu"):
        legal.append(f"IFU : {company['ifu']}")
    if company.get("rccm"):
        legal.append(f"RCCM : {company['rccm']}")
    if legal:
        story.append(Spacer(1, 8*mm))
        story.append(Paragraph(" · ".join(legal), styles["Foot"]))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.Color(0.5, 0.5, 0.5))
        canvas.drawCentredString(PAGE_W/2, 8*mm, f"Page {doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
