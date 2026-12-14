# Deploying (GitHub Pages, recommended)
Needs the user's GitHub account (free). After it is connected / `gh auth login` is done:
1. Create a public repo, e.g. shakey-mutt-recipes, and push the contents of public/ to its main branch (or push the whole project and publish /public).
2. Settings > Pages > deploy from branch main. Site: https://<user>.github.io/shakey-mutt-recipes/
3. Put that address in config.json as base_url (no trailing slash), run: tools/add_recipe.py on each recipe (or rerun build.py + make_card.py) to regenerate the QR cards.
For printed QR codes that never break, optionally attach a custom domain (e.g. recipes.<their domain>) later; the URLs /r/<slug>.html stay the same.
