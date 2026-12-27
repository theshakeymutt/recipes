"""Compact layout for recipe cards that don't fit the normal one-column card (used by make_card.py)."""
import io, os, sys, tempfile, shutil
import segno
from reportlab.lib.pagesizes import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader, simpleSplit

def fit(recipe, url, out, overlaps):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    for twocol in (True, False):
        for k in (1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7):
            tmp = tempfile.mktemp(suffix=".pdf")
            render(recipe, url, tmp, k, twocol)
            ok = not overlaps(tmp)
            if ok:
                shutil.move(tmp, out + ".pdf")
                print("Note: used compact card layout (scale %.2f, two columns: %s)" % (k, twocol), file=sys.stderr)
                return
            os.remove(tmp)
    print("WARNING: card content runs into the QR area; shorten the steps for a printed card.", file=sys.stderr)

def render(recipe, url, path, k, twocol):
    # reuse the helpers from make_card by importing its module-level functions is not possible
    # (it runs on import), so the small formatting helpers are repeated here.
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
        import json
        try:
            cfg = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")))
            cats = cfg.get("categories") or ["Daily Mains", "Soups", "Salad Dressings", "Other"]
        except Exception:
            cats = ["Daily Mains", "Soups", "Salad Dressings", "Other"]
        c = (recipe.get("category") or "").strip().lower()
        for k_ in cats:
            if k_.lower() == c: return k_
        return "Other" if "Other" in cats else cats[-1]
    W, H = 5.5 * inch, 8.5 * inch
    m = 0.35 * inch; BR = (0.36, 0.2, 0.1); INK = (0.12, 0.12, 0.12)
    S = lambda v: v * k
    c = canvas.Canvas(path, pagesize=(W, H))
    c.setFillColorRGB(*BR); c.rect(0, H - 0.5 * inch, W, 0.5 * inch, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 11); c.drawString(m, H - 0.32 * inch, "THE SHAKEY MUTT  \u00b7  RECIPE CARD")
    c.setFont("Helvetica-Bold", 8)
    c.drawRightString(W - m, H - 0.32 * inch, category_label(recipe).upper() + ("  \u00b7  SAMPLE" if recipe.get("sample") else ""))
    y = H - 0.85 * inch; c.setFillColorRGB(*INK); fs = 17
    for l in simpleSplit(recipe["title"], "Helvetica-Bold", fs, W - 2 * m):
        c.setFont("Helvetica-Bold", fs); c.drawString(m, y, l); y -= fs + 3
    c.setFont("Helvetica", 10); c.setFillColorRGB(0.35, 0.35, 0.35)
    c.drawString(m, y - 2, makes_text(recipe) + ((" \u00b7 " + recipe["equipment"]) if recipe.get("equipment") else "") + ((" \u00b7 " + recipe["time"]) if recipe.get("time") else "")); y -= 18
    c.setStrokeColorRGB(*BR); c.setLineWidth(1.2); c.line(m, y, W - m, y); y -= S(14)
    c.setFillColorRGB(*BR); c.setFont("Helvetica-Bold", S(10)); c.drawString(m, y, "INGREDIENTS"); y -= S(13)
    c.setFillColorRGB(*INK)
    ifs = S(8.6)
    WRITTEN = any(i.get("amountText") for i in recipe["ingredients"])
    if WRITTEN and not twocol:
        from reportlab.pdfbase.pdfmetrics import stringWidth
        for i in recipe["ingredients"]:
            a, n = line(i)
            aw = stringWidth(a, "Helvetica-Bold", ifs) + 6 if a else 0
            c.setFillColorRGB(*INK)
            if aw > (W - 2 * m) * 0.5:
                pl = simpleSplit(a, "Helvetica-Bold", ifs, W - 2 * m)
                c.setFont("Helvetica-Bold", ifs)
                for j, l in enumerate(pl):
                    c.drawString(m, y - j * S(10), l)
                y -= len(pl) * S(10)
                aw = 10
            else:
                c.setFont("Helvetica-Bold", ifs); c.drawString(m, y, a)
            parts = simpleSplit(n, "Helvetica", ifs, W - 2 * m - aw) or [""]
            c.setFont("Helvetica", ifs)
            for j, l in enumerate(parts):
                c.drawString(m + aw, y - j * S(10), l)
            y -= S(11.2) + (len(parts) - 1) * S(10)
    elif not twocol:
        for i in recipe["ingredients"]:
            a, n = line(i)
            c.setFont("Helvetica-Bold", ifs); c.drawString(m, y, a)
            c.setFont("Helvetica", ifs); c.drawString(m + 1.35 * inch, y, n); y -= S(11.2)
    else:
        ings = recipe["ingredients"]; rows = (len(ings) + 1) // 2
        colw = (W - 2 * m) / 2; aw = 0.8 * inch
        for r_ in range(rows):
            extra = 1
            for ci in range(2):
                idx = ci * rows + r_
                if idx >= len(ings): continue
                a, n = line(ings[idx]); x = m + ci * colw
                c.setFont("Helvetica-Bold", ifs)
                if WRITTEN:
                    # written portion on its own bold line(s), name wrapped underneath
                    pl = simpleSplit(a, "Helvetica-Bold", ifs, colw - 8) if a else []
                    for j, l in enumerate(pl):
                        c.drawString(x, y - j * S(10), l)
                    c.setFont("Helvetica", ifs)
                    parts = simpleSplit(n, "Helvetica", ifs, colw - 16) or [""]
                    for j, l in enumerate(parts):
                        c.drawString(x + 8, y - (j + len(pl)) * S(10), l)
                    extra = max(extra, len(parts) + len(pl))
                    continue
                c.drawString(x, y, a)
                c.setFont("Helvetica", ifs)
                parts = simpleSplit(n, "Helvetica", ifs, colw - aw - 8)
                extra = max(extra, len(parts))
                for j, l in enumerate(parts):
                    c.drawString(x + aw, y - j * S(10), l)
            y -= S(11.2) + (extra - 1) * S(10)
    y -= S(6)
    c.setFillColorRGB(*BR); c.setFont("Helvetica-Bold", S(10)); c.drawString(m, y, recipe.get("methodHeading", "Method").upper()); y -= S(12.5)
    c.setFillColorRGB(*INK)
    for kk, s in enumerate(recipe["steps"], 1):
        c.setFont("Helvetica-Bold", S(8)); c.drawString(m, y, "%d." % kk)
        for l in simpleSplit((s["title"] + ": " + s["detail"]) if s.get("detail") else s["title"], "Helvetica", S(8), W - 2 * m - 14):
            c.setFont("Helvetica", S(8)); c.drawString(m + 14, y, l); y -= S(9.6)
        y -= S(2.4)
    if recipe.get("notes"):
        y -= S(4)
        c.setFillColorRGB(*BR); c.setFont("Helvetica-Bold", S(10)); c.drawString(m, y, recipe.get("notesHeading", "Notes").upper()); y -= S(12.5)
        c.setFillColorRGB(*INK)
        for n in recipe["notes"]:
            for l in simpleSplit(n, "Helvetica", S(8), W - 2 * m - 14):
                c.setFont("Helvetica", S(8)); c.drawString(m + 14, y, l); y -= S(9.6)
            y -= S(2.4)
    buf = io.BytesIO(); segno.make(url, error="m").save(buf, kind="png", scale=12, border=2); buf.seek(0)
    qs = 1.5 * inch
    c.drawImage(ImageReader(buf), W - m - qs, 0.55 * inch, qs, qs)
    c.setFont("Helvetica-Bold", 9.5); c.setFillColorRGB(*INK); c.drawString(m, 1.35 * inch, "Scan to adjust servings")
    c.setFont("Helvetica", 7.5); c.setFillColorRGB(0.35, 0.35, 0.35)
    for kk, l in enumerate(simpleSplit("Opens this recipe on your phone. Set the servings and every amount scales.", "Helvetica", 7.5, W - 2 * m - qs - 14)):
        c.drawString(m, 1.2 * inch - kk * 9, l)
    c.setFont("Helvetica", 6.5)
    if recipe.get("sourceLabel"): c.drawString(m, 0.3 * inch, "Source: " + recipe.get("sourceShort", recipe["sourceLabel"]))
    elif recipe.get("submittedBy"): c.drawString(m, 0.3 * inch, "Submitted by " + recipe["submittedBy"])
    c.showPage(); c.save()
