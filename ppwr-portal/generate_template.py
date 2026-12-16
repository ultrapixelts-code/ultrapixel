from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import KeepTogether, SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab

import i18n

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm

# UltraPixel-ish palette (from their logo squares: cyan, magenta, yellow, black)
CYAN = colors.HexColor("#00AEEF")
MAGENTA = colors.HexColor("#EC008C")
YELLOW = colors.HexColor("#FFD200")
BLACK = colors.HexColor("#1A1A1A")
GREY = colors.HexColor("#666666")
LIGHT_GREY = colors.HexColor("#EAEAEA")

FONT_DIR = Path(reportlab.__file__).parent / "fonts"
FONT_REGULAR = "PPWR-Vera"
FONT_BOLD = "PPWR-Vera-Bold"
FONT_ITALIC = "PPWR-Vera-Italic"
LOGO_PATH = Path(__file__).with_name("static") / "ultrapixel-logo.png"
pdfmetrics.registerFont(TTFont(FONT_REGULAR, str(FONT_DIR / "Vera.ttf")))
pdfmetrics.registerFont(TTFont(FONT_BOLD, str(FONT_DIR / "VeraBd.ttf")))
pdfmetrics.registerFont(TTFont(FONT_ITALIC, str(FONT_DIR / "VeraIt.ttf")))

styles = getSampleStyleSheet()

style_h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontName=FONT_BOLD,
                           fontSize=16, textColor=BLACK, spaceAfter=2)
style_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName=FONT_BOLD,
                           fontSize=11, textColor=CYAN, spaceBefore=6, spaceAfter=3)
style_label = ParagraphStyle("label", parent=styles["Normal"], fontName=FONT_BOLD,
                              fontSize=9, textColor=BLACK)
style_value = ParagraphStyle("value", parent=styles["Normal"], fontName=FONT_REGULAR,
                              fontSize=9, textColor=BLACK)
style_small = ParagraphStyle("small", parent=styles["Normal"], fontName=FONT_REGULAR,
                              fontSize=7.5, textColor=GREY)
style_placeholder = ParagraphStyle("placeholder", parent=styles["Normal"], fontName=FONT_ITALIC,
                                    fontSize=9, textColor=colors.HexColor("#B36B00"))
def draw_header_logo(c, x, y):
    """Disegna il PNG ufficiale ritagliando lo spazio bianco incorporato."""
    full = 48 * mm
    c.saveState()
    clip = c.beginPath()
    clip.rect(x, y, 43 * mm, 22 * mm)
    c.clipPath(clip, stroke=0, fill=0)
    c.drawImage(
        ImageReader(str(LOGO_PATH)),
        x - 2.5 * mm,
        y - 9.4 * mm,
        width=full,
        height=full,
        preserveAspectRatio=True,
        mask="auto",
    )
    c.restoreState()


def field_row(label, value, placeholder=False):
    val_style = style_placeholder if placeholder else style_value
    return [Paragraph(escape(str(label)), style_label), Paragraph(escape(str(value)), val_style)]


