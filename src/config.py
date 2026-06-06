# central paths
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, 'data', 'db', 'fao_production.db')

# ---- analysis settings: year completeness (EXPLICIT, no heuristics) ----
# FAO's most recent year(s) are typically partial (countries report late) and
# read ~10-20% low. Generators must EXCLUDE any year after LATEST_COMPLETE_YEAR
# and any year listed in EXCLUDE_YEARS. Bump LATEST_COMPLETE_YEAR deliberately
# after checking FAO documentation (e.g. to 2024 next year once data fills in).
LATEST_COMPLETE_YEAR = 2023   # most recent year considered complete
EXCLUDE_YEARS = []            # rare explicit gap years to drop, e.g. [2020]
