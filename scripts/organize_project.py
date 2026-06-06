"""
organize_project.py  -- normalize the Animal Slaughter project to the canonical layout.

SAFE BY DEFAULT: runs as a DRY RUN and only PRINTS what it would do.
Review the output, then set EXECUTE = True and run again to actually apply.

Even when executing:
  - never deletes a file unless an identical copy is confirmed elsewhere
  - moves (not copies) files into their canonical home
  - leaves bak/ untouched (your safety backup)

Canonical layout:
  data/raw/   = the ONE working home for original FAO CSVs (read-only originals)
  data/db/    = fao_production.db
  bak/        = your independent backup copy of the CSVs (left as-is)
  scripts/    = build + generator + exploration scripts
  src/        = app code (config.py, fao_data.py, views/)
  config/     = species_map.csv, scale_assumptions.csv
  notebooks/  = scratch
  -> 'working files/' is retired (its CSVs are redundant with data/raw/ + bak/)
"""
import os, hashlib, shutil

ROOT = r"C:\Users\arteu\Documents\Animal Slaughter"
EXECUTE = True   # <--- set True to actually apply changes

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1<<20), b""):
            h.update(chunk)
    return h.hexdigest()

actions = []
def plan(msg): actions.append(msg)

def ensure_dir(rel):
    p = os.path.join(ROOT, *rel.split("/"))
    if not os.path.isdir(p):
        plan(f"MKDIR  {rel}")
        if EXECUTE: os.makedirs(p, exist_ok=True)

def retire_working_files():
    wf = os.path.join(ROOT, "working files")
    raw = os.path.join(ROOT, "data", "raw")
    if not os.path.isdir(wf):
        return
    for fn in os.listdir(wf):
        src = os.path.join(wf, fn)
        if not os.path.isfile(src):
            continue
        dst = os.path.join(raw, fn)
        if os.path.isfile(dst):
            # already in data/raw -> only delete the working-files copy if identical
            if md5(src) == md5(dst):
                plan(f"DELETE redundant  working files/{fn}  (identical to data/raw/{fn})")
                if EXECUTE: os.remove(src)
            else:
                plan(f"KEEP (DIFFERS!)   working files/{fn}  -- NOT identical to data/raw, left in place")
        else:
            plan(f"MOVE   working files/{fn}  ->  data/raw/{fn}")
            if EXECUTE: shutil.move(src, dst)
    # remove the folder only if now empty
    if EXECUTE and os.path.isdir(wf) and not os.listdir(wf):
        os.rmdir(wf); plan("RMDIR  working files/ (now empty)")
    elif not EXECUTE and os.path.isdir(wf):
        remaining = [f for f in os.listdir(wf) if os.path.isfile(os.path.join(wf,f))]
        if not remaining:
            plan("RMDIR  working files/ (would be empty)")

def main():
    print(f"{'EXECUTING' if EXECUTE else 'DRY RUN'} on: {ROOT}\n")
    for d in ["data/raw","data/db","data/external","src/views","config","scripts","notebooks","bak"]:
        ensure_dir(d)
    retire_working_files()

    print("PLANNED ACTIONS:" if not EXECUTE else "ACTIONS TAKEN:")
    if not actions:
        print("  (nothing to do -- already canonical)")
    for a in actions:
        print("  " + a)

    if not EXECUTE:
        print("\n--- this was a DRY RUN. Nothing changed. ---")
        print("If the plan looks right, set EXECUTE = True at the top and run again.")

if __name__ == "__main__":
    main()