def build_pdf(filename, data):
    L = i18n.DOC[i18n.normalize_lang(data.get("lang", "it"))]

    doc = SimpleDocTemplate(filename, pagesize=A4,
                             leftMargin=MARGIN, rightMargin=MARGIN,
                             topMargin=28 * mm, bottomMargin=14 * mm)
    story = []

    # Title block
    story.append(Paragraph(L["title"], style_h1))
    story.append(Paragraph(escape(str(data["descrizione"])), ParagraphStyle(
        "subtitle", parent=styles["Normal"], fontName=FONT_BOLD,
        fontSize=12, textColor=MAGENTA, spaceAfter=6)))

    meta_table = Table([
        [L["meta_id_prodotto"], data["id_prodotto"], L["meta_cliente"], data["cliente"]],
        [L["meta_data"], data["data"], L["meta_estimate"], data.get("estimate_id", "-")],
    ], colWidths=[35 * mm, 45 * mm, 35 * mm, 55 * mm])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT_REGULAR),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("FONTNAME", (0, 0), (0, -1), FONT_BOLD),
        ("FONTNAME", (2, 0), (2, -1), FONT_BOLD),
        ("TEXTCOLOR", (0, 0), (0, -1), GREY),
        ("TEXTCOLOR", (2, 0), (2, -1), GREY),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 4 * mm))
    story.append(HRFlowable(width="100%", thickness=1, color=LIGHT_GREY))

    # Dimensioni
    story.append(Paragraph(L["section_dimensioni"], style_h2))
    # Solo campi realmente estratti dal PDF Madiwor: niente forma/core hardcoded.
    dim_grid = Table([
        [field_row(L["label_larghezza"], data["larghezza"])[0], field_row(L["label_larghezza"], data["larghezza"])[1],
         field_row(L["label_altezza"], data["altezza"])[0], field_row(L["label_altezza"], data["altezza"])[1]],
        [field_row(L["label_gap"], data["gap"])[0], field_row(L["label_gap"], data["gap"])[1],
         field_row(L["label_etichette_rotolo"], data["etichette_rotolo"])[0],
         field_row(L["label_etichette_rotolo"], data["etichette_rotolo"])[1]],
    ], colWidths=[30 * mm, 35 * mm, 40 * mm, 35 * mm])
    dim_grid.setStyle(TableStyle([
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, 0), 0.4, LIGHT_GREY),
    ]))
    story.append(dim_grid)

    # Materiale
    story.append(Paragraph(L["section_materiale"], style_h2))
    mat_grid = Table([
        [field_row(L["label_materiale"], data["materiale_nome"])[0], field_row(L["label_materiale"], data["materiale_nome"])[1],
         field_row(L["label_tipo"], data["materiale_tipo"], data["_ph_tipo"])[0],
         field_row(L["label_tipo"], data["materiale_tipo"], data["_ph_tipo"])[1]],
        [field_row(L["label_pct_riciclato"], data["pct_riciclato"], data["_ph_pct"])[0],
         field_row(L["label_pct_riciclato"], data["pct_riciclato"], data["_ph_pct"])[1],
         field_row(L["label_adesivo"], data["adesivo"], data["_ph_adesivo"])[0],
         field_row(L["label_adesivo"], data["adesivo"], data["_ph_adesivo"])[1]],
    ], colWidths=[32 * mm, 62 * mm, 32 * mm, 44 * mm])
    mat_grid.setStyle(TableStyle([
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, 0), 0.4, LIGHT_GREY),
    ]))
    story.append(mat_grid)

    if data.get("conformita"):
        conf = data["conformita"]
        story.append(Paragraph(L["section_conformita"], style_h2))
        conf_value = ParagraphStyle(
            "conf_value", parent=style_small, fontSize=6.5, leading=7.8, textColor=GREY
        )
        conf_label = ParagraphStyle(
            "conf_label", parent=style_label, fontSize=7, leading=8
        )
        p = lambda value, warning=False: Paragraph(
            escape(str(value)), style_placeholder if warning else conf_value
        )
        l = lambda value: Paragraph(escape(str(value)), conf_label)
        conf_rows = [
            [l(L["conf_identificazione"]), p(conf["identificazione"]), l(L["conf_pfas"]),
             p(conf["pfas"], conf["_pfas_missing"])],
            [l(L["conf_metalli"]), p(conf["metalli_pesanti"]), l(L["conf_pops"]), p(conf["pops"])],
            [l(L["conf_riciclabilita"]), p(conf["riciclabilita"]), "", ""],
            [l(L["conf_liner"]), p(conf["liner"]), "", ""],
        ]
        conf_table = Table(
            conf_rows,
            colWidths=[25 * mm, 58 * mm, 23 * mm, 64 * mm],
        )
        conf_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("SPAN", (1, 2), (3, 2)),
            ("SPAN", (1, 3), (3, 3)),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ("LINEBELOW", (0, 0), (-1, -2), 0.25, LIGHT_GREY),
        ]))
        story.append(conf_table)
        story.append(Paragraph(L["conf_fonti"] + " " + escape(conf["fonti"]), style_small))

    # Finiture
    story.append(Paragraph(L["section_finiture"], style_h2))
    fin_text = escape(", ".join(str(fin) for fin in data["finiture"]))
    story.append(Paragraph(fin_text, style_value))
    story.append(Spacer(1, 2 * mm))

    # Pesi calcolati
    story.append(Paragraph(L["section_pesi"], style_h2))
    style_metodo = ParagraphStyle("metodo", parent=styles["Normal"], fontName=FONT_REGULAR,
                                   fontSize=7.5, textColor=GREY, leading=9)
    style_comp = ParagraphStyle("comp", parent=styles["Normal"], fontName=FONT_REGULAR,
                                 fontSize=8.5, textColor=BLACK, leading=10)

    peso_rows = [[L["col_componente"], L["col_peso"]]]
    for comp, val, metodo in data["pesi"]:
        warning_value = val == "n.d." or "provvisor" in metodo.lower()
        val_style = style_placeholder if warning_value else style_value
        peso_rows.append([
            Paragraph(escape(str(comp)), style_comp),
            Paragraph(escape(str(val)), val_style),
        ])
    total_style = style_placeholder if any(
        warning in data["peso_totale"].lower() for warning in ("parziale", "provvisor", "partiel", "n.d.")
    ) else style_value
    peso_rows.append([L["row_totale"], Paragraph(escape(str(data["peso_totale"])), total_style)])

    peso_table = Table(peso_rows, colWidths=[60 * mm, 35 * mm])
    peso_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("FONTNAME", (0, 1), (-1, -1), FONT_REGULAR),
        ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_GREY),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#FFF4E0")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, GREY),
        ("LINEABOVE", (0, -1), (-1, -1), 0.6, GREY),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(peso_table)
    story.append(Spacer(1, 2 * mm))

    if data.get("_unvalidated"):
        story.append(Paragraph(L["note_unvalidated"], style_placeholder))
        story.append(Spacer(1, 3 * mm))
    if data.get("_has_missing") and not data.get("_unvalidated"):
        story.append(Paragraph(L["note_missing"], style_small))
        story.append(Spacer(1, 3 * mm))

    tail = []
    tail.append(HRFlowable(width="100%", thickness=1, color=LIGHT_GREY))
    tail.append(Spacer(1, 1 * mm))
    style_disclaimer = ParagraphStyle(
        "disclaimer", parent=style_small, fontSize=6.2, leading=7.4, textColor=GREY
    )
    tail.append(Paragraph(
        f"<b>{escape(L['legal_title'])}</b><br/>{escape(L['legal_body'])}",
        style_disclaimer))
    tail.append(Spacer(1, 2 * mm))
    tail.append(Paragraph(
        f"<b>{escape(L['disclaimer_title'])}</b><br/>{escape(L['disclaimer_body'])}",
        style_disclaimer))

    story.append(KeepTogether(tail))

    def footer(c, doc_):
        c.saveState()
        draw_header_logo(c, MARGIN, PAGE_H - 25 * mm)
        c.setFont(FONT_REGULAR, 7.5)
        c.setFillColor(GREY)
        c.drawString(MARGIN, 10 * mm, "UltraPixel SRL \u00b7 Via J. Ressel, 3 - 34018 San Dorligo della Valle, TS \u00b7 www.ultrapixel.it")
        c.drawRightString(PAGE_W - MARGIN, 10 * mm, f"{L['page_label']} {doc_.page}")
        c.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    example_data = {
        "descrizione": "Malvazija Istarska Fronte L.PRINTED 4C 90x95 MARTELE BLANC 1C. UR2500",
        "id_prodotto": "103978",
        "cliente": "830 - F & F. Ravalico winemaking",
        "data": datetime.now().strftime("%d/%m/%Y"),
        "estimate_id": "-",
        "larghezza": "90",
        "altezza": "95",
        "gap": "3",
        "etichette_rotolo": "2500",
        "materiale_nome": "MARTELE BLANC PLUS S2047N-BG45WH IMP FSC",
        "materiale_tipo": "PAP 100% (esempio)",
        "pct_riciclato": "0.0% (esempio)",
        "adesivo": "Acrylic (esempio)",
        "finiture": ["Vernice Opaca", "Stampa a caldo Bronzo", "Stampa a caldo Gold"],
        "pesi": [
            ("Materiale base", "0.9803", "Area \u00d7 grammatura materiale"),
            ("Vernice", "0.0239", "Area \u00d7 2.8 g/mq (confermato)"),
            ("Stampa a caldo (Bronzo+Gold)", "0.0500 (esempio)", "Da Madiwor per-SKU (non da formula)"),
        ],
        "peso_totale": "1.0542 g (parz. esempio)",
        "_ph_tipo": True,
        "_ph_pct": True,
        "_ph_adesivo": True,
        "_has_placeholder": True,
    }
    build_pdf("/mnt/user-data/outputs/UltraPixel_Scheda_Tecnica_PPWR_template.pdf", example_data)
    print("done")
