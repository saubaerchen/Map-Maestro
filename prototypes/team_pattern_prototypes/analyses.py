"""PROTOTYPE — throwaway (2026-11-24). Seven behaviour analyses on the round timeline (timeline.py).

  fakes      presence of 2+ players at another site before the plant, then plant elsewhere
  tempo      plant timing x execution shape (one lane / split, from geometry around the plant point)
  afterfk    what happens in the seconds after the first kill (quiet / push / rotate / plant)
  habits     does a player hold the same spot again after dying first there (vs. his normal repeat rate)
  timeouts   long gaps between rounds -> what changes in the round after
  postplant  post-plant spots and retakes / saves, by site and man count
  pistols    pistol-round plans and whether they repeat

Every item keeps its evidence as round keys "{matchId}|{round}".
Usage: python prototypes/team_pattern_prototypes/analyses.py [prefix]
"""
import math
import statistics
import sys
from collections import Counter, defaultdict

from timeline import FORWARD, dist, load

EARLY = 35            # first kill within 35s = positions still show the setup
FAKE_GAP = 8          # presence must be seen >= 8s before the plant (not the final convergence)
FAKE_MIN_T = 12       # ... and not before 12s (players still leaving spawn)
ON_SITE = 1500        # world units (~15 m) from the plant point = already on site
ONE_LANE_ARC = 75     # all approaching players within 75 degrees = one lane
SAME_SPOT = 1200      # world units (~12 m) = "same spot" for habits
QUIET = 15            # no kill / plant for 15s after the first kill = quiet
REACT = 5             # positions >= 5s after the first kill show the reaction
TIMEOUT_EXTRA = 40    # inter-round dead time >= game median + 40s = timeout / pause


def site_zone(z):
    return z in ("A", "B", "C")


def tempo_bucket(t):
    return "fast (<=30s)" if t <= 30 else ("standard (30-60s)" if t <= 60 else "late (>60s)")


def kills(r):
    return [s for s in r["snaps"] if s["kind"] == "kill"]


def us_pos(s):
    return [p for p in s["pos"] if p["us"]]


def fk(r):
    k = kills(r)
    return k[0] if k else None


def setup_pos(r, player):
    """Player's position at the first kill if that was early (setup still visible)."""
    f = fk(r)
    if not f or f["t"] > EARLY:
        return None
    for p in f["pos"]:
        if p["us"] and p["p"] == player:
            return p
    if f["victimPos"] and f["victimPos"]["us"] and f["victimPos"]["p"] == player:
        return f["victimPos"]
    return None


def rate(a, n):
    return round(100 * a / n) if n else None


def fmt_calls(ps):
    c = Counter(p["call"] for p in ps)
    return " · ".join(f"{k} {v}" if v > 1 else k for k, v in c.most_common())


# ---------------------------------------------------------------- fakes
def fakes(R):
    rows = []
    for r in R:
        if r["side"] != "T" or not r["plant"]:
            continue
        S, pt = r["plant"]["site"], r["plant"]["t"]
        pre = [s for s in kills(r) if s["t"] <= pt - FAKE_GAP]
        best = None
        for s in pre:
            if s["t"] < FAKE_MIN_T:
                continue
            c = Counter(p["zone"] for p in us_pos(s) if site_zone(p["zone"]) and p["zone"] != S and "Link" not in p["call"])
            for z, n in c.items():
                if n >= 2 and (not best or n > best["n"]):
                    best = {"zone": z, "n": n, "t": s["t"], "calls": fmt_calls([p for p in us_pos(s) if p["zone"] == z])}
        plant_snap = next(s for s in r["snaps"] if s["kind"] == "plant")
        row = {"key": r["key"], "map": r["map"], "site": S, "plantT": pt, "tier": r["tier"], "won": r["won"],
               "detectable": bool(pre), "type": "direct"}
        if best:
            left = sum(1 for p in us_pos(plant_snap) if p["zone"] == best["zone"] and "Link" not in p["call"])
            contact = [s for s in pre if s["victimPos"] and s["victimPos"]["zone"] == best["zone"]]
            row.update(fakeZone=best["zone"], fakeN=best["n"], fakeT=best["t"], fakeCalls=best["calls"],
                       stayed=left, usKillsThere=sum(s["usKill"] for s in contact), usDeathsThere=sum(s["usDeath"] for s in contact))
            if left >= 2:
                row["type"] = "two-site (players stayed)"
            elif row["usDeathsThere"] > row["usKillsThere"]:
                row["type"] = "switch after losing fights"
            else:
                row["type"] = "fake / switch"
        rows.append(row)
    summ = []
    for mp in sorted({x["map"] for x in rows}):
        rs = [x for x in rows if x["map"] == mp]
        det = [x for x in rs if x["detectable"]]
        fk_ = [x for x in rs if x["type"] in ("fake / switch", "switch after losing fights")]
        pairs = Counter(f'{x["fakeZone"]} -> {x["site"]}' for x in fk_)
        summ.append({"map": mp, "planted": len(rs), "detectable": len(det), "fakes": len(fk_),
                     "fakeWin": rate(sum(x["won"] for x in fk_), len(fk_)),
                     "directWin": rate(sum(x["won"] for x in rs if x["type"] == "direct"), sum(1 for x in rs if x["type"] == "direct")),
                     "pairs": pairs.most_common(), "twoSite": sum(x["type"].startswith("two-site") for x in rs),
                     "byTier": {t: f'{sum(1 for x in fk_ if x["tier"] == t)}/{sum(1 for x in det if x["tier"] == t)}' for t in ("pistol", "eco", "force", "full")}})
    return {"rows": rows, "summary": summ}


