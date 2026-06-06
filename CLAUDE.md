# CLAUDE.md — Animal Slaughter Dashboard

Project context for Claude Code. Read this fully before making changes.

## What this project is

A data-visualization / advocacy project that quantifies the global scale of animal
slaughter for food, using FAOSTAT data. The emotional/intellectual goal is to make
astronomically large numbers *felt* — through a live "debt-clock" style counter,
scale comparisons (e.g. "X times to the Moon"), trends over time, and country/region
breakdowns. Tone is somber and memorial, not a celebratory analytics dashboard.

Long-term vision (not all built yet):
- Live "Toll" clock: animals slaughtered per year/day/hour/minute/second, species breakdown.
- Scale comparisons against huge reference quantities (distances, atoms, football fields,
  stacked carcass height, nose-to-tail length, etc.).
- Trends over time (1961–present) and by country/region.
- Stratification by class (mammal/bird), realm (land/sea/air), sentience group.
- LATER: aquatic animals (fish etc.) — FAO counts these by *tonnes not individuals*,
  so they need an external estimation layer (see Fish Count / fishcount.org.uk). Their
  numbers dwarf land animals.
- MUCH LATER: eggs, dairy, other animal products; a way to represent suffering, not just deaths.

## Data source & the database

- Source: FAOSTAT "Production: Crops and Livestock Products", bulk "All Data" (flagged) CSV.
- Raw CSVs live in `data/raw/` (read-only originals; also backed up in `bak/`).
- A build script melts the wide file (year columns Y1961..Y2024, each with value/flag/note)
  into a long SQLite table at `data/db/fao_production.db`.
- The DB is ~4.1M rows. Main table: `production`. Columns:
  area_code, area_m49, area, item_code, item_cpc, item, element_code, element, unit,
  year (INT), value, flag, note, is_aggregate, flag_desc.
- Lookup tables: lkp_elements, lkp_flags, lkp_items, lkp_areas.

### TWO CRITICAL DATA TRAPS (do not regress these)

1. **Co-product double-counting.** Each slaughtered animal yields meat, fat, offal, hides.
   FAO lists these as separate items with IDENTICAL head counts. Summing them multiplies
   the true animal count 3–4×. FIX: only ONE canonical "primary meat" item per species
   counts. This is controlled by `config/species_map.csv` (is_primary = 1).

2. **Mixed units.** Most slaughter rows are in `An` (head), but poultry/ducks/turkeys/
   geese/rabbits/rodents/pigeons are in `1000 An` (thousands). Forgetting the ×1000
   collapses chickens (the largest category) by 1000×. FIX: `unit_multiplier` column in
   `config/species_map.csv` (1 or 1000), applied on read.

The relevant slaughter measure is element = 'Producing Animals/Slaughtered'.

### Aggregates / double-counting across areas
`is_aggregate = 1` marks FAO region rows (Area Code >= 5000: "Africa", "World", etc.).
These are FAO's own sums of member countries. NEVER SUM across areas without filtering
`is_aggregate = 0`, or you double-count country + its region. The clock currently reads
FAO's pre-computed `area = 'World'` row directly (simplest, FAO handles gaps), which means
the official-vs-estimated flag toggle is bypassed. Switching to a countries-sum
(`is_aggregate = 0`) would re-enable a data-quality (flag) filter — a known future option.

## Config-driven settings (the source of truth)

`src/config.py` holds central paths and analysis settings. Year completeness is controlled
EXPLICITLY here — no heuristics:

- `LATEST_COMPLETE_YEAR` (e.g. 2023): the most recent year considered complete. FAO's
  newest year is typically partial (countries report late) and reads ~10–20% low. The
  generator must exclude any year AFTER this. Update it deliberately after checking FAO
  documentation, e.g. bump to 2024 next year when data fills in.
- `EXCLUDE_YEARS` (list, usually empty): explicit odd-gap years to drop.

`config/species_map.csv` — the taxonomy/unit/primary map (39 rows). Editable in Excel/SQL
without touching code. Columns: fao_item, species, common_name, class, realm,
sentience_group, unit_multiplier, is_primary, notes.

