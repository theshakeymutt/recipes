#!/usr/bin/env python3
"""Regenerate the static site in public/ from recipes.json (+ config.json). Standard library only;
QR codes on the pages need the 'segno' package (see README) and a base_url in config.json."""
import html, json, os, re, shutil, sys
import urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public")
try:
    import segno
except ImportError:
    segno = None

def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower().replace("'", "")).strip("-")

def load():
    recipes = json.load(open(os.path.join(ROOT, "recipes.json")))
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    for r in recipes:
        r.setdefault("slug", slugify(r["title"]))
    return recipes, cfg

def recipe_url(cfg, r):
    base = cfg.get("base_url", "").rstrip("/")
    return base + "/r/" + r["slug"] + ".html" if base else None

def qr_svg(url):
    if not (segno and url):
        return ""
    q = segno.make(url, error="m")
    m = [list(r) for r in q.matrix]; n = len(m); b = 4; d = []
    for y, row in enumerate(m):
        x = 0
        while x < n:
            if row[x]:
                s = x
                while x < n and row[x]: x += 1
                d.append("M%d %dh%dv1h-%dz" % (s + b, y + b, x - s, x - s))
            else: x += 1
    size = n + 2 * b
    return ('<svg viewBox="0 0 %d %d" role="img" aria-label="QR code that opens this recipe"><rect width="%d" height="%d" fill="#fff"/>'
            '<path d="%s" fill="#000"/></svg>' % (size, size, size, size, "".join(d)))

DEFAULT_CATEGORIES = ["Daily Mains", "Soups", "Salad Dressings", "Other"]

def categories(cfg):
    return list(cfg.get("categories") or DEFAULT_CATEGORIES)

def category_of(r, cats):
    """The recipe's category if it is one of the configured headings (case-insensitive), else "Other"."""
    c = (r.get("category") or "").strip().lower()
    for k in cats:
        if k.lower() == c:
            return k
    for k in cats:
        if k.lower() == "other":
            return k
    return cats[-1]

def cat_id(name):
    return "cat-" + slugify(name)


def yield_words(r):
    """(singular, plural) of the yield unit: "servings" by default, or yieldLabel e.g. "batch"."""
    one = (r.get("yieldLabel") or "serving").strip()
    many = (r.get("yieldLabelPlural") or (one + "s" if not one.endswith("s") else one)).strip()
    return one, many

def makes_text(r):
    one, many = yield_words(r)
    n = r["baseServings"]
    return "Makes %s %s" % (n, one if n == 1 else many)


E = html.escape
CATEGORIES = categories(json.load(open(os.path.join(ROOT, "config.json"))))
ADD_TO = "covekoala98+recipes@mail.grokbot.com"
ADD_SUBJECT = "New recipe: "
ADD_BODY = (
    "Recipe name: \n"
    "Category (%s): \n" % ", ".join(CATEGORIES[:-1] + ["or " + CATEGORIES[-1]] if len(CATEGORIES) > 1 else CATEGORIES) +
    "Your name: \n"
    "Servings this makes: \n\n"
    "Ingredients (one per line with amounts):\n\n\n"
    "Steps:\n\n\n"
    "Notes:\n\n"
    "No time to type it? Staff can attach a photo of a recipe card instead.\n"
)
ADD_NOTE = "Email a recipe (or a photo of one) and it\u2019ll show up here with a printable card."

def add_recipe_href():
    # quote with safe="" so + in the address becomes %2B and never turns into a space
    return "mailto:%s?subject=%s&body=%s" % (
        urllib.parse.quote(ADD_TO, safe="@"),
        urllib.parse.quote(ADD_SUBJECT, safe=""),
        urllib.parse.quote(ADD_BODY, safe=""),
    )

def head(title, depth):
    p = "../" * depth
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><link rel="stylesheet" href="%sstyle.css"></head><body>'
            '<header class="brand"><a href="%sindex.html">The Shakey Mutt &middot; Recipe book</a></header><main>' % (E(title), p, p))