# ---------------------------------------------------------------- tempo x lanes
def lane_shape(r):
    """Geometry of the execution: angles of approaching players around the plant point."""
    pl = r["plant"]
    cand = [s for s in r["snaps"] if s["kind"] == "kill" and pl["t"] - 25 <= s["t"] <= pl["t"] - 3]
    snap = cand[-1] if cand else next(s for s in r["snaps"] if s["kind"] == "plant")
    ps = [p for p in us_pos(snap) if dist(p, pl) > ON_SITE and p["zone"] not in ("T Spawn", "CT Spawn")]
    if len(ps) < 2:
        return {"shape": "unclear (too few players approaching)", "lanes": fmt_calls(us_pos(snap)), "at": snap["t"]}
    ang = sorted(math.degrees(math.atan2(p["wy"] - pl["wy"], p["wx"] - pl["wx"])) % 360 for p in ps)
    gaps = [(ang[(i + 1) % len(ang)] - ang[i]) % 360 or 360 for i in range(len(ang))]
    arc = 360 - max(gaps)
    shape = "one lane" if arc <= ONE_LANE_ARC else "split"
    return {"shape": shape, "lanes": fmt_calls(ps), "arc": round(arc), "at": snap["t"]}


def tempo(R):
    rows = []
    for r in R:
        if r["side"] != "T":
            continue
        f = fk(r)
        row = {"key": r["key"], "map": r["map"], "tier": r["tier"], "won": r["won"], "fkT": f["t"] if f else None,
               "fkUs": f["usKill"] if f else None}
        if r["plant"]:
            row.update(site=r["plant"]["site"], plantT=r["plant"]["t"], tempo=tempo_bucket(r["plant"]["t"]), **lane_shape(r))
        else:
            row.update(site=None, tempo="no plant", shape="-", lanes="-")
        rows.append(row)
    plays = defaultdict(list)
    for x in rows:
        if x["site"]:
            plays[(x["map"], x["site"], x["tempo"], x["shape"])].append(x)
    table = []
    for (mp, site, tp, shape), xs in plays.items():
        lanes = Counter(c.rsplit(" ", 1)[0] if c[-1].isdigit() else c for x in xs for c in x["lanes"].split(" · "))
        table.append({"map": mp, "site": site, "tempo": tp, "shape": shape, "n": len(xs), "won": sum(x["won"] for x in xs),
                      "lanes": [f"{k} ({v})" for k, v in lanes.most_common(3)], "keys": [x["key"] for x in xs],
                      "tiers": dict(Counter(x["tier"] for x in xs))})
    table.sort(key=lambda t: (t["map"], -t["n"]))
    per_map = []
    for mp in sorted({x["map"] for x in rows}):
        xs = [x for x in rows if x["map"] == mp]
        per_map.append({"map": mp, "rounds": len(xs), "tempo": dict(Counter(x["tempo"] for x in xs)),
                        "shape": dict(Counter(x["shape"] for x in xs if x["site"])),
                        "winByTempo": {t: f'{sum(x["won"] for x in xs if x["tempo"] == t)}/{sum(1 for x in xs if x["tempo"] == t)}'
                                       for t in ("fast (<=30s)", "standard (30-60s)", "late (>60s)", "no plant")}})
    return {"rows": rows, "plays": table, "perMap": per_map}


