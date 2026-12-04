"""Add per-round rows to each data/{prefix}_{map}_site_stats.json so the site can recount the
site-stats table under the economy filter (app.js `siteStatsFromRounds`).

The legacy build_team_site_stats_bundle.py writes only totals and is not edited (see build_site.py).
This module rebuilds the same numbers round by round, using the legacy module's own side/team
helpers, and refuses to write if its totals differ from the legacy ones.

Row keys: m matchId, r roundNum (0-based, as in economy.json), w team won (0/1), c roundResultCode,
s plant site ("" = none), pt plant time s, fk team's first kill s,
fp FK->plant s (T) / first kill after plant s (CT), dt plant->defuse s (CT, won rounds).

Runs at the end of build_site.build_per_team; standalone: python scripts/live/site_stats_rounds.py [--team key]
"""
import argparse
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_config import MAP_SITES, PUBLISH_DIR, TEAMS, site_jsonl  # noqa: E402


def round_rows(match_obj, team_tag, legacy):
    team_id = legacy.detect_team_id(match_obj, team_tag + " ")
    if not team_id:
        return [], []
    puuids = legacy.get_team_puuids(match_obj, team_id)
    rrs = match_obj.get("roundResults", [])
    sides = legacy.get_team_side_per_round(SimpleNamespace(round_results=rrs), puuids)
    mid = match_obj["matchInfo"]["matchId"]
    t_rows, ct_rows = [], []
    for rr in rrs:
        side = sides.get(rr.get("roundNum"))
        if side not in ("atk", "def"):
            continue
        kills = sorted(k["timeSinceRoundStartMillis"] for ps in rr.get("playerStats", [])
                       if ps.get("puuid") in puuids for k in ps.get("kills", [])
                       if k.get("timeSinceRoundStartMillis") is not None
                       # fall deaths / self-kills are not kills (same filter as the legacy site-stats script)
                       and k.get("killer") != k.get("victim")
                       and (k.get("finishingDamage") or {}).get("damageType") != "Fall")
        plant = rr.get("plantRoundTime") or 0
        defuse = rr.get("defuseRoundTime") or 0
        won = rr.get("winningTeam") == team_id
        row = {"m": mid, "r": rr.get("roundNum"), "w": int(won), "c": rr.get("roundResultCode", ""),
               "s": str(rr.get("plantSite") or "").upper() if plant > 0 else ""}
        if plant > 0:
            row["pt"] = plant / 1000
        if kills:
            row["fk"] = kills[0] / 1000
        if side == "atk":
            if plant > 0 and kills and kills[0] < plant:
                row["fp"] = (plant - kills[0]) / 1000
            t_rows.append(row)
        else:
            after = [t for t in kills if t > plant] if plant > 0 else []
            if after:
                row["fp"] = (after[0] - plant) / 1000
            if plant > 0 and won and defuse > plant:
                row["dt"] = (defuse - plant) / 1000
            ct_rows.append(row)
    return t_rows, ct_rows


def totals(rows, sites, side, legacy):
    """Same aggregation as legacy compute_stats, from rows (the consistency check)."""
    avg, pct = legacy.avg, legacy.pct
    planted = [r for r in rows if r["s"] in sites]
    out = {"total_rounds": len(rows), "avg_fk_time": avg([r["fk"] for r in rows if "fk" in r])}
    kills = sum(1 for r in rows if r["w"] and r["c"] == "Elimination")
    out["won_by_kills"] = kills
    if side == "t":
        out["won_by_explosion"] = sum(1 for r in rows if r["w"] and r["c"] == "Detonate")
        out["rounds_won"] = sum(r["w"] for r in rows)
        out["sites"] = {s: {"plant_count": sum(1 for r in planted if r["s"] == s),
                            "pct_win": pct(sum(r["w"] for r in planted if r["s"] == s), sum(1 for r in planted if r["s"] == s)),
                            "avg_plant_time": avg([r["pt"] for r in planted if r["s"] == s]),
                            "fk_to_plant_avg": avg([r["fp"] for r in planted if r["s"] == s and "fp" in r])} for s in sites}
    else:
        out["won_by_defuse"] = sum(r["w"] for r in planted)
        out["rounds_won"] = sum(r["w"] for r in rows)   # incl. time-out wins (Vincent, 2026-12-04)
        out["sites"] = {s: {"plant_count": sum(1 for r in planted if r["s"] == s),
                            "defuse_count": sum(r["w"] for r in planted if r["s"] == s),
                            "avg_defuse_time": avg([r["dt"] for r in planted if r["s"] == s and "dt" in r]),
                            "fk_after_plant_avg": avg([r["fp"] for r in planted if r["s"] == s and "fp" in r])} for s in sites}
    return out


def mismatches(want, got, path=""):
    if isinstance(got, dict):
        return [x for k, v in got.items() for x in mismatches(want.get(k), v, f"{path}.{k}")]
    return [] if want == got else [f"{path}: legacy {want} vs rows {got}"]


def add_rounds(key, legacy=None):
    if legacy is None:
        from build_site import load_module
        legacy = load_module("build_team_site_stats_bundle")
    cfg = TEAMS[key]
    pre, tag = cfg["prefix"], cfg["tag"]
    jsonl = site_jsonl(pre)
    if not os.path.exists(jsonl):
        return 0
    matches = {}
    for line in open(jsonl, encoding="utf-8"):
        m = json.loads(line)
        matches[m["matchInfo"]["matchId"]] = m
    n = 0
    for f in sorted(Path(PUBLISH_DIR, "data").glob(f"{pre}_*_site_stats.json")):
        stats = json.loads(f.read_text(encoding="utf-8"))
        sites = MAP_SITES.get(stats.get("map"), list(stats["t_side"]["sites"]))
        t_rows, ct_rows = [], []
        for mm in stats.get("matches", []):
            if mm["matchId"] not in matches:
                raise SystemExit(f"{f.name}: match {mm['matchId']} not in {jsonl}")
            t, c = round_rows(matches[mm["matchId"]], tag, legacy)
            t_rows += t
            ct_rows += c
        bad = mismatches(stats["t_side"], totals(t_rows, sites, "t", legacy), "t_side") + \
            mismatches(stats["ct_side"], totals(ct_rows, sites, "ct", legacy), "ct_side")
        if bad:
            raise SystemExit(f"{f.name}: per-round rows disagree with the legacy totals:\n  " + "\n  ".join(bad))
        stats["t_side"]["rounds"] = t_rows
        stats["ct_side"]["rounds"] = ct_rows
        f.write_text(json.dumps(stats, separators=(",", ":")), encoding="utf-8")
        n += 1
    print(f"site-stats rounds {key}: {n} maps")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", action="append")
    a = ap.parse_args()
    for k in a.team or list(TEAMS):
        add_rounds(k)
