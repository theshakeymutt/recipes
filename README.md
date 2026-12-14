# The Shakey Mutt recipe site

Plain HTML/CSS/JS, no build tooling. `public/` is the whole site; host that folder anywhere.

## Add a recipe
1. Write the recipe as JSON (copy the shape of `recipes.json`; `qty` is a number or null, units: tsp tbsp cup lb clove or empty, optional `metric` {qty, unit g|ml}).
2. `/workspace/recipe-cards/.venv/bin/python tools/add_recipe.py my-recipe.json`
   - updates recipes.json, rebuilds public/, and (once config.json has base_url) writes cards/<slug>.pdf and .png with the QR.
3. Redeploy `public/`. Printed QR codes keep working because the URL is /r/<slug>.html and never changes.

Needs python packages segno + reportlab (installed in /workspace/recipe-cards/.venv) and pdftoppm.
## Config
`config.json` base_url = public address of the site, no trailing slash (e.g. https://USER.github.io/shakey-mutt-recipes).

## Publish
`tools/publish.sh my-recipe.json "Add my recipe"` adds the recipe, rebuilds the site and card, commits and pushes. Pages redeploys on its own.
`tools/publish.sh` with no file rebuilds everything and regenerates every card.
Live: https://theshakeymutt.github.io/recipes/