# ---------------------------------------------------------------- after the first kill
def after_fk(R):
    rows = []
    for r in R:
        ks = kills(r)
        if not ks:
            continue
        f = ks[0]
        nxt = next((s for s in r["snaps"][1:] if s["t"] > f["t"]), None)
        gap = round(nxt["t"] - f["t"], 1) if nxt else None
        loc = f["victimPos"]
        react = next((s for s in r["snaps"] if s["t"] >= f["t"] + REACT), None)
        row = {"key": r["key"], "map": r["map"], "side": r["side"], "won": r["won"], "fkT": f["t"], "fkUs": f["usKill"],
               "fkZone": loc["zone"] if loc else None, "fkCall": loc["call"] if loc else None, "gap": gap,
               "pace": "no further event" if gap is None else ("fight continues (<5s)" if gap < 5 else ("active (5-15s)" if gap < QUIET else "quiet (15s+)"))}
        if loc and react:
            before = {p["p"]: p for p in us_pos(f)}
            after = {p["p"]: p for p in us_pos(react)}
            both = [p for p in after if p in before]
            closer = sum(1 for p in both if dist(after[p], loc) < dist(before[p], loc) - 800)
            moved = sum(1 for p in both if after[p]["zone"] != before[p]["zone"])
            fwd_b = sum(1 for p in both if FORWARD.search(before[p]["call"]))
            fwd_a = sum(1 for p in both if FORWARD.search(after[p]["call"]))
            row.update(reactT=react["t"], closer=closer, zoneChanges=moved, fwdBefore=fwd_b, fwdAfter=fwd_a, tracked=len(both))
        if r["side"] == "T":
            row["plant"] = r["plant"]["site"] if r["plant"] else None
            row["plantAfter"] = round(r["plant"]["t"] - f["t"], 1) if r["plant"] and r["plant"]["t"] > f["t"] else None
            row["sameSite"] = (r["plant"]["site"] == loc["zone"]) if r["plant"] and loc and site_zone(loc["zone"]) else None
        rows.append(row)
    groups = []
    for mp in ["All"] + sorted({x["map"] for x in rows}):
        for side in ("T", "CT"):
            for won_fk in (True, False):
                xs = [x for x in rows if (mp == "All" or x["map"] == mp) and x["side"] == side and x["fkUs"] == won_fk]
                if len(xs) < 3:
                    continue
                g = {"map": mp, "side": side, "fk": "won first kill" if won_fk else "lost first kill", "n": len(xs),
                     "roundWin": rate(sum(x["won"] for x in xs), len(xs)),
                     "pace": dict(Counter(x["pace"] for x in xs)),
                     "medGap": statistics.median([x["gap"] for x in xs if x["gap"] is not None] or [0]),
                     "quietKeys": [x["key"] for x in xs if x["pace"] == "quiet (15s+)"]}
                tr = [x for x in xs if "closer" in x]
                g["collapse"] = round(statistics.mean([x["closer"] for x in tr]), 1) if tr else None
                g["rotate"] = round(statistics.mean([x["zoneChanges"] for x in tr]), 1) if tr else None
                if side == "CT":
                    push = [x for x in tr if x["fwdAfter"] > x["fwdBefore"]]
                    g["push"] = rate(len(push), len(tr))
                    g["pushKeys"] = [x["key"] for x in push]
                else:
                    pl = [x for x in xs if x["plantAfter"] is not None]
                    ss = [x for x in xs if x["sameSite"] is not None]
                    g["plantRate"] = rate(len(pl), len(xs))
                    g["plantAfterMed"] = statistics.median([x["plantAfter"] for x in pl]) if pl else None
                    g["sameSite"] = f'{sum(x["sameSite"] for x in ss)}/{len(ss)}'
                    g["switchKeys"] = [x["key"] for x in ss if not x["sameSite"]]
                groups.append(g)
    return {"rows": rows, "groups": groups}


