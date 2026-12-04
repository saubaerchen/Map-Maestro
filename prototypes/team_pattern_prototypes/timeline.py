"""PROTOTYPE — throwaway (2026-11-24). Round timeline model for one team (default: Barça).

Unlike sge_pattern_prototypes/compute.py (one snapshot per round), every round keeps ALL snapshots:
each kill, the plant and the defuse, with the positions of every living player of BOTH teams
(callout, zone, facing). That is what the fake / tempo / after-first-kill / post-plant analyses need.

Input : data/site/{prefix}_2026_raw_responses.jsonl (official, core-filtered, names '{TAG} {pro}')
Usage : python prototypes/team_pattern_prototypes/timeline.py [prefix]
"""
import datetime
import json
import math
import os
import re
import statistics
import sys
from collections import Counter
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "live"))
sys.path.insert(0, os.path.join(ROOT, "prototypes", "sge_pattern_prototypes"))
from lib.stats_engine import get_team_side_per_round  # noqa: E402
from site_config import TEAMS, site_jsonl  # noqa: E402
from compute import WEAPONS, callouts, nearest, norm_xy, tier  # noqa: E402  (shared map/weapon helpers)

SPIKE_MS = 45000
ROUND_MS = 100000
FORWARD = re.compile(r"(Lobby|Main|T Spawn)")
ARMOR = {"822BCAB2-40A2-324E-C137-E09195AD7692": "heavy", "4DEC83D5-4902-9AB3-BED6-A7A390761157": "light",
         "B1B9086D-41BD-A516-5D29-E3B34A6F1644": "regen"}


def team_cfg(prefix):
    for key, c in TEAMS.items():
        if c["prefix"] == prefix:
            return key, c
    raise SystemExit(f"unknown prefix {prefix}")


def pos(mp, puuid, loc, view, name, us):
    nx, ny = norm_xy(mp, loc["x"], loc["y"])
    call, zone = nearest(mp, loc["x"], loc["y"])
    return {"p": name[puuid], "us": us, "nx": round(nx, 1), "ny": round(ny, 1), "call": call, "zone": zone,
            "wx": loc["x"], "wy": loc["y"], "view": round(view, 2) if view is not None else None}