`config/scale_assumptions.csv` — comparison constants (distances, big numbers) and per-
species body lengths/heights/carcass weights, each with a source and notes column.
NOTE: the body-dimension figures are PLACEHOLDER ESTIMATES, not sourced. They must be
replaced with cited values before any public "X times to the Moon" claim is published.
The slaughter counts themselves are solid (straight from FAO).

## Repo layout

```
data/raw/        FAO CSVs (read-only originals)
data/db/         fao_production.db  (generated; may be gitignored if large)
data/external/   future non-FAO data (fish, etc.)
src/config.py    central paths + analysis settings (LATEST_COMPLETE_YEAR etc.)
src/fao_data.py  query layer (functions over the DB)
src/views/       dashboard views: clock.html, clock_data.js (generated), future views
config/          species_map.csv, scale_assumptions.csv
scripts/         build_db.py, gen_clock_data.py, profilers
notebooks/       scratch exploration
bak/             backup copies of raw CSVs (leave untouched)
```

## How the clock works

- `scripts/gen_clock_data.py` reads the DB + species_map.csv, normalizes units, applies
  primary-only filter, EXCLUDES years after LATEST_COMPLETE_YEAR, and writes
  `src/views/clock_data.js` as `window.CLOCK_DATA = {...}` (species × year + strata).
- `src/views/clock.html` is a standalone file. It loads `clock_data.js` (real data) and
  falls back to a baked-in sample if absent. It computes rates client-side: the default
  basis is a 3-year average; a slider switches to any single year. Breakdown bars always
  sum to 100% with small species rolled into "All others". "Start the count" animates a
  live counter at the per-second rate.
- Verified headline (2023 basis): ~103.8 billion land animals/year, ~3,290/second,
  chickens ~85%.

## Conventions (IMPORTANT — user preferences)

- User is on a **Chromebook (primary), Windows laptop (secondary), Pixel 6 Pro (mobile)**.
  Use **Ctrl-based** keyboard shortcuts in any UI labels/tooltips — never ⌘ / Mac assumptions.
- All CSV output must be **UTF-8 with BOM** (`utf-8-sig` in pandas) for Windows Excel.
- Git workflow: **commit directly to `main`, no branch creation.** Include a version bump
  per commit. Prefer **one fix at a time** (small, reviewable commits) over large batched changes.
- Hosting: GitHub Pages, public repo, served from the repo (single-file HTML is ideal).
- Keep raw data read-only; treat `config/*.csv` as the human-editable control surface.

## Current status

- DB built and verified (4.1M rows, 1961–2024).
- species_map.csv and scale_assumptions.csv complete and validated.
- Clock works on real data. Footer reads "FAOSTAT Production: Crops and Livestock Products".
- TODO: move year-exclusion into config.py (LATEST_COMPLETE_YEAR = 2023) and have the
  generator honor it (replacing an earlier drop-threshold heuristic that was rejected
  as too implicit).
- NEXT BUILD after that: Scale Comparisons view (reads scale_assumptions.csv, reuses the
  clock data blob).

---

## DATA SOURCE — IMPORTANT (added during GitHub migration)

The project was initially built from the FAOSTAT **standard** "All Data" bulk file
(wide format: 64 year-columns Y1961..Y2024, each with value + Y####F flag + Y####N note).
`scripts/build_db.py` melts that wide shape into the long `production` table.

**FAOSTAT also publishes a "(Normalized)" version that is ALREADY long format** (a single
`Year` column instead of 64 year-columns), which is the preferred shape for analysis and
makes the melt step unnecessary. The underlying numbers are identical; only the shape differs.

Source URLs (verified 2026; host has migrated before — see fragility note):
- Standard (wide):    https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data.zip
- Normalized (long):  https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip

Fragility note: FAO has previously hosted bulk files at
`fenixservices.fao.org/faostat/static/bulkdownloads`. If the bulks-faostat URL 404s,
go to https://www.fao.org/faostat/en/#data/QCL and copy the bulk-download URL from the
right-side menu. Always record the download date.

### Decision: raw data is NOT versioned in git
The raw FAO CSVs are large (standard All_Data is ~88MB, exceeding GitHub's 50MB
recommendation) and are a public, regenerable INPUT — not project work. They are
gitignored. `data/README.md` documents the source URLs and how to fetch them. Anyone
cloning the repo downloads the data themselves and places it in `data/raw/`.

