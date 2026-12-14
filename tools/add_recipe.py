#!/usr/bin/env python3
"""Add or update a recipe, rebuild the site, and make its printable QR card.
Usage: python3 tools/add_recipe.py path/to/recipe.json   (a single recipe object; see recipes.json for the shape)
Same title/slug = update that recipe. Then deploy the public/ folder (see README)."""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build

REQUIRED = ["title", "baseServings", "ingredients", "steps"]
def check(r):
    for k in REQUIRED:
        if not r.get(k): sys.exit("Recipe is missing '%s'" % k)
    for i in r["ingredients"]:
        if not i.get("name") or "qty" not in i: sys.exit("Every ingredient needs 'name' and 'qty' (null for 'to taste'): %r" % i)
    for s in r["steps"]:
        if not s.get("title") or not s.get("detail"): sys.exit("Every step needs 'title' and 'detail': %r" % s)

def main():
    new = json.load(open(sys.argv[1])); check(new)
    new["slug"] = new.get("slug") or build.slugify(new["title"])
    path = os.path.join(ROOT, "recipes.json")
    recipes = json.load(open(path))
    recipes = [r for r in recipes if build.slugify(r["title"]) != new["slug"] and r.get("slug") != new["slug"]] + [new]
    json.dump(recipes, open(path, "w"), indent=1, ensure_ascii=False); open(path, "a").write("\n")
    build.main()
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    url = build.recipe_url(cfg, new)
    if not url:
        print("Set base_url in config.json to the public site address, then run this again to make the QR card."); return
    os.makedirs(os.path.join(ROOT, "cards"), exist_ok=True)
    tmp = os.path.join(ROOT, "cards", ".tmp.json"); json.dump(new, open(tmp, "w"))
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "make_card.py"), tmp, url, os.path.join(ROOT, "cards", new["slug"])])
    os.remove(tmp)
    print("Recipe URL:", url)
if __name__ == "__main__":
    main()
