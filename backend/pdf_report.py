"""Builds the PDF version of a saved report (ReportLab). Change the look of exported PDFs here."""
import base64, io, time
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TEAL, INK, MUTE = colors.HexColor("#0b8479"), colors.HexColor("#0b2a2c"), colors.HexColor("#5b7775")
KIND = {"bad": ("FLAGGED", "#d93f3f"), "ok": ("CLEAR", "#1f9d63"), "info": ("INFO", "#2f6fd0"), "na": ("LOCKED", "#7d8791"), "err": ("ERROR", "#d98a0b")}


def T(s):
    """safe text for the built-in PDF fonts (no emoji)."""
    s = str(s if s is not None else "").replace("→", ">").replace("✓", "").replace("⚠", "")
    return escape(s).encode("cp1252", "ignore").decode("cp1252")


def level(p):
    return "Very low" if p < .2 else "Low" if p < .5 else "Medium" if p < .8 else "High"


def build(rep, meta, thumb=None):
    buf = io.BytesIO()
    st = getSampleStyleSheet()
    S = lambda n, **k: ParagraphStyle(n, parent=st["Normal"], fontName=k.pop("font", "Helvetica"), **k)
    h1, h2 = S("h1", font="Helvetica-Bold", fontSize=18, textColor=colors.white, leading=22), S("h2", font="Helvetica-Bold", fontSize=13, textColor=TEAL, spaceBefore=12, spaceAfter=4)
    body, small, bold = S("b", fontSize=9.5, leading=13, textColor=INK), S("s", fontSize=8, leading=11, textColor=MUTE), S("bd", font="Helvetica-Bold", fontSize=10, leading=13, textColor=INK)

    def footer(c, d):
        c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(MUTE)
        c.drawString(18 * mm, 10 * mm, "FOREN-SCAN · Image Intelligence Platform · generated " + time.strftime("%d %b %Y %H:%M"))
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, "Page %d" % d.page); c.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm, title="FOREN-SCAN report")
    W = A4[0] - 36 * mm
    el = []
    head = Table([[Paragraph("FOREN-SCAN — Image Scan Report", h1)], [Paragraph(T(rep.get("service_name", "")), S("hs", fontSize=10, textColor=colors.HexColor("#bff5ee")))]], colWidths=[W])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0b3b3c")), ("LEFTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (-1, 0), 12), ("BOTTOMPADDING", (0, -1), (-1, -1), 10)]))
    el += [head, Spacer(1, 8)]
    mt = Table([[Paragraph("<b>Image</b>", small), Paragraph(T(meta.get("filename")), body), Paragraph("<b>Scanned by</b>", small), Paragraph(T(meta.get("user")), body)],
                [Paragraph("<b>Date</b>", small), Paragraph(T(meta.get("when")), body), Paragraph("<b>Report ID</b>", small), Paragraph("#%s" % T(meta.get("id")), body)]], colWidths=[22 * mm, W / 2 - 22 * mm, 24 * mm, W / 2 - 24 * mm])
    mt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#d5e6e4")), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    el += [mt, Spacer(1, 10)]
    o, ring = rep.get("overall", {}), rep.get("ring") or {}
    tone = {"bad": "#d93f3f", "warn": "#d98a0b", "ok": "#1f9d63", "info": "#2f6fd0"}.get(ring.get("tone"), "#2f6fd0")
    right = [Paragraph('<font color="%s"><b>%s</b></font>' % (tone, T(ring.get("verdict", "Report ready"))), S("v", font="Helvetica-Bold", fontSize=15, leading=19)),
             Paragraph("<b>%s</b>" % T(o.get("title")), S("t", fontSize=12, leading=15, textColor=INK)), Spacer(1, 3), Paragraph(T(o.get("text")), body), Spacer(1, 4),
             Paragraph("Checks run: <b>%d</b> &nbsp; Flagged: <b>%d</b> &nbsp; Scan time: <b>%.1fs</b>" % (len(rep.get("results", [])), len(rep.get("flagged", [])), rep.get("ms", 0) / 1000), small)]
    img = None
    if thumb and thumb.startswith("data:image"):
        try:
            raw = base64.b64decode(thumb.split(",", 1)[1]); from PIL import Image as PI
            w, h = PI.open(io.BytesIO(raw)).size; k = min(52 * mm / w, 62 * mm / h); img = Image(io.BytesIO(raw), w * k, h * k)
        except Exception:
            img = None
    hero = Table([[img or "", right]], colWidths=[58 * mm, W - 58 * mm]); hero.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#c8dedb")), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f3faf9")), ("PADDING", (0, 0), (-1, -1), 8)]))
    el.append(hero)
    if rep.get("todo"):
        el += [Paragraph("What should I do now?", h2)] + [Paragraph("• " + T(t), body) for t in rep["todo"]]
    el += [Paragraph("Results at a glance", h2)]
    rows = [[Paragraph("<b>Check</b>", small), Paragraph("<b>Result</b>", small), Paragraph("<b>What it means</b>", small)]]
    for it in rep.get("results", []):
        lab, col = KIND.get(it.get("kind"), ("INFO", "#2f6fd0"))
        rows.append([Paragraph("<b>%s</b>" % T(it.get("name")), body), Paragraph('<font color="%s"><b>%s</b></font><br/>%s' % (col, lab, T(it.get("title"))), body), Paragraph(T(it.get("text") or it.get("desc")), body)])
    tb = Table(rows, colWidths=[40 * mm, 42 * mm, W - 82 * mm], repeatRows=1)
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3f2f0")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#cfe0de")), ("PADDING", (0, 0), (-1, -1), 5)]))
    el.append(tb)
    det = [it for it in rep.get("results", []) if it.get("classes") or it.get("facts") or it.get("map") or it.get("swatches")]
    if det:
        el.append(Paragraph("Details", h2))
    for it in det:
        blk = [Paragraph("%s" % T(it.get("name")), bold)]
        for n, p in it.get("classes", []):
            blk.append(Paragraph("&nbsp;&nbsp;%s: <b>%d%%</b> (%s confidence)" % (T(n), round(p * 100), level(p)), body))
        for k, v in it.get("facts", [])[:24]:
            blk.append(Paragraph("&nbsp;&nbsp;%s: <b>%s</b>" % (T(k), T(v)), body))
        if it.get("swatches"):
            blk.append(Paragraph("&nbsp;&nbsp;Colors: " + ", ".join(T(n) for _, n in it["swatches"]), body))
        if it.get("map"):
            blk.append(Paragraph('&nbsp;&nbsp;Map: <a href="%s" color="blue">%s</a>' % (T(it["map"]["link"]), T(it["map"]["link"])), body))
        blk.append(Spacer(1, 5)); el.append(KeepTogether(blk))
    el += [Spacer(1, 10), Paragraph("How to read this report: confidence shows how sure the model is — Very low (under 20%), Low (20–50%), Medium (50–80%), High (80%+). A check is flagged only at 50% or more. "
                                    "Results are automated and should be reviewed by a person before important decisions.", small)]
    doc.build(el, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
