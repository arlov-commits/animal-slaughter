# Handoff Task for Claude Code

This repo (`animal-slaughter`) was just migrated to GitHub. It works, but needs cleanup
and a few deferred fixes. **Read `CLAUDE.md` first** — it has the full project context,
the two critical data traps, conventions, and current status. Then do the tasks below.

Work per the repo conventions in CLAUDE.md: **commit directly to `main`, no branches,
one logical fix per commit**, UTF-8 BOM for any CSV output, Ctrl-based shortcuts in any UI.

---

## Background the user wants you to know

- The push to GitHub succeeded but raised warnings: two raw FAO CSVs exceed GitHub's 50MB
  recommended limit (standard `All_Data` ~88MB, `NOFLAG` ~65MB). They are currently
  committed and should be removed from version control.
- The raw data is a public, regenerable INPUT, not project work. Decision: gitignore it,
  document the source URLs instead. See the DATA SOURCE section of CLAUDE.md.
- The user originally used FAOSTAT's **standard (wide)** bulk file. FAOSTAT also offers a
  **(Normalized)** file that is already long format, which would make `build_db.py`'s
  melt step unnecessary. The numbers are identical. Adopting Normalized is OPTIONAL and
  lower priority — discuss trade-offs before doing it.
- An earlier attempt put incomplete-year handling in the generator as a drop-threshold
  HEURISTIC. The user explicitly rejected guessing. It must become an EXPLICIT config value.

---

## Tasks (in priority order — do and commit one at a time)

### 1. Remove raw data from version control
- Add to `.gitignore`:  `data/raw/*.csv`
- `git rm --cached` the raw CSVs already tracked under `data/raw/` (keep them on disk —
  do NOT delete the local files).
- Verify `git status` shows them ignored and the working files still present locally.
- Commit: "Stop versioning large raw FAO CSVs (public regenerable input)".

### 2. Document the data source
- Create `data/README.md` explaining: what dataset this is (FAOSTAT Production: Crops and
  Livestock Products, code QCL), the two bulk URLs (standard + Normalized) from CLAUDE.md,
  the host-migration fragility note, instructions to download and unzip into `data/raw/`,
  and which files are needed (the main data CSV + the four metadata CSVs: Elements, Flags,
  ItemCodes, AreaCodes).
- Commit: "Document FAO data source and fetch instructions".

### 3. Move year-completeness control into config (the important fix)
- In `src/config.py`, add explicit settings (no heuristics):
    `LATEST_COMPLETE_YEAR = 2023`   # FAO's newest year is partial; exclude anything after
    `EXCLUDE_YEARS = []`            # rare explicit gap years to drop
- Edit `scripts/gen_clock_data.py` to import these from config and filter the data:
  keep only years <= LATEST_COMPLETE_YEAR and not in EXCLUDE_YEARS. REMOVE the old
  drop-threshold heuristic entirely.
- Re-run the generator; confirm `src/views/clock_data.js` now ends at 2023 and the
  2023 world total is ~103.8 billion (chickens ~85%, ~3,290/sec). The clock's 3-year-avg
  default basis should then average 2021–2023.
- Commit: "Make incomplete-year exclusion explicit via config (LATEST_COMPLETE_YEAR)".

### 4. (OPTIONAL — discuss first) Adopt the Normalized input
- If the user agrees the simplification is worth it: add a `build_db.py` path that reads
  the (Normalized) long CSV directly, skipping the wide-melt logic. Keep the existing
  wide-file path working or clearly replace it. Verify the rebuilt DB produces the SAME
  row counts and the SAME verified totals as the current DB before switching over.
- Do NOT do this silently; it touches the core pipeline. Confirm with the user first.

---

## How to verify nothing regressed (run after changes)
A correct build still satisfies all of these:
- `production` table: ~4.1M rows, years 1961–2024 in the DB (the *clock* trims to <=2023).
- Primary-species-only, unit-normalized 2023 world total ≈ 103,795,599,732 individuals.
- No co-product double counting (fat/offal/hides excluded via species_map is_primary=0).
- Poultry/duck/turkey/goose/rabbit/rodent/pigeon counts ×1000 (unit_multiplier).
- `clock.html` footer reads "FAOSTAT Production: Crops and Livestock Products" (real data).

## After this task — next planned build (do NOT start yet)
Scale Comparisons view: reads `config/scale_assumptions.csv`, reuses the clock data blob,
renders comparisons like "this year's chickens nose-to-tail = N× Earth–Moon distance".
NOTE: the body-dimension rows in scale_assumptions.csv are PLACEHOLDER estimates and must
be replaced with sourced values before any public claim is published. The slaughter counts
are solid; the physical-dimension assumptions are not yet.
