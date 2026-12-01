"""Build the Cloudflare copy of the site: veto-history-site-publish/ -> site-cloudflare/.

Same files minus README.md/.nojekyll, and the VictimLoc teams (victim_loc: True in site_config) are left out of the
team dropdown (ACTIVE_TEAMS in app.js). Their data files stay in the copy, because TEAMS_CONFIG
references them; GitHub Pages keeps serving veto-history-site-publish/ unchanged.

Usage: python scripts/live/build_cloudflare_site.py && npx wrangler deploy
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_config import PUBLISH_DIR, ROOT, TEAMS  # noqa: E402

OUT_DIR = os.path.join(ROOT, "site-cloudflare")
VICTIM_TEAMS = {k for k, c in TEAMS.items() if c.get("victim_loc")}
SKIP_FILES = ("README.md", ".nojekyll")   # repo/GitHub-Pages files, not part of the site


def main():
    if os.path.isdir(OUT_DIR):
        shutil.rmtree(OUT_DIR)
    shutil.copytree(PUBLISH_DIR, OUT_DIR, ignore=shutil.ignore_patterns(*SKIP_FILES))

    app_path = os.path.join(OUT_DIR, "app.js")
    app = open(app_path, encoding="utf-8").read()
    pattern = re.compile(r"const ACTIVE_TEAMS = new Set\((\[.*?\])\);")
    m = pattern.search(app)
    if not m:
        sys.exit("ACTIVE_TEAMS not found in app.js; nothing deployed-ready was written")
    active = [k for k in json.loads(m.group(1)) if k not in VICTIM_TEAMS]
    app = app[:m.start()] + "const ACTIVE_TEAMS = new Set(" + json.dumps(active) + ");" + app[m.end():]
    open(app_path, "w", encoding="utf-8", newline="").write(app)
    print("site-cloudflare/ built; dropdown teams:", ", ".join(active))
    print("left out (VictimLoc):", ", ".join(sorted(VICTIM_TEAMS)))


if __name__ == "__main__":
    main()
