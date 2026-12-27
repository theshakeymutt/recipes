#!/usr/bin/env python3
"""Make a half-letter recipe card (PDF + PNG) with a QR code. Usage: make_card.py <recipe.json> <url> <out-basename>
Needs reportlab + segno (and pdftoppm for the PNG)."""
import io, json, os, subprocess, sys
import segno
from reportlab.lib.pagesizes import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader, simpleSplit

recipe = json.load(open(sys.argv[1])); url = sys.argv[2]; out = sys.argv[3]
FR = {0: "", 1: "1/8", 2: "1/4", 3: "3/8", 4: "1/2", 5: "5/8", 6: "3/4", 7: "7/8"}
PL = {"cup": "cups", "lb": "lbs", "clove": "cloves"}
def fmt(q):
    e8, t3 = round(q * 8) / 8, round(q * 3) / 3
    if abs(q - t3) < abs(q - e8) - 1e-9:
        w, r = divmod(round(q * 3), 3)
        return (str(w) if w else "") + (" " if w and r else "") + (str(r) + "/3" if r else "")
    w, r = divmod(round(q * 8), 8)
    return (str(w) if w else "") + (" " if w and r else "") + FR[r]
def line(i):
    if i.get("amountText"):
        return i["amountText"], i["name"] + (" (%s)" % i["note"] if i.get("note") else "")
    q, u = i["qty"], i.get("unit", "")
    s = fmt(q) if q is not None else ""
    if u: s += " " + (PL.get(u, u) if q > 1 else u)
    if i.get("metric"): s += " (%g %s)" % (i["metric"]["qty"], i["metric"]["unit"])
    return s, i["name"] + (" (%s)" % i["note"] if i.get("note") else "")

def makes_text(r):
    one = (r.get("yieldLabel") or "serving").strip()
    many = (r.get("yieldLabelPlural") or one + "s").strip()
    n = r["baseServings"]
    return "Makes %s %s" % (n, one if n == 1 else many)

def category_label(recipe):
    try:
        cfg = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")))
        cats = cfg.get("categories") or ["Daily Mains", "Soups", "Salad Dressings", "Other"]
    except Exception:
        cats = ["Daily Mains", "Soups", "Salad Dressings", "Other"]
    c = (recipe.get("category") or "").strip().lower()
    for k in cats:
        if k.lower() == c: return k
    return "Other" if "Other" in cats else cats[-1]

W, H = 5.5 * inch, 8.5 * inch
c = canvas.Canvas(out + ".pdf", pagesize=(W, H))
m = 0.35 * inch; BR = (0.36, 0.2, 0.1); INK = (0.12, 0.12, 0.12)
c.setFillColorRGB(*BR); c.rect(0, H - 0.5 * inch, W, 0.5 * inch, stroke=0, fill=1)
c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 11); c.drawString(m, H - 0.32 * inch, "THE SHAKEY MUTT  \u00b7  RECIPE CARD")
c.setFont("Helvetica-Bold", 8)
c.drawRightString(W - m, H - 0.32 * inch, category_label(recipe).upper() + ("  \u00b7  SAMPLE" if recipe.get("sample") else ""))
y = H - 0.85 * inch; c.setFillColorRGB(*INK); fs = 17
for l in simpleSplit(recipe["title"], "Helvetica-Bold", fs, W - 2 * m):
    c.setFont("Helvetica-Bold", fs); c.drawString(m, y, l); y -= fs + 3
