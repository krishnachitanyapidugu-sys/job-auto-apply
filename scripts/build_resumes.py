"""Build tailored, 2-page A4 resume PDFs from a JSON fact bank.

usage: python build_resumes.py <profile-dir> [VariantKey ...]
  Reads  <profile-dir>/resume_bank.json  (see templates/resume_bank.example.json)
  Writes <profile-dir>/Resume_<VariantKey>.pdf  (no keys = every variant)

Only facts in resume_bank.json end up in the PDF. To tailor for a new company, add a
"variants" entry: tag line, summary aimed at the job description, skill-row order and
project / bullet order. Never invent metrics.
"""
import json, os, sys, platform
from reportlab.platypus import (SimpleDocTemplate, Paragraph, ListFlowable, HRFlowable, Table, TableStyle, Spacer, KeepTogether)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping


def register_fonts():
    """Use Segoe UI on Windows (or DejaVu if present elsewhere); fall back to Helvetica."""
    candidates = []
    if platform.system() == "Windows":
        d = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
        candidates.append([os.path.join(d, f) for f in ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf")])
    for d in ("/usr/share/fonts/truetype/dejavu", "/Library/Fonts", os.path.expanduser("~/Library/Fonts")):
        candidates.append([os.path.join(d, f) for f in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf")])
    for files in candidates:
        if all(os.path.exists(f) for f in files):
            for n, f in zip(("R", "R-B", "R-I", "R-BI"), files):
                pdfmetrics.registerFont(TTFont(n, f))
            addMapping("R", 0, 0, "R"); addMapping("R", 1, 0, "R-B"); addMapping("R", 0, 1, "R-I"); addMapping("R", 1, 1, "R-BI")
            return "R", "R-B", "R-I"
    return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"


REG, BOLD, ITAL = register_fonts()
BLUE = colors.HexColor("#1F4E79")
BODY = ParagraphStyle("b", fontName=REG, fontSize=9.4, leading=12.3)
NAME = ParagraphStyle("n", fontName=BOLD, fontSize=19, leading=23, alignment=1)
TAG = ParagraphStyle("t", fontName=BOLD, fontSize=9.6, leading=12.5, alignment=1, textColor=BLUE)
CONTACT = ParagraphStyle("c", fontName=REG, fontSize=8.4, leading=11, alignment=1, textColor=colors.HexColor("#333333"))
H = ParagraphStyle("h", fontName=BOLD, fontSize=10.6, leading=13, textColor=BLUE, spaceBefore=6)
PROJ = ParagraphStyle("p", fontName=BOLD, fontSize=9.4, leading=12.3, spaceBefore=4)
SKL = ParagraphStyle("k", fontName=BOLD, fontSize=9.2, leading=11.8)
SKV = ParagraphStyle("v", fontName=REG, fontSize=9.2, leading=11.8)


def bullets(items):
    return ListFlowable([Paragraph(i, BODY) for i in items], bulletType="bullet", start="•", leftIndent=11, bulletFontSize=7.5, bulletOffsetY=-1)


def head(t):
    return [Paragraph(t.upper(), H), HRFlowable(width="100%", thickness=1.1, color=BLUE, spaceBefore=1, spaceAfter=3)]


def row(l, r, ls=PROJ):
    t = Table([[Paragraph(l, ls), Paragraph(r, ParagraphStyle("r", parent=ls, alignment=2))]], colWidths=["72%", "28%"])
    t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return t


def link(url):
    shown = url.replace("https://", "").replace("http://", "").rstrip("/")
    return f"<link href='{url}'>{shown}</link>"


def build(bank, key, outdir):
    p, v = bank["person"], bank["variants"][key]
    contact = " · ".join([p["email"], p["phone"], p["city"]] + [link(u) for u in p.get("links", [])])
    s = [Paragraph(p["name"].upper(), NAME), Paragraph(v["tag"], TAG), Paragraph(contact, CONTACT)]
    s += head("Summary") + [Paragraph(v["summary"], BODY)]

    skills = bank["skills"]
    t = Table([[Paragraph(skills[k][0], SKL), Paragraph(skills[k][1], SKV)] for k in v["skills"]], colWidths=[138, None])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    s += head("Technical Skills") + [t]

    s += head("Professional Experience")
    for job in bank["experience"]:
        s.append(row(f"{job['company']} — {job['title']}", f"{job['location']} · {job['dates']}"))
    for pk, bks in v["order"]:
        pr = bank["projects"][pk]
        s.append(KeepTogether([Paragraph(f"{pr['title']}  <font name='{ITAL}' color='#555555' size='8.6'>{pr['stack']}</font>", PROJ),
                               bullets([pr["bullets"][b] for b in bks])]))
    if bank.get("leadership"):
        s += [Spacer(1, 3), Paragraph(bank["leadership"], BODY)]

    for section in bank.get("extra_sections", []):
        s += head(section["heading"])
        for item in section["items"]:
            if isinstance(item, dict):
                s += [Paragraph(f"{item['title']}  <font name='{ITAL}' color='#555555' size='8.6'>{item.get('meta', '')}</font>", PROJ)]
                if item.get("bullets"):
                    s.append(bullets(item["bullets"]))
            else:
                s.append(Paragraph(item, BODY))

    s += head("Education")
    for e in bank["education"]:
        s.append(row(f"<b>{e['degree']}</b> — {e['school']}", e["dates"], BODY))

    fname = f"Resume_{key}.pdf"
    path = os.path.join(outdir, fname)
    SimpleDocTemplate(path, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=30, bottomMargin=30,
                      title=f"{p['name']} — Resume", author=p["name"]).build(s)
    return path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    outdir = sys.argv[1]
    bank = json.load(open(os.path.join(outdir, "resume_bank.json"), encoding="utf-8"))
    keys = sys.argv[2:] or list(bank["variants"])
    for k in keys:
        print(build(bank, k, outdir))
