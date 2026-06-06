# FAO source data (`data/raw/`)

This project is built from the FAOSTAT domain **Production: Crops and Livestock
Products** (domain code **QCL**). The CSVs that belong in `data/raw/` are a
public, regenerable INPUT — they are **gitignored on purpose** (the main bulk
file is ~88 MB, well over GitHub's 50 MB recommendation). Anyone cloning the
repo downloads them here themselves; they are never committed.

Browse the dataset online: <https://www.fao.org/faostat/en/#data/QCL>

## Files this project needs

Download one of the bulk archives below, unzip it, and place these files
directly in `data/raw/` (keep the filenames as-is):

| File | Role |
| --- | --- |
| `Production_Crops_Livestock_E_All_Data.csv` | main data — the **flagged** wide file (value + flag + note per year); melted by `scripts/build_db.py` into the long `production` table |
| `Production_Crops_Livestock_E_Elements.csv` | metadata lookup → `lkp_elements` |
| `Production_Crops_Livestock_E_Flags.csv` | metadata lookup → `lkp_flags` (flag code → human-readable description) |
| `Production_Crops_Livestock_E_ItemCodes.csv` | metadata lookup → `lkp_items` |
| `Production_Crops_Livestock_E_AreaCodes.csv` | metadata lookup → `lkp_areas` |

The archive also contains files this project does **not** use — notably the
`..._NOFLAG.csv` values-only variant, plus extra metadata (Units, Symbols,
Sources, …). Only the five files above are required; you can leave or delete
the rest.

> **Encoding:** the FAO bulk CSVs are **latin-1**, not UTF-8
> (`scripts/build_db.py` reads them with `encoding="latin-1"`). Don't re-save
> them as UTF-8 or the build may mis-decode accented area names.

## Where to download

Two equivalent archives — **identical numbers, different shape**:

- **Standard (wide)** — 64 year-columns `Y1961..Y2024`, each with value + flag +
  note. This is what `scripts/build_db.py` currently melts into the long
  `production` table.
  `https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data.zip`

- **Normalized (long)** — already one row per (area, item, element, year); no
  melt step needed. This is the preferred shape for analysis; adopting it in the
  build pipeline is an open option (see `CLAUDE.md`).
  `https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip`

### Fetch & unzip

```bash
# from the repo root
curl -L -o data/raw/Production_Crops_Livestock_E_All_Data.zip \
  "https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data.zip"
unzip -o data/raw/Production_Crops_Livestock_E_All_Data.zip -d data/raw/
rm data/raw/Production_Crops_Livestock_E_All_Data.zip   # optional: drop the archive
```

Then build the database and refresh the clock:

```bash
python scripts/build_db.py        # -> data/db/fao_production.db (~4.1M rows, 1961–2024)
python scripts/gen_clock_data.py  # -> src/views/clock_data.js
```

## Fragility note — record your download date

FAO has moved these bulk files before (they previously lived under
`fenixservices.fao.org/faostat/static/bulkdownloads`). If the
`bulks-faostat.fao.org` links above return 404, open
<https://www.fao.org/faostat/en/#data/QCL> and copy the current bulk-download
URL from the right-hand **Bulk Downloads** menu.

**Always record the date you downloaded the data** — FAO revises history between
releases, so totals can shift slightly for the same year over time.
_Last verified: 2026-06._