# ---------------------------------------------------------------- individual habits
def habits(R, roster):
    by_match = defaultdict(list)
    for r in R:
        by_match[(r["matchId"], r["side"])].append(r)
    pairs = []
    for (_, side), rs in by_match.items():
        rs.sort(key=lambda r: r["rn"])
        for a, b in zip(rs, rs[1:]):
            gap = b["rn"] - a["rn"]
            if not (gap == 1 or (gap == 2 and a["rn"] >= 23)):   # next round on the same side (OT alternates)
                continue
            f = fk(a)
            for p in roster:
                pa, pb = setup_pos(a, p), setup_pos(b, p)
                if not pb:
                    continue
                died_first = bool(f and f["usDeath"] and f["victim"] == p)
                got_first = bool(f and f["usKill"] and f["killer"] == p)
                ref = f["victimPos"] if died_first else pa
                if not ref:
                    continue
                pairs.append({"player": p, "side": side, "map": a["map"], "from": a["key"], "to": b["key"],
                              "cond": "died first" if died_first else ("got first kill" if got_first else "other"),
                              "fromCall": ref["call"], "toCall": pb["call"], "sameCall": ref["call"] == pb["call"],
                              "sameSpot": dist(ref, pb) <= SAME_SPOT, "fromRound": a["round"], "toRound": b["round"]})
    table = []
    for p in roster:
        for side in ("CT", "T"):
            xs = [x for x in pairs if x["player"] == p and x["side"] == side]
            if not xs:
                continue
            row = {"player": p, "side": side, "baseN": len(xs), "baseSame": rate(sum(x["sameSpot"] for x in xs), len(xs))}
            for c in ("died first", "got first kill"):
                ys = [x for x in xs if x["cond"] == c]
                row[c] = {"n": len(ys), "same": sum(x["sameSpot"] for x in ys), "pct": rate(sum(x["sameSpot"] for x in ys), len(ys)),
                          "spots": Counter(x["fromCall"] for x in ys if x["sameSpot"]).most_common(3)}
            table.append(row)
    return {"pairs": pairs, "table": table}


# ---------------------------------------------------------------- timeouts
def timeouts(R):
    by_match = defaultdict(list)
    for r in R:
        by_match[r["matchId"]].append(r)
    events, all_next = [], []
    for mid, rs in by_match.items():
        rs.sort(key=lambda r: r["rn"])
        dead = {}
        for a, b in zip(rs, rs[1:]):
            if b["rn"] == a["rn"] + 1 and a["startMs"] is not None and b["startMs"] is not None:
                dead[a["rn"]] = (b["startMs"] - a["startMs"] - a["endMs"]) / 1000
        regular = [v for k, v in dead.items() if k != 11]
        base = statistics.median(regular) if regular else 0
        idx = {r["rn"]: r for r in rs}
        for rn, v in dead.items():
            if rn == 11 or rn >= 23:          # halftime and overtime side switches
                continue
            nxt = idx[rn + 1]
            streak_us = streak_them = 0
            for k in range(rn, -1, -1):
                if not idx.get(k):
                    break
                if idx[k]["won"]:
                    if streak_us:
                        break
                    streak_them += 1
                else:
                    if streak_them:
                        break
                    streak_us += 1
            prev_same = next((idx[k] for k in range(rn, -1, -1) if idx.get(k) and idx[k]["side"] == nxt["side"] and k != rn + 1), None)
            change = plan_change(prev_same, nxt)
            rec = {"key": nxt["key"], "map": nxt["map"], "opp": nxt["opp"], "round": nxt["round"], "side": nxt["side"],
                   "won": nxt["won"], "extra": round(v - base), "lostBefore": streak_us, "wonBefore": streak_them,
                   "change": change, "score": "-".join(map(str, nxt["scoreBefore"]))}
            if v >= base + TIMEOUT_EXTRA:
                rec["likely"] = "us" if streak_us >= 2 else ("opponent" if streak_them >= 2 else "unclear")
                rec["type"] = "tactical (~60s)" if v - base <= 75 else "long pause (tech?)"
                events.append(rec)
            else:
                all_next.append(rec)
    def summary(xs):
        ch = [x for x in xs if x["change"]["comparable"]]
        return {"n": len(xs), "won": rate(sum(x["won"] for x in xs), len(xs)),
                "changed": rate(sum(x["change"]["changed"] for x in ch), len(ch)), "comparable": len(ch)}
    after_losses = [x for x in all_next if x["lostBefore"] >= 2]
    return {"events": sorted(events, key=lambda e: e["key"]),
            "compare": {"after timeout (likely ours)": summary([e for e in events if e["likely"] == "us"]),
                        "after timeout (likely opponent's)": summary([e for e in events if e["likely"] == "opponent"]),
                        "after timeout (unclear)": summary([e for e in events if e["likely"] == "unclear"]),
                        "no timeout, after 2+ lost rounds": summary(after_losses),
                        "no timeout, all rounds": summary(all_next)}}