c.setFont("Helvetica", 10); c.setFillColorRGB(0.35, 0.35, 0.35)
c.drawString(m, y - 2, makes_text(recipe) + ((" \u00b7 " + recipe["equipment"]) if recipe.get("equipment") else "") + ((" \u00b7 " + recipe["time"]) if recipe.get("time") else "")); y -= 18
c.setStrokeColorRGB(*BR); c.setLineWidth(1.2); c.line(m, y, W - m, y); y -= 14
c.setFillColorRGB(*BR); c.setFont("Helvetica-Bold", 10); c.drawString(m, y, "INGREDIENTS"); y -= 13
c.setFillColorRGB(*INK)
WRITTEN = any(i.get("amountText") for i in recipe["ingredients"])
for i in recipe["ingredients"]:
    a, n = line(i)
    if WRITTEN:
        # written portions can be long ("3 oz by volume (salad bowl filled to the marked fill line)"):
        # bold portion, then the name, wrapped across the full card width
        from reportlab.pdfbase.pdfmetrics import stringWidth
        aw = stringWidth(a, "Helvetica-Bold", 8.6) + 6 if a else 0
        c.setFillColorRGB(*INK)
        if aw > (W - 2 * m) * 0.5:
            # very long portion: wrap it, then the name on the following line(s), indented
            pl = simpleSplit(a, "Helvetica-Bold", 8.6, W - 2 * m)
            c.setFont("Helvetica-Bold", 8.6)
            for j, l in enumerate(pl):
                c.drawString(m, y - j * 10.4, l)
            y -= len(pl) * 10.4
            aw = 10
        else:
            c.setFont("Helvetica-Bold", 8.6); c.drawString(m, y, a)
        parts = simpleSplit(n, "Helvetica", 8.6, W - 2 * m - aw) or [""]
        c.setFont("Helvetica", 8.6)
        for j, l in enumerate(parts):
            c.drawString(m + aw, y - j * 10.4, l)
        y -= 11.2 + (len(parts) - 1) * 10.4
        continue
    c.setFont("Helvetica-Bold", 8.6); c.drawString(m, y, a)
    c.setFont("Helvetica", 8.6); c.drawString(m + 1.35 * inch, y, n); y -= 11.2
y -= 6
c.setFillColorRGB(*BR); c.setFont("Helvetica-Bold", 10); c.drawString(m, y, recipe.get("methodHeading", "Method").upper()); y -= 12.5
c.setFillColorRGB(*INK)
for k, s in enumerate(recipe["steps"], 1):
    c.setFont("Helvetica-Bold", 8); c.drawString(m, y, "%d." % k)
    for l in simpleSplit((s["title"] + ": " + s["detail"]) if s.get("detail") else s["title"], "Helvetica", 8, W - 2 * m - 14):
        c.setFont("Helvetica", 8); c.drawString(m + 14, y, l); y -= 9.6
    y -= 2.4
if recipe.get("notes"):
    y -= 4
    c.setFillColorRGB(*BR); c.setFont("Helvetica-Bold", 10); c.drawString(m, y, recipe.get("notesHeading", "Notes").upper()); y -= 12.5
    c.setFillColorRGB(*INK)
    for n in recipe["notes"]:
        for l in simpleSplit(n, "Helvetica", 8, W - 2 * m - 14):
            c.setFont("Helvetica", 8); c.drawString(m + 14, y, l); y -= 9.6
        y -= 2.4
if y < 2.2 * inch:
    print("WARNING: card content runs into the QR area; shorten the steps for a printed card.", file=sys.stderr)
buf = io.BytesIO(); segno.make(url, error="m").save(buf, kind="png", scale=12, border=2); buf.seek(0)
qs = 1.5 * inch
c.drawImage(ImageReader(buf), W - m - qs, 0.55 * inch, qs, qs)
c.setFont("Helvetica-Bold", 9.5); c.setFillColorRGB(*INK); c.drawString(m, 1.35 * inch, "Scan to adjust servings")
c.setFont("Helvetica", 7.5); c.setFillColorRGB(0.35, 0.35, 0.35)
for k, l in enumerate(simpleSplit("Opens this recipe on your phone. Set the servings and every amount scales.", "Helvetica", 7.5, W - 2 * m - qs - 14)):
    c.drawString(m, 1.2 * inch - k * 9, l)
c.setFont("Helvetica", 6.5)
if recipe.get("sourceLabel"): c.drawString(m, 0.3 * inch, "Source: " + recipe.get("sourceShort", recipe["sourceLabel"]))
elif recipe.get("submittedBy"): c.drawString(m, 0.3 * inch, "Submitted by " + recipe["submittedBy"])
c.showPage(); c.save()

def qr_overlap(pdf):
    """True if any body text (not the QR caption/footer) runs into the QR code area."""
    import re
    xml = subprocess.check_output(["pdftotext", "-bbox", pdf, "-"], text=True)
    for mm in re.finditer(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)"[^>]*>(.*?)</word>', xml):
        x0, y0, x1, y1 = map(float, mm.groups()[:4])
        if y0 > 60 and y1 < 500 and x1 > 3.5 * 72 - 4 and y1 > (8.5 - 2.05) * 72 - 2:
            return True
    return False

if qr_overlap(out + ".pdf"):
    # too long for one column at full size: compact it (two ingredient columns, then smaller text)
    import tempfile
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_card_compact
    make_card_compact.fit(recipe, url, out, qr_overlap)
subprocess.check_call(["pdftoppm", "-png", "-r", "300", "-singlefile", out + ".pdf", out])
print("Wrote", out + ".pdf and", out + ".png")
