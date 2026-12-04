# CLAUDE.md — Project Instructions

Read [`permission_rules.md`](./permission_rules.md) at the start of every session — it lists commands that do not require individual confirmation.

---

## Fresh start (2026-11-22) — read first

- Old data, old handoffs and stale folders were moved to `archive/` (incl. `archive/data/raw`, `archive/data/analysis`, `archive/veto-history-site`). `data/raw/` and `data/analysis/` are empty until the new fetch workflow fills them.
- Handoffs now go in `handoffs_new/` (`handoff/` and `handoffs/` are archived).
- `data/staging/` holds main-account data fetched before the new script exists.
- **Baseline-core rule (applies to every team):** a team's core = its five players in the VCT 2027 EMEA Kickoff – Europe Open Qualifier. Only games with ≥3 of those 5 count; all others are excluded even if official. Implemented in `scripts/live/core.py`. Invited teams (no Open Qualifier) have no derived core yet.
- **Date rule:** never use games before 2026-09-01, even with the core (`core.CUTOFF_DATE`). **CGN** is on Map-Info with its Kickoff Qualifier Playoffs games only (`min_date: 2026-11-25` in `site_config.py`, since 2026-11-28); no earlier CGN games.
- **Hosting (2026-11-24):** this folder is the git repo **`saubaerchen/Map-Maestro`** (public). Live site: https://saubaerchen.github.io/Map-Maestro/ — pushing to `main` redeploys `veto-history-site-publish/` via `.github/workflows/pages.yml`. Use the `saubaerchen` gh account for this repo. Never commit the API key, `/data/` (players' private main accounts) or raw data — `.gitignore` covers them; scan before pushing. The old site (zescht.github.io/Veto-Stage2) is no longer updated from here.
- **Working on another device (2026-12-04):** the API key is never in git. A private setup file (USB stick; master copy `C:\Users\Vincent\Map-Maestro-USB\API_REFERENCE.md`) goes into the repo root as `API_REFERENCE.md` (gitignored, read by every script). It walks through tools, the API test and the private `data/` folder.
- **Second site: Cloudflare** (https://map-maestro.pinkas-paolo.workers.dev). It is a copy without the VictimLoc teams in the dropdown. Whenever the site goes live, update **both**: push to GitHub, then run `python scripts/live/build_cloudflare_site.py && npx wrangler deploy` (wrangler is logged in on this PC; config `wrangler.jsonc`, output `site-cloudflare/` is gitignored).
- **Two account routes (2026-11-26):** the Kickoff Open Qualifier was played on private main accounts (`eu` route). Later qualifier stages (Playoffs from 2026-11-25) are played on Riot tournament accounts `{TAG} {name}#epval` (`esports` route). `scripts/live/discover_accounts.py` scans both for every team. The registry stores each game's `route`. Never add per-team config for this.
- **Games missing from every matchlist:** lobbies with observers or broadcast slots (e.g. Spike Series IBIT) don't appear in any account's match history, so `discover_accounts.py` reports them MISSING. The games still exist: fetch them by the Riot match ids from the Liquipedia match pages (`veto.mapIds` in `data/staging/<prefix>_vetoes_2026.json`) with `common.match_detail(id, "eu")`. Then add them to `teams.json` → `teams.<prefix>.official` with `vlr`, `gameId`, `map`, `event`, `teams`, `route`, `date` (MIR Summit 10-23/10-27 were added this way).
- **API politeness:** `common.api_get` spaces calls 3 s apart, honours Retry-After, and raises `ApiUnavailable` instead of returning None. Run only one API consumer at a time, because the key's limit is shared.
- **Site build (15 Kickoff teams):** `scripts/live/prepare_site_data.py` → `analyze_early_positioning.py` → `build_site.py` → `build_vetoes.py` → `wire_site.py`; teams live in `scripts/live/site_config.py`.
- **Team dropdown:** a team is listed unless it has `"hidden": True` in `site_config.py`. Since 2026-12-04 the visible teams are Mandatory and CGN (Eintracht, MIR and MIR (VictimLoc) hidden on Vincent's request). Hidden teams are still built, and their vetoes still show on opponents' pages.
- **Vetoes:** the source is **Liquipedia**, never VLR by choice.
  - Liquipedia team `/Matches` pages lag days behind. Take missing series from the tournament's match pages (`Match:ID_<matchgroupId>_0001…`) and put them in `scripts/live/manual_vetoes.json`, with map scores from `data/registry/vlr/<prefix>.json`.
  - A manual row replaces a VLR row of the same series. A team's own Liquipedia-file row wins over a manual row.
  - Check every Kickoff Bo3 veto names all 7 pool maps exactly once; both Liquipedia and VLR have had errors.
  - Per-team options: `liquipedia_vetoes`, `veto_since`, `veto_events` (Liquipedia tournament-name prefixes to keep), `veto_last`, `veto_copy_of`.
  - Each row's link opens the **VLR match page** (`build_vetoes.link_vlr`, from the VLR registry), not Liquipedia. Rows without a map pool get it from their veto. Map scores fall back to the VLR registry when local game data is missing.
- **VictimLoc variants** (`f9victim`, `mirvictim`): a team's exact games plus its own players' death positions in every position panel. Config: `esports_source` = the base team's `data/site/<prefix>_2026_raw_responses.jsonl`, `victim_loc: True`, `veto_copy_of: <base key>`. Run `prepare_site_data` for the base team first.
  - **Victims toggle:** `scripts/live/mark_victims.py` runs at the end of `build_site.py`. It flags every VictimLoc dot that the base team lacks with `"deathPos": true`, in position panels only (thresholds, map control, rotations, retake/post-plant). Never use `"victim"` for this: Sniper/All-FK points already use it for the killed player's name. `wire_site` writes `victimLoc: true` into `TEAMS_CONFIG`. The sample card then shows the "Victims" button, which is filtered in `applyVictimFilter`, called from `applyNewRosterFilter`, and in the two post-plant loops. With Victims off, the dots equal the base team's exactly. Death dots get the class `heat-point--death`, drawn as hatched stripes over the player's colour, and the tooltip "† died here". The CSS selector must be `.heat-point.heat-point--death::after`, because a later `.heat-point::after { content: none }` would otherwise win.
- **MIR Map-Info window (2026-12-02):** every game since 2026-11-23, all used (`sample_maps: None`, also on `mirvictim`), no Spike Series games except Summit (both Summits are IBIT: 10-27 vs TGG via `extra_windows`, 12-01 vs O2G). Implemented with the per-team options `exclude_events` (registry `event` prefixes) + `exclude_events_keep_maps`, applied in `prepare_site_data.py` (`site_config.excluded_by_event`). The Veto view is not affected.
- **Mandatory Map-Info window (2026-12-04):** every official game since 2026-11-01, all used (`min_date: 2026-11-01`, `sample_maps: None`) = Qualifier Playoffs Swiss 11-25..11-29 + Playoffs SF vs SGE 12-03, 14 maps. Mandatory had no official games between 07-11 and 11-25.
- **Site-stats table follows the economy filter (2026-12-02):** `scripts/live/site_stats_rounds.py` (run by `build_site.py`) adds per-round rows (`t_side.rounds` / `ct_side.rounds`) to every `{prefix}_{map}_site_stats.json` and refuses to write if they don't reproduce the legacy totals. With any economy button on, `siteStatsFromRounds` in `app.js` recounts the table from the rows that pass `passesEconomyFilter`; with none on, the pre-computed totals are shown unchanged. "Rounds played" sits under the team title (purple "X of Y · economy filter" when filtered); Rounds won / Won by… / Avg FK are one row of columns. "Rounds won" = every round won, incl. CT time-out wins (Vincent, 2026-12-04; before that time-outs were missing). Fall deaths and own spike deaths are not kills (Avg FK, FK→plant, first kill after plant).
- Sections below about teams, rosters, map pool and the esports fetch route describe the **old season** and are being replaced: new data comes from players' main accounts (`/europe/` account, `/eu/` matchlist + detail), matched against VLR official maps. See the latest handoff in `handoffs_new/`.

---

## What this project is

A **VCL EMEA 2026 Valorant scouting workspace** for Eintracht Frankfurt (SGE). The main product is a standalone scouting site ("VETO_ARCHITECT") hosted at https://zescht.github.io/Veto-Stage2/.

Vincent is a pro analyst/scout using this for match preparation and tournament coverage.

---

## The site

- **Served locally at:** `http://127.0.0.1:4173/` (Python HTTP server from `veto-history-site-publish/`)
- **Published copy:** `veto-history-site-publish/` — this is what gets deployed to GitHub Pages
- **Source copy:** `veto-history-site/` — edit here, then sync to publish

### Starting localhost

Use the runbook in `LOCALHOST_RUNBOOK.md`. Short version:

```powershell
$wd='C:\Users\Vincent\Claude\DataRead_Claude\veto-history-site-publish'
$port=4173
# Kill existing listener, start Python HTTP server, verify with 200
```

### Site structure

- `index.html` — shell with two views: **Veto** and **Map-Info**
- `app.js` — all rendering logic, vanilla JS, no build step
- `styles.css` — dark theme, Space Grotesk + Inter fonts
- `data.js` / `extra-data.js` — veto history for 5 teams (FKS, SGE, ATN, DXG, ECO)
- `defensive-early-data.js` — **generated file** (do not edit manually) — early positioning + sniper kill data per team/map/side
- `map-info-data.js` — per-team map stats and first-kill coordinate data

### Map-Info view panels

- **Position at First Kill** — player positions at FK moment, grouped by timing (<10s / <20s / <30s). Data from analysis JSONs.
- **Position OP-Kill / All Sniper Kills** — sniper kills (Operator + Outlaw + Marshal, `SNIPER_UUIDS` in `build_sge_defensive_early_bundle.py`; verified 2026-12-04) by the team, both sides. Data computed at build time from raw JSONL.
- **All First Kills** — every first kill event on the map, not scoped to timing thresholds.
- **Map Control** — player positioning across 3 time windows into the round.
- **Rotation Patterns** — per-round player trails showing rotations.
- **Retake positions** — CT positions when spike is planted, per site (A/B/C). Site chips are clickable to toggle which sites show.

---

## Data pipeline

```
data/raw/{tag}_2026_raw_responses.jsonl
    → data/analysis/{name}_last3.json        (generated by analyze_*.py scripts)
    → veto-history-site-publish/defensive-early-data.js  (generated by build_sge_defensive_early_bundle.py)
```

### Key scripts

| Script | Purpose |
|---|---|
| `scripts/fetch_sge_matches_since.py --start-date YYYY-MM-DD` | Fetch new SGE matches from the API into the raw JSONL |
| `scripts/analyze_{tag}_early_positioning_batch.py` | Regenerate early-positioning analysis JSONs for a team (all maps) |
| `scripts/build_sge_defensive_early_bundle.py` | Rebuild `defensive-early-data.js` from analysis JSONs + raw JSONL (all teams) |
| `scripts/build_map_control_bundle.py --team <tag>` | Rebuild `{tag}-map-control-data.js` — map control + rotation data |
| `scripts/build_retake_postplant_bundle.py --team <tag>` | Rebuild retake/postplant JSONs for a team |
| `scripts/analyze_sge_lotus_retake_positions.py` | Regenerate Lotus retake position data (SGE only) |
| `scripts/build_economy_bundle.py --team <key\|all>` | Rebuild `{prefix}_economy.json` per team — round-by-round economy tiers (pistol/eco/force/full) + OP flag. Run after fetching new matches; bump `ECONOMY_DATA_VERSION` in `app.js` after. |
| `scripts/build_agents_bundle.py --team <key\|all>` | Rebuild `{prefix}_agents.json` per team — agent comp per map. Bump `AGENTS_DATA_VERSION` in `app.js` after adding new games. |

### JSONL gap: analysis batch fetches matches but does NOT persist them

`analyze_{tag}_early_positioning_batch.py` fetches matches from the API when they are missing from the raw JSONL. It writes the analysis JSON but does **not** append the fetched match to the JSONL. Downstream scripts that read the JSONL directly (agents, map control, defensive bundle sniper data, site-stats) will miss those matches.

**Workaround:** `build_team_site_stats_bundle.py` now includes an API fallback — it cross-references analysis JSONs for match IDs, fetches any missing match from the API, and appends it to the JSONL. **Always run site-stats before agents and map-control** to ensure the JSONL is fully populated first.

### Fetching matches for REBORN and NAVI Junior

`fetch_stage2_teams.py` explicitly skips RB and NVJ ("player Riot IDs not resolvable"). Use the seed PUUIDs from `teams_puuids.xlsx` and the `/api/riot/match/v1/matchlists/by-puuid/esports/{puuid}` endpoint directly.

| Team | PUUID |
|---|---|
| RB (REBORN) | `4QIzCQfBkCHMGEH9tBBKQ6d6Cnh7u-U1VZq0Bp9WYBxWDAmwd881jLCPUDeYSo2zIIC4EvJ_mRHbbA` |
| NVJ (NAVI Junior) | `wp9j-ABnMH8qT6oprQdRL3WvlopQevdVFo8srMtyiR687tRdTlZMoFK5h0MS7lZfPSFHdUF_xUMj3w` |

### New match workflow — ALL panels

When Vincent says "update map-info" or new matches are added for a team, **all of the following must run** — no exceptions, no partial updates:

```
1. python scripts/analyze_{tag}_early_positioning_batch.py
2. python scripts/build_sge_defensive_early_bundle.py
3. python scripts/build_team_site_stats_bundle.py --team {tag}   ← run BEFORE agents/map-control to persist API-fetched matches
4. python scripts/build_map_control_bundle.py --team {tag}
5. python scripts/build_retake_postplant_bundle.py --team {tag}
6. python scripts/build_economy_bundle.py --team {tag}   ← bump ECONOMY_DATA_VERSION in app.js after
7. python scripts/build_agents_bundle.py --team {tag}    ← bump AGENTS_DATA_VERSION in app.js after
```

Steps 1–4 cover all 6 panel types. Step 5 covers the economy filter. Step 6 covers agent icons. Run all 6 before reporting done. Also add the veto to `extra-data.js` for both teams if a new match was played.

### Important: two different map ID fields in raw JSONL

- `matchInfo.map` → human-readable name e.g. `"Lotus"` — **use this one**
- `matchInfo.mapId` → internal Riot code e.g. `"/Game/Maps/Bonsai/Bonsai"` — misleading, ignore

All scripts correctly use `matchInfo.map`. The internal codes (Bonsai, Jam, Foxtrot, Triad, Duality…) do NOT correspond 1:1 to map names and have changed over time.

### Sniper kill data vs early positioning data

- **Early positioning** (first-kill dots) is pre-computed and stored in analysis JSONs — it does NOT need the raw JSONL to display.
- **Sniper kills** are computed at build time by `build_sge_defensive_early_bundle.py` reading the raw JSONL. If the raw JSONL is missing a match, sniper counts will be 0 even if early positioning looks correct.

---

## Current map pool (as of 2026-06-08)

**Active maps:** Ascent, Breeze, Fracture, Haven, Lotus, Pearl, Split  
**Removed:** Bind (removed from pool ~2026-05)

When adding Ascent data for any team, use the **last 8 weeks** only (no pre-April supplement). Cutoff: `1776038400000` ms (2026-04-13 UTC). Implement via `MAP_DATE_CUTOFFS = {"Ascent": 1776038400000}` in the team's analysis batch script, then add a filter before `selected = target_matches[:TARGET_MAP_COUNT]`.

Ascent coordinate transform — **rotated 90° CW** (PNG is pre-rotated; do NOT add Ascent to `ROTATED_MAPS_CW`):
```python
"Ascent": {"xMultiplier": 7.0e-05, "yMultiplier": 7.0e-05, "xScalarToAdd": 0.426758, "yScalarToAdd": 0.813895, "swap_xy": True}
```
Derivation: for 90° CW rotation, `new_norm_x = 1 − old_norm_y` and `new_norm_y = old_norm_x`. After `swap_xy` (which routes `raw_x→norm_x` and `raw_y→norm_y` in the formula):
- `new_norm_x = raw_x * 7e-5 + (1 − 0.573242)` = `raw_x * 7e-5 + 0.426758`
- `new_norm_y = raw_y * 7e-5 + 0.813895`

Both multipliers are **positive** `7e-5`. The `swap_xy: True` flag swaps `raw_x`/`raw_y` before applying multipliers in `normalize_xy`. All pipeline scripts support this flag: `analyze_*_batch.py`, `build_sge_defensive_early_bundle.py`, `build_retake_postplant_bundle.py`, and `build_map_control_bundle.py` (swap_xy + Ascent transform added 2026-06-23).

The original API transform was `{"xMultiplier": 7e-05, "xScalarToAdd": 0.813895, "yScalarToAdd": 0.573242}` — **do not use these values**; the PNG is now rotated so those constants produce wrong dot positions.

**Note:** `CUTOFF_DATE_MS = 1744934400000` in `analyze_jl_early_positioning_batch.py` is 2025-04-18 UTC (comment previously said 2026 — now corrected). JL's Ascent cutoff is handled by `MAP_DATE_CUTOFFS`, not the global constant.

---

## Data scope

The site covers **matches from 2026-04-01 onwards only**.

- Do not fetch or backfill older matches unless explicitly asked.
- Only fetch new match data when Vincent asks for it.
- When checking if data is complete, use `matchInfo.map` and filter by date ≥ 2026-04-01.

SGE matches currently in database (as of 16.04.2026):
- 2026-04-05 vs DXG (Lotus, Split, Pearl)
- 2026-04-07 vs ATN (Pearl, Lotus, Lotus — note: confirm map count)
- 2026-04-12 vs FKS (Lotus, Bind)
- 2026-04-14 vs RZN (Lotus, + 1 other)

---

## Teams in the veto site (Stage 2 top cut)

| Tag | Name | Raw data file |
|---|---|---|
| SGE | Eintracht Frankfurt | `data/raw/sge_2026_raw_responses.jsonl` |
| FKS | FOKUS | `data/raw/fks_2026_raw_responses.jsonl` |
| ATN | ALTERNATE aTTaX | — |
| DXG | Dortmund eSports | — |
| ECO | ECO | — |

---

## Scouting page terminology — always active rules

These rules apply in every session. They exist because past misunderstandings caused features to be built incompletely.

### "Panel" = a named section with a map canvas and dot data

The Map-Info view is made up of **panels**. Current panels per team:

| Panel name | Data source file |
|---|---|
| Position at First Kill (×3 cards) | `defensive-early-data.js` — `thresholds` |
| Sniper Kills | `defensive-early-data.js` — `sniper` |
| All First Kills | `defensive-early-data.js` — `all_fk` |
| Map Control (×3 time windows) | `fks-map-control-data.js` — `mapControl` |
| Rotation Patterns | `fks-map-control-data.js` — `rotations` |
| Retake / Post-Plant | `data/{tag}_{map}_{side}_retake_positions_last3.json` |

The map image with colored dots inside a panel = the **map canvas**.

### Filter scope rule

When Vincent asks to filter or toggle data on the scouting page, **always enumerate every panel currently rendered for that team/view first**, confirm the filter covers all of them, then implement. Do not scope a filter to only the panels already explored in the session.

If Vincent says *"filter every panel on the page"* or *"all panels"* — that means every item in the table above, with no exceptions.

Do **not** interpret *"the maps and tables"* as panel names — that phrase refers to the map canvases and sample chip rows, not the panel list.

### Rotation Patterns data structure

`rotations` in `fks-map-control-data.js` is a **nested list**: each element is a round, and each round is a list of player trails (one per player). Structure:

```
rotations[roundIndex][playerIndex] = { player, snapshots, opponent, date, ... }
```

Filtering by `p.opponent` fails silently when `p` is the inner array. Always read `p[0]?.opponent` when filtering rotation rounds.

### CRITICAL: All data stores must be team-keyed

Any variable that holds team-specific data MUST be keyed by team before map (or use an explicit team guard). The following bugs were caused by violating this rule — they are fixed but must not be reintroduced:

| Variable | Correct lookup | Wrong pattern (never again) |
|---|---|---|
| `allSiteStats` | `allSiteStats[activeTeam]?.[mapName]` | `allSiteStats[mapName]` |
| `allDefensiveRetake` | `allDefensiveRetake[activeTeam][side][mapName]` | (already correct) |
| `mapControlData` | `activeTeam === "eintracht" ? mapControlData : null` | bare `mapControlData` as default |

**Rule:** If you write `fetch('./data/sge_...')` (or any hardcoded team prefix) and store the result without a team key, stop. That's the bug. Every data load that is team-specific must be stored under `data[teamKey]`.

**Team → file prefix mapping** is in `TEAM_FILE_PREFIX` in `app.js`. Use it.

### Sample card HTML is rebuilt in `renderMapInfo`, not `renderDefensivePanels`

`defensiveSampleCard.innerHTML` is set inside `renderMapInfo()`, **after** `renderDefensivePanels()` is called. `renderDefensivePanels` only rebuilds the dot panels.

**Consequence:** Any click handler that calls only `renderDefensivePanels` will update the dots but NOT the floating sample card's button states. To reflect state changes in the card without a full `renderMapInfo` call, manually sync the DOM after toggling:

```javascript
defensiveSampleCard.querySelectorAll("[data-something]").forEach(btn => {
  btn.classList.toggle("active", stateSet.has(btn.dataset.something));
});
renderDefensivePanels(lastDefensiveInfo);
```

This is how the plant site A/B/C buttons work — introduced 2026-06-07.

### Economy filter

All panels (both CT and T) have an economy filter in the floating sample card, below the A/B/C plant site buttons. Key facts:
- **UI layout**: Row 1: `$` `$$` `$$$` `$$$$` (eco / semi-eco / semi-buy / full — VLR's scale), Row 2: `P` (pistol) `OP` (operator modifier), Row 3: `Enemy ECO`
- **State**: `activeEcoTiers` (a `Set` of "pistol" | "eco" | "semieco" | "semibuy" | "full" — **multi-select, OR**; empty = all buys; since 2026-11-28), `activeEcoOp` (bool), `activeEnemyEco` (bool) — OP and Enemy ECO are AND modifiers on top
- **Hover**: each economy button has a `data-tip` (instant CSS tooltip) stating its inventory-value range — keep it in sync with `classify_tier` if thresholds change
- **Tier thresholds** (VLR scale on the **team total** loadoutValue = 5 × player average; since 2026-11-28): pistol = roundNum 0 or 12; eco < 5,000; semieco 5,000–9,999; semibuy 10,000–19,999; full ≥ 20,000
- **OP modifier**: additive on top of tier — P + OP yields nothing (no OP in pistol rounds, by design)
- **Enemy ECO**: requires opponent tier = "eco", "semieco" or "pistol" (opponent under 10k total)
- **Filter functions**: `passesEconomyFilter(matchId, roundNum)` and `applyEconomyFilter(items)`
- **Data source**: `{prefix}_economy.json` per team — built by `scripts/build_economy_bundle.py`; preloaded at startup via `preloadEconomyData(teamKey)`; versioned with `ECONOMY_DATA_VERSION`
- Resets on team change, side switch, map change
- Applied to all 7 panel types: thresholds, sniper, all_fk, map control, rotations, retake, +10-20s post-plant

### Plant site filter

T-side panels have A/B/C filter buttons in the floating sample card. Key facts:
- State: `activePlantSites` (a `Set`, max 1 item enforced by click logic — exclusive single-select)
- C-site button only shown on maps in `MAPS_WITH_C_SITE = new Set(["Lotus", "Haven"])`
- Filter function: `applyPlantSiteFilter(items)` — works on both flat arrays (points) and nested arrays (rotation rounds, where `item[0]?.plantSite` is used)
- Resets on team change, side switch, map change
- `all_fk` points include `plantSite` (added 2026-06-07 to `build_sge_defensive_early_bundle.py`); `sniper` points do NOT (CT-side only, no filter needed)

### `updateRotationCardInPlace` must not call `renderMapInfo()` for maps without rotation data

**Root cause of Ascent interactivity bug (fixed 2026-06-12).**

`updateRotationCardInPlace` in `app.js` has a fallback: if `#rotation-panel-card` is not in the DOM, it calls `renderMapInfo()` as a recovery. For any map that has **no rotation/map-control data** (e.g. Ascent for BAR/EP/JL, or any newly added map before rotation data is wired up), this means every player or match button click triggers a full `defensivePanels.innerHTML` replacement, breaking the in-place dot/chip updates and making buttons appear unresponsive.

**Current fix (app.js line ~1119):**
```javascript
if (!card) {
  const hasRotations = (TEAM_MAP_CONTROL_DATA[activeTeam]?.[mapName]?.[side]?.rotations?.length ?? 0) > 0;
  if (hasRotations) renderMapInfo();
  return;
}
```

**Rules:**
- Do NOT revert this to the bare `if (!card) { renderMapInfo(); return; }` pattern.
- When adding a new map that has no rotation data yet, the fix handles it automatically — no additional code needed.
- If you ever add rotation data for a map (e.g. Ascent) later, `buildRotationMarkup` will render `#rotation-panel-card`, and the fallback will never trigger for that map.
- Any regression of "player/match button does nothing on map X" → first check if map X has rotation data in `TEAM_MAP_CONTROL_DATA`. If not, this line is the culprit.

### `allSiteStats` is team-keyed, not map-keyed

`allSiteStats` in `app.js` is a **nested object** keyed first by team, then by map: `allSiteStats[teamKey][mapName]`. File loading uses `TEAM_FILE_PREFIX` to resolve the correct `{prefix}_{map}_site_stats.json` file per team.

**Do not** flatten this to `allSiteStats[mapName]` — that was the bug that caused all teams to show SGE's site stats. When reading or writing `allSiteStats`, always use `allSiteStats[activeTeam]?.[mapName]`.

---

## VOD Grab workflow

Finds the Twitch VOD URL for a team's matches using VLR.gg + Twitch's public GraphQL API. No credentials needed.

### Steps

1. **Get match list** — fetch `https://www.vlr.gg/team/matches/{id}/{slug}` (not the default team page, which only renders 5 results without JS)
2. **Get match details** — fetch each match page for date + stream channels
3. **Query Twitch GQL** — POST to `https://gql.twitch.tv/gql` with header `Client-Id: kimne78kx3ncx6brgo4mv6wki5h1ko`:
   ```python
   query = '{ user(login: "valorant_emea") { videos(first: 50, type: ARCHIVE, sort: TIME) { edges { node { id title createdAt lengthSeconds } } } } }'
   ```
4. **Match by date** — compare `node['createdAt'][:10]` (UTC date string) to the VLR.gg match date

### Channel priority order
`valorant_emea → valorant_fr → valorant_tur → lvpes2`

### Critical: day-broadcasts contain multiple matches
`valorant_fr` runs long day-broadcasts (4–9 hours) covering several matches. The VOD **title shows one match** but the broadcast contains all matches that day. Do NOT discard a VOD because the title doesn't mention the target team — match by date only.

### Channel coverage patterns (EMEA Challengers 2026 Stage 2)
- **EMEA qualifier playoffs** (May 25–26): `valorant_emea`
- **EMEA Group Stage D** (May 18–22): `valorant_fr` day-broadcasts
- **FR league playoffs** (May 3–12): `valorant_fr` (dedicated per-match VODs with team name in title)
- **FR league group stage** (April weeks 1–4): YouTube only (`VCL FR`) — no Twitch VOD exists

### Output
Excel file `{team}_vods.xlsx` — columns: Map, Game 1 Date, Game 1 Opponent, Game 1 Channel, Game 1 VOD, Game 2 Date, Game 2 Opponent, Game 2 Channel, Game 2 VOD.

---

## API

- Base: `https://api.valolytics.gg`
- Key: stored in `API_REFERENCE.md` under `x-api-key:`
- Key endpoints used:
  - `/api/riot/account/v1/accounts/by-riot-id/esports/{name}/{tag}` → PUUID
  - `/api/riot/match/v1/matchlists/by-puuid/esports/{puuid}` → match history
  - `/api/matches/esports/{matchId}` → full match detail
