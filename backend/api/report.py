"""
Printable PDF report of one district for the agriculture officer (reportlab, no internet needed).

Contents: summary numbers, today's irrigation alert with the village table, satellite crop condition (if it was
counted today), villages to visit first, advice and health counts, crops, every checked field, and notes.
"""
import datetime as dt
import io

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

from api import db, officer

GREEN = colors.HexColor("#1f5f2e")
LINE = colors.HexColor("#c9d3c4")
SOFT = colors.HexColor("#f3f6f0")
RED = colors.HexColor("#c6282b")
ORANGE = colors.HexColor("#ec7a24")
BLUE = colors.HexColor("#2f7fd1")

STRESS_NAMES = {"none": "Healthy", "mild": "Mild stress", "moderate": "Moderate stress", "severe": "Severe stress",
                "other": "Not checked (trees, ponds)"}
WATER_NAMES = {"none": "No water needed", "soon": "Water in a few days", "now": "Water now",
               "urgent": "Water urgently", "other": "Not checked"}
CONDITION_NAMES = {"much_worse": "Much less green than usual", "worse": "Less green than usual",
                   "normal": "About usual", "better": "Greener than usual"}


def _nice(k):
    k = str(k or "-").replace("_", " ")
    return k[:1].upper() + k[1:]


def _num(v, d=0):
    if v is None:
        return "-"
    return f"{v:,.{d}f}"


def _litres(v):
    if not v:
        return "-"
    if v >= 1e7:
        return f"{v / 1e7:.1f} crore litres"
    if v >= 1e5:
        return f"{v / 1e5:.1f} lakh litres"
    return f"{v:,.0f} litres"


def _day(iso):
    if not iso:
        return "-"
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=base["Title"], fontSize=18, leading=22, textColor=GREEN, alignment=TA_LEFT,
                                spaceAfter=2),
        "sub": ParagraphStyle("s", parent=base["Normal"], fontSize=9.5, textColor=colors.HexColor("#56604f")),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontSize=12.5, leading=16, textColor=GREEN,
                             spaceBefore=10, spaceAfter=5),
        "body": ParagraphStyle("b", parent=base["Normal"], fontSize=9.5, leading=13),
        "small": ParagraphStyle("sm", parent=base["Normal"], fontSize=8, leading=10.5,
                                textColor=colors.HexColor("#56604f")),
        "cell": ParagraphStyle("c", parent=base["Normal"], fontSize=8.5, leading=10.5),
        "alert": ParagraphStyle("a", parent=base["Normal"], fontSize=12, leading=15, fontName="Helvetica-Bold"),
    }