def plan_change(prev, nxt):
    """T: plant site changed vs the previous T round (both planted).
    CT: the zone holding the most players (the 'heavy' site) changed vs the previous CT round."""
    if not prev:
        return {"comparable": False, "changed": False, "what": ""}
    if nxt["side"] == "T":
        if not prev["plant"] or not nxt["plant"]:
            return {"comparable": False, "changed": False, "what": f'{prev["plant"]["site"] if prev["plant"] else "no plant"} -> {nxt["plant"]["site"] if nxt["plant"] else "no plant"}'}
        a, b = prev["plant"]["site"], nxt["plant"]["site"]
        return {"comparable": True, "changed": a != b, "what": f"plant {a} -> {b}"}
    fa, fb = fk(prev), fk(nxt)
    if not fa or not fb or fa["t"] > EARLY or fb["t"] > EARLY:
        return {"comparable": False, "changed": False, "what": ""}
    za = Counter(p["zone"] for p in us_pos(fa) + ([fa["victimPos"]] if fa["usDeath"] else []))
    zb = Counter(p["zone"] for p in us_pos(fb) + ([fb["victimPos"]] if fb["usDeath"] else []))
    ha, hb = za.most_common(1)[0][0], zb.most_common(1)[0][0]
    sa = " ".join(f"{z}{za[z]}" for z in sorted(za))
    sb = " ".join(f"{z}{zb[z]}" for z in sorted(zb))
    return {"comparable": True, "changed": ha != hb, "what": f"{sa} -> {sb}"}


# ---------------------------------------------------------------- post-plant and retakes
def postplant(R):
    T, CT = [], []
    for r in R:
        if not r["plant"]:
            continue
        ps = next(s for s in r["snaps"] if s["kind"] == "plant")
        us_alive = sum(1 for p in ps["pos"] if p["us"])
        them_alive = sum(1 for p in ps["pos"] if not p["us"])
        after = next((s for s in kills(r) if s["t"] >= r["plant"]["t"] + 3), None)
        base = {"key": r["key"], "map": r["map"], "site": r["plant"]["site"], "won": r["won"], "plantT": r["plant"]["t"],
                "us": us_alive, "them": them_alive, "men": f"{us_alive}v{them_alive}",
                "adv": "ahead" if us_alive > them_alive else ("even" if us_alive == them_alive else "behind"),
                "result": r["result"]}
        if r["side"] == "T":
            spots = us_pos(after) if after else us_pos(ps)
            base["spots"] = [p["call"] for p in spots]
            base["onSite"] = sum(1 for p in spots if p["zone"] == r["plant"]["site"])
            T.append(base)
        else:
            S = r["plant"]["site"]
            base["atPlant"] = dict(Counter("on site" if p["zone"] == S else ("other site" if site_zone(p["zone"]) else p["zone"]) for p in us_pos(ps)))
            base["retakeFrom"] = [p["call"] for p in us_pos(after)] if after else []
            saved = (not r["won"]) and r["result"] == "Bomb detonated" and len(r["survivors"]) > 0
            base["outcome"] = "retake won" if r["won"] else ("saved" if saved else "retake lost")
            base["survivors"] = r["survivors"] if saved else []
            CT.append(base)
    def agg(xs, key):
        out = []
        for (mp, site), ys in sorted(defaultdict(list, {k: [x for x in xs if (x["map"], x["site"]) == k] for k in {(x["map"], x["site"]) for x in xs}}).items()):
            g = {"map": mp, "site": site, "n": len(ys), "won": rate(sum(x["won"] for x in ys), len(ys)),
                 "byAdv": {a: f'{sum(x["won"] for x in ys if x["adv"] == a)}/{sum(1 for x in ys if x["adv"] == a)}' for a in ("ahead", "even", "behind")},
                 "keys": [x["key"] for x in ys]}
            if key == "T":
                g["spots"] = Counter(c for x in ys for c in x["spots"]).most_common(6)
                g["onSiteAvg"] = round(statistics.mean([x["onSite"] for x in ys]), 1)
            else:
                g["outcomes"] = dict(Counter(x["outcome"] for x in ys))
                g["saveWhenBehind"] = f'{sum(1 for x in ys if x["adv"] == "behind" and x["outcome"] == "saved")}/{sum(1 for x in ys if x["adv"] == "behind" and not x["won"])}'
                g["retakeFrom"] = Counter(c for x in ys for c in x["retakeFrom"]).most_common(6)
                g["atPlant"] = dict(sum((Counter(x["atPlant"]) for x in ys), Counter()))
            out.append(g)
        return out
    return {"T": T, "CT": CT, "Tsum": agg(T, "T"), "CTsum": agg(CT, "CT")}


