import json, re

path = r"C:\Users\arteu\Documents\Animal Slaughter\src\views\clock_data.js"
d = open(path, encoding="utf-8").read()
j = json.loads(re.search(r"window.CLOCK_DATA = (.*);", d, re.S).group(1))

print("years:", j["years"][0], "-", j["years"][-1])
print("species:", len(j["species"]))
total = 0
for s in j["species"]:
    v = s["values"][-1]
    total += v or 0
    print(f"  {s['name']:<22} {v:>15,.0f}" if v else f"  {s['name']:<22} (no latest)")
print(f"TOTAL latest: {total:,.0f}")