def _table(rows, widths, header=True, font=8.5, zebra=True):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [("FONT", (0, 0), (-1, -1), "Helvetica", font),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style += [("FONT", (0, 0), (-1, 0), "Helvetica-Bold", font), ("BACKGROUND", (0, 0), (-1, 0), SOFT),
                  ("LINEBELOW", (0, 0), (-1, 0), 0.8, GREEN)]
    if zebra:
        for i in range(2 if header else 1, len(rows), 2):
            style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fafbf8")))
    t.setStyle(TableStyle(style))
    return t


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#56604f"))
    canvas.drawString(15 * mm, 9 * mm, "KrishiDrishti - satellite crop and irrigation advice. "
                                       "Use with field visits; it does not replace them.")
    canvas.drawRightString(A4[0] - 15 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def district_pdf(state, district, days=30):
    """-> PDF bytes."""
    rep = officer.district_report(state, district, days)
    alerts = db.alerts_for(state, district, 1)
    stats = officer.cached_stats(state, district)
    fields = rep["fields"]
    st = _styles()
    width = A4[0] - 30 * mm
    story = []

    today = dt.date.today()
    story.append(Paragraph(f"District report: {district}, {state}", st["title"]))
    story.append(Paragraph(f"Made on {_day(today.isoformat())} &nbsp;|&nbsp; field checks from the last {days} days "
                           f"(since {_day(rep['since'])})", st["sub"]))
    story.append(Spacer(1, 8))

    need = sum(1 for f in fields if f["water"] in ("now", "urgent") and not f["wait_rain"])
    stressed = sum(1 for f in fields if f["stress"] in ("moderate", "severe"))
    box = Table([["Fields checked by farmers", "Need water now (no rain coming)", "Crop under stress", "Water these fields need"],
                 [str(len(fields)), str(need), str(stressed), _litres(rep["litres_needed"])]],
                colWidths=[width / 4] * 4)
    box.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica", 8), ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#56604f")),
        ("FONT", (0, 1), (-1, 1), "Helvetica-Bold", 15), ("FONT", (3, 1), (3, 1), "Helvetica-Bold", 11),
        ("TEXTCOLOR", (1, 1), (1, 1), ORANGE), ("TEXTCOLOR", (2, 1), (2, 1), RED),
        ("BOX", (0, 0), (0, 1), 0.6, LINE), ("BOX", (1, 0), (1, 1), 0.6, LINE),
        ("BOX", (2, 0), (2, 1), 0.6, LINE), ("BOX", (3, 0), (3, 1), 0.6, LINE),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 1), (-1, 1), 7)]))
    story.append(box)

    # ---- irrigation alert
    story.append(Paragraph("Irrigation alert", st["h2"]))
    if alerts:
        a = alerts[0]
        det = a["detail"]
        tone = RED if det.get("irrigate_today") else BLUE if det.get("wait_rain") else GREEN
        block = [Paragraph(f"{_day(a['day'])} &nbsp;|&nbsp; {det.get('fields', 0)} fields", st["small"]),
                 Paragraph(a["title"], st["alert"])]
        block += [Paragraph(line, st["body"]) for line in a["body"].split("\n")]
        t = Table([[block]], colWidths=[width])
        t.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, 0), 4, tone), ("BACKGROUND", (0, 0), (-1, -1), SOFT),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 6),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        story.append(t)
        story.append(Spacer(1, 6))
        rows = [["Village", "Irrigate today", "Do not irrigate (rain coming)", "Next irrigation", "Water today"]]
        for v in det.get("villages", []):
            rows.append([v["village"],
                         f"{v['today']} field(s)" + (f", {v['urgent']} urgent" if v["urgent"] else "") if v["today"] else "-",
                         f"{v['wait']} field(s), ~{v['rain']} mm" if v["wait"] else "-",
                         _day(v["next"]), _litres(v["litres"])])
        story.append(_table(rows, [width * x for x in (0.22, 0.2, 0.26, 0.16, 0.16)]))
        if det.get("failed"):
            story.append(Paragraph(f"{det['failed']} field(s) could not be checked that day (no satellite or weather "
                                   "data).", st["small"]))
    else:
        story.append(Paragraph("No alert made yet for this district.", st["body"]))

    # ---- satellite
    story.append(Paragraph("Crop condition of all farmland (satellite)", st["h2"]))
    if stats:
        rows = [["Condition", "Farmland (ha)", "Share"]]
        seen = stats["seen_ha"] or 0
        for k, v in stats["hectares"].items():
            rows.append([CONDITION_NAMES.get(k, k), _num(v), f"{v / seen * 100:.0f}%" if seen else "-"])
        story.append(_table(rows, [width * 0.5, width * 0.25, width * 0.25]))
        share = f" ({stats['seen_share'] * 100:.0f}%)" if stats.get("seen_share") is not None else ""
        story.append(Paragraph(
            f"Sentinel-2 greenness from {_day(stats['start'])} to {_day(stats['end'])} compared with the same days in "
            f"earlier years, on land Dynamic World marks as crops. {_num(stats['seen_ha'])} of "
            f"{_num(stats['farm_ha'])} ha of farmland had a clear photo{share}. A field sown later than usual also "
            "looks less green than usual.", st["small"]))
    else:
        story.append(Paragraph("Not counted today. Press <b>Count hectares</b> in the dashboard, then download the "
                               "report again to include it.", st["body"]))

    if fields:
        # ---- villages
        story.append(Paragraph("Villages to visit first", st["h2"]))
        rows = [["Village", "Fields checked", "Need water", "Crop stressed"]]
        rows += [[v["village"], v["fields"], v["need_water"], v["stressed"]] for v in rep["villages"][:25]]
        story.append(_table(rows, [width * x for x in (0.4, 0.2, 0.2, 0.2)]))

        # ---- counts side by side
        w_rows = [["Water advice", "Fields"]] + [[WATER_NAMES[k], rep["water"].get(k, 0)] for k in WATER_NAMES]
        s_rows = [["Crop health", "Fields"]] + [[STRESS_NAMES[k], rep["stress"].get(k, 0)] for k in STRESS_NAMES]
        c_rows = [["Crop", "Fields"]] + [[_nice(c["crop"]), c["fields"]] for c in rep["crops"][:8]]
        col = (width - 12) / 3
        trio = Table([[_table(w_rows, [col * 0.72, col * 0.28]), _table(s_rows, [col * 0.72, col * 0.28]),
                       _table(c_rows, [col * 0.72, col * 0.28])]], colWidths=[col + 4] * 3)
        trio.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        story.append(KeepTogether([Paragraph("Advice, health and crops", st["h2"]), trio]))

        # ---- every field
        story.append(Paragraph("All checked fields (latest check of each field)", st["h2"]))
        rows = [["Date", "Village", "Crop", "Stage", "Health", "Water", "Apply mm", "Acres", "Location"]]
        for f in fields[:400]:
            rows.append([f["day"], Paragraph(f["village"] or "-", st["cell"]), _nice(f["crop"]), _nice(f["stage"]),
                         _nice(f["stress"]), "Rain coming" if f["wait_rain"] else _nice(f["water"]),
                         "-" if f["wait_rain"] else _num(f["apply_mm"]), _num(f["area_acres"], 2),
                         f"{f['lat']:.4f}, {f['lon']:.4f}"])
        story.append(_table(rows, [width * x for x in (0.11, 0.15, 0.11, 0.08, 0.1, 0.12, 0.08, 0.07, 0.18)], font=7.5))
        if len(fields) > 400:
            story.append(Paragraph(f"First 400 of {len(fields)} fields. Use Download CSV for all.", st["small"]))
    else:
        story.append(Paragraph("Checked fields", st["h2"]))
        story.append(Paragraph(f"No farmer in {district} checked a field in the last {days} days.", st["body"]))

    story.append(Paragraph("Notes", st["h2"]))
    for line in (
        "Water advice: FAO-56 crop water method with Open-Meteo weather and the 3-day rain forecast. "
        "If enough rain is coming, the advice is to wait.",
        "Crop health: greenness and leaf water from Sentinel-2 compared with normal for the crop and stage. "
        "Not yet compared with soil-moisture measurements.",
        "Only the field spot is stored. No farmer names or phone numbers.",
    ):
        story.append(Paragraph(f"- {line}", st["small"]))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                            bottomMargin=16 * mm, title=f"KrishiDrishti report {district}", author="KrishiDrishti")
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