def recipe_page(r, cfg):
    url = recipe_url(cfg, r)
    sample = '<p class="notice notice-screen"><b>Sample recipe.</b> This shows how a Shakey Mutt recipe page works. It is not a house recipe.</p>' if r.get("sample") else ""
    steps = "".join(("<li><b>%s</b>%s</li>" % (E(s["title"]), E(s.get("detail", "")))) if s.get("detail") else ("<li>%s</li>" % E(s["title"])) for s in r["steps"])
    notes = ""
    if r.get("notes"):
        notes = "<h2>%s</h2><ul>%s</ul>" % (E(r.get("notesHeading", "Notes")), "".join("<li>%s</li>" % E(n) for n in r["notes"]))
    qr = qr_svg(url)
    qrblock = '<h2>Recipe card</h2><div class="qr">%s<p><b>Scan to adjust servings</b></p></div>' % qr if qr else ""
    src = ""
    if r.get("sourceUrl"):
        src = '<p class="src">%s <a href="%s">%s</a></p>' % (E(r.get("credit", "Source:")), E(r["sourceUrl"]), E(r.get("sourceLabel", r["sourceUrl"])))
    elif r.get("sourceLabel"):
        src = '<p class="src">%s %s</p>' % (E(r.get("credit", "Source:")), E(r["sourceLabel"]))
    meta = E(makes_text(r)) + (" &middot; " + E(r["equipment"]) if r.get("equipment") else "") + (" &middot; " + E(r["time"]) if r.get("time") else "") + (" &middot; Submitted by " + E(r["submittedBy"]) if r.get("submittedBy") else "")
    yone, ymany = yield_words(r)
    ylab = ymany[:1].upper() + ymany[1:]
    data = json.dumps(r).replace("</", "<\\/")
    return (head(r["title"], 1) + '<span class="badge cat-label">%s</span> ' % E(category_of(r, CATEGORIES)) + ('<span class="badge">Sample recipe</span>' if r.get("sample") else '')
        + "<h1>%s</h1><p class=\"meta\">%s</p>" % (E(r["title"]), meta) + sample
        + '<div class="scaler"><div class="row"><button id="minus" aria-label="Less">&minus;</button>'
          '<input id="servings" type="number" inputmode="decimal" min="1" step="any" value="%s" aria-label="%s">'
          '<button id="plus" aria-label="More">+</button></div>'
          '<div class="sub">%s &middot; <span id="factor"></span></div><div id="warn" hidden>Type a number above 0, up to 1000. Showing the original amounts until then.</div>'
          '<div class="tools"><span id="units" class="seg"><button data-sys="US" aria-pressed="true">US</button><button data-sys="Metric" aria-pressed="false">Metric</button></span>'
          '<button class="btn" id="reset">Reset</button><button class="btn" id="print">Print card</button></div>'
          '<p class="only-print" id="print-servings"></p></div>' % (r["baseServings"], E(ylab), E(ylab))
        + '<h2 id="ing-head">Ingredients</h2><ul class="ing" id="ingredients"></ul>'
        + "<h2>%s</h2><ol class=\"steps\">%s</ol>" % (E(r.get("methodHeading", "Method")), steps) + notes + qrblock + src
        + '<p class="add-small no-print"><a href="%s">+ Add a recipe</a></p>' % E(add_recipe_href())
        + '</main><script>window.RECIPE=%s;</script><script src="../app.js"></script></body></html>' % data)

def index_page(recipes):
    groups = []
    for k in CATEGORIES:
        groups.append((k, [r for r in recipes if category_of(r, CATEGORIES) == k]))
    # every configured heading is shown, even when empty
    jumps = "".join('<a href="#%s">%s</a>' % (cat_id(k), E(k)) for k, rs in groups)
    sections = ""
    for k, rs in groups:
        items = "".join(
            '<li data-name="%s"><a href="r/%s.html"><b>%s</b><span class="sub-line">Makes %s%s</span></a></li>' % (
                E(r["title"].lower(), quote=True), r["slug"], E(r["title"]), E(makes_text(r).replace("Makes ", "")),
                " &middot; <span class=\"badge\">Sample</span>" if r.get("sample") else "")
            for r in sorted(rs, key=lambda r: r["title"].lower()))
        body = ('<ul class="book">%s</ul>' % items) if rs else '<p class="empty-cat">No recipes yet</p>'
        sections += '<section class="cat" id="%s" data-cat><h2>%s</h2>%s</section>' % (cat_id(k), E(k), body)
    search = ('<div class="search no-print"><input id="search" type="search" placeholder="Search recipes" '
              'aria-label="Search recipes by name" autocomplete="off"></div>') if recipes else ""
    nav = '<nav class="jumps no-print" aria-label="Jump to a heading">%s</nav>' % jumps if len(groups) > 0 else ""
    return (head("The Shakey Mutt recipe book", 0) + "<h1>Recipe book</h1><p class=\"meta\">Open a recipe, set the servings, and every amount scales.</p>"
            + search + nav + sections
            + '<p id="no-match" class="meta" hidden>No recipes match that search.</p>'
            + '<div class="add-box"><a class="add-btn" href="%s">+ Add a recipe</a><p class="add-note">%s</p></div>' % (E(add_recipe_href()), E(ADD_NOTE))
            + SEARCH_JS + '</main></body></html>')

SEARCH_JS = """<script>
(function () {
  var box = document.getElementById("search");
  if (!box) return;
  var none = document.getElementById("no-match");
  box.addEventListener("input", function () {
    var q = box.value.trim().toLowerCase(), any = false;
    Array.prototype.forEach.call(document.querySelectorAll("section.cat"), function (sec) {
      var shown = 0;
      Array.prototype.forEach.call(sec.querySelectorAll("li[data-name]"), function (li) {
        var ok = !q || li.getAttribute("data-name").indexOf(q) !== -1;
        li.hidden = !ok;
        if (ok) shown++;
      });
      // while searching, hide sections with no match; with an empty box, show every heading
      var hide = q !== "" && shown === 0;
      sec.hidden = hide;
      var jump = document.querySelector('.jumps a[href="#' + sec.id + '"]');
      if (jump) jump.hidden = hide;
      if (shown) any = true;
    });
    if (none) none.hidden = any || q === "";
  });
})();
</script>"""

def main():
    recipes, cfg = load()
    shutil.rmtree(os.path.join(PUB, "r"), ignore_errors=True)
    os.makedirs(os.path.join(PUB, "r"), exist_ok=True)
    for f in ("style.css", "app.js"):
        shutil.copy(os.path.join(ROOT, "tools", f), os.path.join(PUB, f))
    open(os.path.join(PUB, "index.html"), "w").write(index_page(recipes))
    open(os.path.join(PUB, ".nojekyll"), "w").write("")
    for r in recipes:
        open(os.path.join(PUB, "r", r["slug"] + ".html"), "w").write(recipe_page(r, cfg))
    print("Built %d recipe page(s) in %s" % (len(recipes), PUB))
    if not cfg.get("base_url"):
        print("NOTE: config.json base_url is empty, so pages have no QR code yet.")
if __name__ == "__main__":
    main()
