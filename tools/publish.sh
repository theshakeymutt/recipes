#!/usr/bin/env bash
# Add or update a recipe, rebuild the site and its QR card, then commit and push.
# GitHub Pages redeploys automatically after the push.
# Usage: tools/publish.sh path/to/recipe.json ["commit message"]
set -euo pipefail
cd "$(dirname "$0")/.."
PY=/workspace/recipe-cards/.venv/bin/python
[ -x "$PY" ] || PY=python3
if [ $# -ge 1 ]; then
  "$PY" tools/add_recipe.py "$1"
else
  # no recipe file: just rebuild and regenerate every card
  "$PY" - <<'EOF'
import json, os, subprocess, sys
sys.path.insert(0, "tools"); import build
recipes, cfg = build.load(); build.main()
os.makedirs("cards", exist_ok=True)
for r in recipes:
    url = build.recipe_url(cfg, r)
    if not url: continue
    t = "cards/.tmp.json"; json.dump(r, open(t, "w"))
    subprocess.check_call([sys.executable, "tools/make_card.py", t, url, "cards/" + r["slug"]])
    os.remove(t)
EOF
fi
git add -A
if git diff --cached --quiet; then echo "Nothing changed."; exit 0; fi
git commit -q -m "${2:-Update recipes}"
git push -q origin main
echo "Pushed. Pages usually updates within a minute: $(python3 -c "import json;print(json.load(open('config.json'))['base_url'])")/"