# ---------------------------------------------------------------- pistols
def pistols(R):
    rows = []
    idx = {(r["matchId"], r["rn"]): r for r in R}
    for r in R:
        if r["rn"] not in (0, 12):
            continue
        f = fk(r)
        form = []
        if f:
            form = us_pos(f) + ([f["victimPos"]] if f["usDeath"] and f["victimPos"] else [])
        nxt = idx.get((r["matchId"], r["rn"] + 1))
        rows.append({"key": r["key"], "map": r["map"], "opp": r["opp"], "date": r["date"], "half": r["half"], "side": r["side"],
                     "won": r["won"], "buy": dict(Counter(r["weapons"].values())), "armor": dict(Counter(r["armor"].values())),
                     "zones": " ".join(f"{z}{n}" for z, n in sorted(Counter(p["zone"] for p in form).items())),
                     "calls": fmt_calls(form), "fkT": f["t"] if f else None,
                     "plant": f'{r["plant"]["site"]} @{r["plant"]["t"]:.0f}s' if r["plant"] else None,
                     "next": {"won": nxt["won"], "tier": nxt["tier"], "key": nxt["key"]} if nxt else None})
    groups = []
    for (mp, side) in sorted({(x["map"], x["side"]) for x in rows}):
        xs = [x for x in rows if x["map"] == mp and x["side"] == side]
        key = (lambda x: x["plant"].split(" ")[0] if x["plant"] else "no plant") if side == "T" else (lambda x: x["zones"])
        c = Counter(key(x) for x in xs)
        top, n = c.most_common(1)[0]
        groups.append({"map": mp, "side": side, "n": len(xs), "won": sum(x["won"] for x in xs), "plan": top, "repeat": n,
                       "variety": dict(c), "convert": f'{sum(1 for x in xs if x["won"] and x["next"] and x["next"]["won"])}/{sum(1 for x in xs if x["won"] and x["next"])}'})
    return {"rows": rows, "groups": groups}


CLOSE_OPP_ROUNDS = 6   # "close map" = opponent won at least 6 rounds


def analyse(R, roster):
    return {"fakes": fakes(R), "tempo": tempo(R), "afterfk": after_fk(R), "habits": habits(R, roster),
            "timeouts": timeouts(R), "postplant": postplant(R), "pistols": pistols(R)}


def run(prefix="bar"):
    D = load(prefix)
    R = D["rounds"]
    close = {m["matchId"] for m in D["matches"] if int(m["score"].split("-")[1]) >= CLOSE_OPP_ROUNDS}
    D["samples"] = {"all": {"label": f"All {len(D['matches'])} maps", "analyses": analyse(R, D["roster"])},
                    "close": {"label": f"{len(close)} close maps (opponent won {CLOSE_OPP_ROUNDS}+ rounds)",
                              "analyses": analyse([r for r in R if r["matchId"] in close], D["roster"])}}
    D["analyses"] = D["samples"]["all"]["analyses"]
    return D


if __name__ == "__main__":
    D = run(sys.argv[1] if len(sys.argv) > 1 else "bar")
    A = D["analyses"]
    print("FAKES"); [print(" ", s) for s in A["fakes"]["summary"]]
    print("TEMPO"); [print(" ", s) for s in A["tempo"]["perMap"]]
    for p in A["tempo"]["plays"][:12]: print("   ", p["map"], p["site"], p["tempo"], p["shape"], p["n"], p["won"], p["lanes"])
    print("AFTER FK"); [print(" ", {k: v for k, v in g.items() if not k.endswith("Keys")}) for g in A["afterfk"]["groups"] if g["map"] == "All"]
    print("HABITS"); [print(" ", h) for h in A["habits"]["table"]]
    print("TIMEOUTS", len(A["timeouts"]["events"])); [print(" ", k, v) for k, v in A["timeouts"]["compare"].items()]
    for e in A["timeouts"]["events"]: print("   ", e)
    print("POSTPLANT T"); [print(" ", {k: v for k, v in g.items() if k != "keys"}) for g in A["postplant"]["Tsum"]]
    print("POSTPLANT CT"); [print(" ", {k: v for k, v in g.items() if k != "keys"}) for g in A["postplant"]["CTsum"]]
    print("PISTOLS"); [print(" ", g) for g in A["pistols"]["groups"]]
