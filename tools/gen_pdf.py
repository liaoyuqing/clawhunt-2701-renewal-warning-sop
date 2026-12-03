# -*- coding: utf-8 -*-
"""Export docs/renewal-warning.md to docs/renewal-warning.pdf (CJK safe).
Usage: python tools/gen_pdf.py
"""
import os, re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "docs", "renewal-warning.md")
PDF = os.path.join(ROOT, "docs", "renewal-warning.pdf")

pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))

styles = getSampleStyleSheet()
h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontName="STSong-Light", fontSize=16, leading=22, spaceAfter=8)
h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName="STSong-Light", fontSize=13, leading=18, spaceAfter=6, spaceBefore=6)
h3 = ParagraphStyle("h3", parent=styles["Heading3"], fontName="STSong-Light", fontSize=11.5, leading=16, spaceAfter=4, spaceBefore=4)
body = ParagraphStyle("body", parent=styles["BodyText"], fontName="STSong-Light", fontSize=9.5, leading=14, spaceAfter=3)
quote = ParagraphStyle("quote", parent=body, leftIndent=10, textColor="#555555")

def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = t.replace("`", "")
    return t

story = []
lines = open(MD, encoding="utf-8").read().splitlines()
for ln in lines:
    s = ln.rstrip()
    if not s.strip():
        story.append(Spacer(1, 3)); continue
    if s.startswith("# "):
        story.append(Paragraph(inline(s[2:]), h1))
    elif s.startswith("## "):
        story.append(Paragraph(inline(s[3:]), h2))
    elif s.startswith("### "):
        story.append(Paragraph(inline(s[4:]), h3))
    elif s.startswith("> "):
        story.append(Paragraph(inline(s[2:]), quote))
    elif s.startswith("|"):
        story.append(Paragraph(inline(s.strip("|").replace("|", " | ")), body))
    elif re.match(r"^[-*] ", s):
        story.append(Paragraph("\u2022 " + inline(s[2:]), body))
    elif re.match(r"^\d+\. ", s):
        story.append(Paragraph(inline(s), body))
    else:
        story.append(Paragraph(inline(s), body))

doc = SimpleDocTemplate(PDF, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm)
doc.build(story)
print("wrote", PDF, os.path.getsize(PDF), "bytes")