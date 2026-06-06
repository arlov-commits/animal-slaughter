"""
profile_slaughter.py  -- discover what's actually in the slaughter data.
Run this once and paste me the output; it drives the Clock design.
"""
import sqlite3, os

DB_PATH = r"C:\Users\arteu\Documents\Animal Slaughter\working files\fao_production.db"

con = sqlite3.connect(DB_PATH)
cur = con.cursor()

def show(title, q):
    print(f"\n=== {title} ===")
    for r in cur.execute(q):
        print("  " + " | ".join("" if x is None else str(x) for x in r))

# 1. What elements exist + their units (so we know which = head count)
show("ELEMENTS + UNITS (row counts)",
     "SELECT element, unit, COUNT(*) c FROM production GROUP BY element, unit ORDER BY c DESC")

# 2. All items that have a 'Producing Animals/Slaughtered' record (the head-count measure)
show("ITEMS WITH SLAUGHTER HEAD-COUNTS (element_code 5320/5321)",
     """SELECT item, unit, COUNT(*) c, MIN(year), MAX(year)
        FROM production
        WHERE element = 'Producing Animals/Slaughtered'
        GROUP BY item ORDER BY c DESC""")

# 3. World totals 2023 for each slaughtered species (head count), countries only
show("WORLD 2023 SLAUGHTER HEAD-COUNT BY SPECIES (countries only, summed)",
     """SELECT item, unit, ROUND(SUM(value)) total
        FROM production
        WHERE element='Producing Animals/Slaughtered'
          AND is_aggregate=0 AND year=2023
        GROUP BY item ORDER BY total DESC""")

# 4. Does the dataset carry a 'World' aggregate row we could use directly?
show("WORLD-LEVEL AREAS AVAILABLE (aggregates)",
     """SELECT DISTINCT area FROM production
        WHERE is_aggregate=1 AND area LIKE '%World%'""")

# 5. Fish/aquatic presence? (likely NOT in this file -- confirm)
show("ANY AQUATIC/FISH ITEMS?",
     """SELECT DISTINCT item FROM production
        WHERE LOWER(item) LIKE '%fish%' OR LOWER(item) LIKE '%aqua%'
           OR LOWER(item) LIKE '%mollusc%' OR LOWER(item) LIKE '%crustac%'
        LIMIT 20""")

con.close()
print("\n(done)")