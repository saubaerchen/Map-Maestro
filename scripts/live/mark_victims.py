"""Mark the death-position dots of VictimLoc teams (victim_loc=True) with "deathPos": true.

A VictimLoc team (e.g. mirvictim) is built from exactly the same games and samples as its base team
(the team whose site JSONL is its esports_source), plus its own players' death positions. So every dot
the variant has and the base team does not is a death position. The legacy builders drop
prepare_site_data's isVictim flag, so this step restores it by comparing the two teams' published files.
The site's "Victims" toggle hides dots with deathPos=true. (Not "victim": kill points already use that
field for the killed player's name.) Only position panels are marked: thresholds, map control,
rotations, retake/post-plant. Sniper and All-FK points are kill events, which death positions do not change.

Runs at the end of build_site.py; also usable alone: python scripts/live/mark_victims.py
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_config import PUBLISH_DIR, TEAMS  # noqa: E402

ID_FIELDS = ("matchId", "roundNum", "player", "timeSincePlantMs", "site")


def _key(d):
    return tuple(d.get(k) for k in ID_FIELDS)


def _point_key(d):
    return json.dumps({k: v for k, v in d.items() if k != "deathPos"}, sort_keys=True)


def mark(v, b, counts):
    """Flag every point in v (variant) that has no counterpart in b (base). Returns nothing; edits v."""
    if isinstance(v, dict):
        for k, child in v.items():
            mark(child, b.get(k) if isinstance(b, dict) else None, counts)
    elif isinstance(v, list) and v:
        if all(isinstance(x, dict) and "normX" in x for x in v):          # dots (points / trail snapshots / players)
            left = Counter(_point_key(x) for x in (b or []) if isinstance(x, dict))
            for x in v:
                pk = _point_key(x)
                if left[pk] > 0:
                    left[pk] -= 1
                else:
                    x["deathPos"] = True
                    counts["victim"] += 1
                counts["dots"] += 1
        elif all(isinstance(x, dict) for x in v):                         # rounds / trails / snapshots
            base = {_key(x): x for x in (b or []) if isinstance(x, dict)}
            for x in v:
                mark(x, base.get(_key(x)), counts)
        elif all(isinstance(x, list) for x in v):                         # rotation rounds (list of trails)
            first = lambda r: _key(r[0]) if r and isinstance(r[0], dict) else None
            base = {first(r): r for r in (b or []) if isinstance(r, list)}
            for x in v:
                mark(x, base.get(first(x)), counts)


def _load_js(path):
    head, _, body = path.read_text(encoding="utf-8").partition("=")
    return head, json.loads(body.strip().rstrip(";"))


def _base_key(cfg):
    src = os.path.basename(cfg.get("esports_source", ""))
    pre = src.split("_2026_")[0]
    return next((k for k, c in TEAMS.items() if c["prefix"] == pre and not c.get("victim_loc")), None)


def mark_all():
    pub = Path(PUBLISH_DIR)
    for key, cfg in TEAMS.items():
        if not cfg.get("victim_loc"):
            continue
        base_key = _base_key(cfg)
        if not base_key:
            print(f"mark_victims {key}: no base team found")
            continue
        vp, bp = cfg["prefix"], TEAMS[base_key]["prefix"]
        total = Counter()
        # defensive-early-data.js: one file, both teams inside
        dfile = pub / "defensive-early-data.js"
        head, data = _load_js(dfile)
        if key in data and base_key in data:
            c = Counter()
            for side, maps in data[key].items():
                for m, info in maps.items():
                    mark(info.get("thresholds"), data[base_key].get(side, {}).get(m, {}).get("thresholds"), c)
            dfile.write_text(head + "= " + json.dumps(data) + ";\n", encoding="utf-8")
            total += c
        # map control + rotations
        vfile, bfile = pub / f"{vp}-map-control-data.js", pub / f"{bp}-map-control-data.js"
        if vfile.exists() and bfile.exists():
            vhead, vdata = _load_js(vfile)
            c = Counter()
            mark(vdata, _load_js(bfile)[1], c)
            vfile.write_text(vhead + "= " + json.dumps(vdata) + ";\n", encoding="utf-8")
            total += c
        # retake / post-plant position files
        for vf in sorted((pub / "data").glob(f"{vp}_*_positions_last3.json")):
            bf = pub / "data" / (bp + vf.name[len(vp):])
            if not bf.exists():
                continue
            vdata = json.loads(vf.read_text(encoding="utf-8"))
            c = Counter()
            mark(vdata, json.loads(bf.read_text(encoding="utf-8")), c)
            vf.write_text(json.dumps(vdata), encoding="utf-8")
            total += c
        print(f"mark_victims {key} (base {base_key}): {total['victim']} of {total['dots']} dots are death positions")


if __name__ == "__main__":
    mark_all()
