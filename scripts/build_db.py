"""
build_db.py  -- FAOSTAT Production Crops & Livestock (FLAGGED version) -> SQLite (long)

Uses the _All_Data file, which has THREE columns per year:
    Y2009  = value
    Y2009F = flag   (A official, E estimated, I imputed, M missing, X external)
    Y2009N = note   (free text, usually blank, e.g. "Unofficial figure")

What it does:
  1. Reads the wide CSV in chunks (memory stays flat).
  2. Melts value / flag / note groups separately, joins them into one long row per observation.
  3. Drops rows where VALUE is null (sparse FAO data; flag/note may be blank and are kept).
  4. year -> integer, plus an is_aggregate flag for regions/world (Area Code >= 5000).
  5. Joins flag -> human-readable flag_desc from the Flags lookup.
  6. Loads the 4 metadata CSVs as lookup tables and builds indexes.

Place the FAO CSVs in data/raw/ (see data/README.md), then run:  python scripts/build_db.py
"""

import pandas as pd
import sqlite3
import os

# ============================ CONFIG ============================
# Paths resolve relative to the repo root (this file lives in scripts/), so the
# build works on any machine once the CSVs are placed in data/raw/ (see
# data/README.md). The DB lands in data/db/ (gitignored, created on demand).
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW_DIR  = os.path.join(ROOT, "data", "raw")
DB_PATH  = os.path.join(ROOT, "data", "db", "fao_production.db")

MAIN_CSV  = os.path.join(RAW_DIR, "Production_Crops_Livestock_E_All_Data.csv")   # FLAGGED file
ELEMENTS  = os.path.join(RAW_DIR, "Production_Crops_Livestock_E_Elements.csv")
FLAGS     = os.path.join(RAW_DIR, "Production_Crops_Livestock_E_Flags.csv")
ITEMCODES = os.path.join(RAW_DIR, "Production_Crops_Livestock_E_ItemCodes.csv")
AREACODES = os.path.join(RAW_DIR, "Production_Crops_Livestock_E_AreaCodes.csv")

ENCODING  = "latin-1"
CHUNKSIZE = 20_000
# ================================================================

ID_COLS = ["Area Code", "Area Code (M49)", "Area",
           "Item Code", "Item Code (CPC)", "Item",
           "Element Code", "Element", "Unit"]
YEARS = list(range(1961, 2025))

RENAME = {
    "Area Code": "area_code", "Area Code (M49)": "area_m49", "Area": "area",
    "Item Code": "item_code", "Item Code (CPC)": "item_cpc", "Item": "item",
    "Element Code": "element_code", "Element": "element", "Unit": "unit",
}

def load_flag_map():
    f = pd.read_csv(FLAGS, encoding=ENCODING)
    f.columns = [c.strip() for c in f.columns]   # Flags file has a stray leading space
    return dict(zip(f["Flag"], f["Description"]))


def melt_group(chunk, cols, value_name):
    m = chunk.melt(id_vars=ID_COLS, value_vars=cols, var_name="yr", value_name=value_name)
    m["year"] = m["yr"].str.extract(r"Y(\d{4})").astype("int16")
    return m.drop(columns="yr")


def build_main_table(con, flag_map):
    val_cols  = [f"Y{y}"  for y in YEARS]
    flag_cols = [f"Y{y}F" for y in YEARS]
    note_cols = [f"Y{y}N" for y in YEARS]

    print(f"Reading + melting FLAGGED main file in chunks of {CHUNKSIZE:,} ...")
    first, total = True, 0
    reader = pd.read_csv(MAIN_CSV, encoding=ENCODING, chunksize=CHUNKSIZE, low_memory=False)
    for i, chunk in enumerate(reader):
        v = melt_group(chunk, val_cols,  "value")
        f = melt_group(chunk, flag_cols, "flag")[ID_COLS + ["year", "flag"]]
        n = melt_group(chunk, note_cols, "note")[ID_COLS + ["year", "note"]]

        long = v.merge(f, on=ID_COLS + ["year"]).merge(n, on=ID_COLS + ["year"])
        long = long.dropna(subset=["value"])              # value-only null drop
        long = long.rename(columns=RENAME)
        long["is_aggregate"] = (long["area_code"] >= 5000).astype("int8")
        long["flag_desc"] = long["flag"].map(flag_map)    # readable quality label

        long.to_sql("production", con,
                    if_exists="replace" if first else "append", index=False)
        first = False
        total += len(long)
        print(f"  chunk {i+1}: wide rows {len(chunk):,} -> running long total {total:,}")
    print(f"Done. 'production' table has {total:,} rows.\n")


def load_lookup(con, path, table):
    df = pd.read_csv(path, encoding=ENCODING)
    df.columns = [c.strip() for c in df.columns]
    df.to_sql(table, con, if_exists="replace", index=False)
    print(f"  loaded lookup '{table}': {len(df)} rows")


def main():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)   # data/db/ is gitignored
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)

    flag_map = load_flag_map()
    build_main_table(con, flag_map)

    print("Loading lookup tables ...")
    load_lookup(con, ELEMENTS,  "lkp_elements")
    load_lookup(con, FLAGS,     "lkp_flags")
    load_lookup(con, ITEMCODES, "lkp_items")
    load_lookup(con, AREACODES, "lkp_areas")

    print("\nBuilding indexes ...")
    cur = con.cursor()
    for col in ["area", "item", "element", "year", "flag",
                "area_code", "item_code", "element_code"]:
        cur.execute(f"CREATE INDEX IF NOT EXISTS idx_prod_{col} ON production({col});")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_prod_ai ON production(area, item, element, year);")
    con.commit()

    print("\n--- SANITY CHECK ---")
    for q, label in [
        ("SELECT COUNT(*) FROM production", "total long rows"),
        ("SELECT COUNT(DISTINCT area) FROM production", "distinct areas"),
        ("SELECT COUNT(DISTINCT item) FROM production", "distinct items"),
        ("SELECT MIN(year), MAX(year) FROM production", "year range"),
        ("SELECT COUNT(*) FROM production WHERE is_aggregate=1", "aggregate-region rows"),
    ]:
        print(f"  {label}: {cur.execute(q).fetchone()}")
    print("\nData-quality (flag) breakdown:")
    for row in cur.execute("SELECT COALESCE(flag,'(blank)') f, flag_desc, COUNT(*) c "
                           "FROM production GROUP BY flag ORDER BY c DESC"):
        print(f"  {row[0]:<8} {str(row[1] or ''):<26} {row[2]:,}")

    con.close()
    print(f"\nDatabase written to:\n  {DB_PATH}")


if __name__ == "__main__":
    main()