def load(prefix="bar"):
    _, cfg = team_cfg(prefix)
    tag = cfg["tag"] + " "
    rounds, matches = [], []
    for line in open(site_jsonl(prefix), encoding="utf-8"):
        d = json.loads(line)
        mi = d["matchInfo"]
        mp = mi["map"]
        players = [p for p in d["players"] if p["teamId"] != "Neutral"]
        ours = [p for p in players if p["gameName"].startswith(tag)]
        team_id = ours[0]["teamId"]
        us = {p["puuid"] for p in ours}
        name = {p["puuid"]: p["gameName"].split(" ", 1)[-1] for p in players}
        opp_tag = Counter(p["gameName"].split(" ")[0] for p in players if p["teamId"] != team_id).most_common(1)[0][0]
        sides = get_team_side_per_round(SimpleNamespace(round_results=d["roundResults"]), us)
        rw = {t["teamId"]: t["roundsWon"] for t in d["teams"]}
        date = datetime.datetime.fromtimestamp(mi["gameStartMillis"] / 1000).strftime("%Y-%m-%d")
        matches.append({"matchId": mi["matchId"], "map": mp, "date": date, "opp": opp_tag,
                        "score": f"{rw.get(team_id, 0)}-{sum(v for k, v in rw.items() if k != team_id)}"})
        score = [0, 0]
        for rr in d["roundResults"]:
            rn = rr["roundNum"]
            side = "CT" if sides.get(rn) == "def" else "T"
            kills = sorted([k for ps in rr["playerStats"] for k in (ps.get("kills") or [])],
                           key=lambda k: k["timeSinceRoundStartMillis"])
            econ = {ps["puuid"]: ps.get("economy") or {} for ps in rr["playerStats"]}
            avg = statistics.mean([econ[p].get("loadoutValue", 0) for p in us if p in econ] or [0])
            oavg = statistics.mean([econ[p].get("loadoutValue", 0) for p in econ if p not in us and p in name] or [0])
            weapons = {name[p]: WEAPONS.get((econ[p].get("weapon") or "").upper(), ("?", "?"))[0] for p in us if p in econ}
            opp_weapons = {name[p]: WEAPONS.get((econ[p].get("weapon") or "").upper(), ("?", "?"))[0] for p in econ if p not in us and p in name}
            armor = {name[p]: ARMOR.get((econ[p].get("armor") or "").upper(), "none") for p in us if p in econ}
            snaps = []
            for k in kills:
                locs = [pos(mp, pl["puuid"], pl["location"], pl.get("viewRadians"), name, pl["puuid"] in us)
                        for pl in (k.get("playerLocations") or []) if pl["puuid"] in name and pl["puuid"] != k["victim"]]
                vloc = k.get("victimLocation")
                victim = pos(mp, k["victim"], vloc, None, name, k["victim"] in us) if vloc and k["victim"] in name else None
                fd = k.get("finishingDamage") or {}
                snaps.append({"t": round(k["timeSinceRoundStartMillis"] / 1000, 1), "kind": "kill",
                              "killer": name.get(k["killer"]), "victim": name.get(k["victim"]),
                              "usKill": k["killer"] in us, "usDeath": k["victim"] in us,
                              "weapon": WEAPONS.get((fd.get("damageItem") or "").upper(), (fd.get("damageItem") or fd.get("damageType"), ""))[0],
                              "pos": locs, "victimPos": victim})
            plant = None
            if rr.get("plantSite"):
                pt = rr["plantRoundTime"] / 1000
                locs = [pos(mp, pl["puuid"], pl["location"], pl.get("viewRadians"), name, pl["puuid"] in us)
                        for pl in (rr.get("plantPlayerLocations") or []) if pl["puuid"] in name]
                pnx, pny = norm_xy(mp, rr["plantLocation"]["x"], rr["plantLocation"]["y"])
                plant = {"t": round(pt, 1), "site": rr["plantSite"], "planter": name.get(rr.get("bombPlanter")),
                         "usPlanted": rr.get("bombPlanter") in us, "nx": round(pnx, 1), "ny": round(pny, 1),
                         "wx": rr["plantLocation"]["x"], "wy": rr["plantLocation"]["y"]}
                snaps.append({"t": round(pt, 1), "kind": "plant", "pos": locs, "site": rr["plantSite"]})
            if rr.get("defuseRoundTime"):
                locs = [pos(mp, pl["puuid"], pl["location"], pl.get("viewRadians"), name, pl["puuid"] in us)
                        for pl in (rr.get("defusePlayerLocations") or []) if pl["puuid"] in name]
                snaps.append({"t": round(rr["defuseRoundTime"] / 1000, 1), "kind": "defuse", "pos": locs})
            snaps.sort(key=lambda s: (s["t"], s["kind"] != "kill"))
            # man count after each event (from the kill list; snapshots only hold living players)
            alive = [5, 5]
            for s in snaps:
                if s["kind"] == "kill":
                    alive[0 if s["usDeath"] else 1] -= 1
                s["alive"] = list(alive)
            # round clock in game time (for timeout detection)
            start_ms = kills[0]["timeSinceGameStartMillis"] - kills[0]["timeSinceRoundStartMillis"] if kills else None
            end_ms = max([k["timeSinceRoundStartMillis"] for k in kills] + [rr.get("defuseRoundTime") or 0])
            if rr.get("roundResultCode") == "Detonate":
                end_ms = rr["plantRoundTime"] + SPIKE_MS
            elif rr.get("roundResult") == "Round timer expired":
                end_ms = ROUND_MS
            deaths = {s["victim"] for s in snaps if s["kind"] == "kill"}
            won = rr.get("winningTeam") == team_id
            rounds.append({
                "key": f"{mi['matchId']}|{rn + 1}", "matchId": mi["matchId"], "map": mp, "date": date, "opp": opp_tag,
                "round": rn + 1, "rn": rn, "half": "1st" if rn < 12 else ("2nd" if rn < 24 else "OT"), "side": side,
                "won": won, "result": rr.get("roundResult"), "ceremony": (rr.get("roundCeremony") or "").replace("Ceremony", ""),
                "tier": tier(avg, rn), "oppTier": tier(oavg, rn), "avg": round(avg), "oppAvg": round(oavg),
                "weapons": weapons, "oppWeapons": opp_weapons, "armor": armor, "scoreBefore": list(score),
                "snaps": snaps, "plant": plant, "fkT": snaps[0]["t"] if snaps and snaps[0]["kind"] == "kill" else None,
                "survivors": sorted(name[p] for p in us if name[p] not in deaths),
                "startMs": start_ms, "endMs": end_ms,
            })
            score[0 if won else 1] += 1
    return {"team": cfg["name"], "tag": cfg["tag"], "roster": cfg["roster"], "matches": matches, "rounds": rounds,
            "maps": sorted({r["map"] for r in rounds}, key=lambda m: -sum(1 for x in matches if x["map"] == m))}


def ours(snap):
    return [p for p in snap["pos"] if p["us"]]


def zone_counts(snap, us=True):
    return Counter(p["zone"] for p in snap["pos"] if p["us"] == us)


def dist(a, b):
    return math.hypot(a["wx"] - b["wx"], a["wy"] - b["wy"])


def map_callouts(maps):
    return {m: [{"label": c["label"], "nx": round(c["nx"], 1), "ny": round(c["ny"], 1)} for c in callouts(m)] for m in maps}


if __name__ == "__main__":
    D = load(sys.argv[1] if len(sys.argv) > 1 else "bar")
    R = D["rounds"]
    print(D["team"], len(D["matches"]), "maps,", len(R), "rounds,", sum(len(r["snaps"]) for r in R), "snapshots")
    print(Counter((r["map"], r["side"]) for r in R))
