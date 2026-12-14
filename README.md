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

## Categories (headings)
Each recipe can have a `"category"` field. The headings and their display order live in one place, the `"categories"` list in `config.json`:

    "categories": ["Daily Mains", "Soups", "Salad Dressings", "Other"]

- Matching ignores capital letters ("soups" counts as "Soups").
- A recipe with no `category`, or one that isn't in the list, is shown under **Other**.
- To add a heading, add it to that list in `config.json` (put it before "Other" to keep Other last), then run `tools/publish.sh`. The index heading, jump links, recipe-page label, card label and the email template's category line all follow that list.
- Every heading is always shown on the index, in order, even when empty (an empty one says "No recipes yet"). While a search is active, headings with no match are hidden.
- The index also has a search box that filters recipes by name.
