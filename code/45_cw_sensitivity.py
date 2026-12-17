r"""v17 step 45: sensitivity of the tree carbon-water comparison to the NEP scenario and the denominator.

For each of the 226 cities with >= 1% tree cover (mapped area, mode class), the tree carbon-water ratio is the tree share
of positive NEP divided by the tree share of capped ET (ET_c).  Two denominators:
  whole city : shares of all mapped classes (as in the main text)
  vegetation : shares of trees, grass, crops, shrub and flooded vegetation only (built, bare, water, snow excluded)
Four NEP scenarios (step 16 totals): unconstrained, common range, class IQR (main), class median.
Input: data/v4/analysis/v7/v7_class.csv (frozen, step 16).  Output: data/v4/analysis/v17/cw_sensitivity{,_city}.csv
"""
from pathlib import Path
import pandas as pd

import sys
# usage from a review package: python code/45_cw_sensitivity.py source_data/analysis OUT_DIR
D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\publications\urban_sust\data\v4\analysis")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else D / "v17"
OUT.mkdir(parents=True, exist_ok=True)
c = pd.read_csv(D / "v7" / "v7_class.csv")
VEG = ["trees", "grass", "crops", "shrub", "flooded"]
area = c.groupby("city_id").km2.sum()
tree_area = c[c.cls == "trees"].groupby("city_id").km2.sum().reindex(area.index).fillna(0) / area
ids = tree_area.index[tree_area >= 0.01]
SC = {"NEP_ml": "No constraint", "NEP_com": "Common vegetation range", "NEP_c": "Class-specific IQR (main)",
      "NEP_med": "Class-specific median"}
pos = {v: [k for k in c.columns if k.startswith(v + "_") and "pos" in k] for v in SC}
print({k: v for k, v in pos.items()}, [k for k in c.columns if "ET" in k])
rows, city = [], []
for v, lab in SC.items():
    pc = pos[v][0]
    for den, sel in [("whole city", c.cls.notna()), ("vegetation", c.cls.isin(VEG))]:
        d = c[sel]
        tot_n = d.groupby("city_id")[pc].sum(); tot_e = d.groupby("city_id").ET_c_tot.sum()
        t = d[d.cls == "trees"].groupby("city_id")
        r = (t[pc].sum() / tot_n) / (t.ET_c_tot.sum() / tot_e)
        r = r.reindex(ids)
        rows.append({"scenario": lab, "denominator": den, "cities": int(r.notna().sum()), "ratio_gt_1": int((r > 1).sum()),
                     "median_ratio": r.median()})
        city.append(r.rename(f"{v}|{den}"))
T = pd.DataFrame(rows); T.to_csv(OUT / "cw_sensitivity.csv", index=False)
pd.concat(city, axis=1).to_csv(OUT / "cw_sensitivity_city.csv")
et = c.groupby("cls").ET_c_tot.sum(); print("built share of pooled ET_c:", round(et["built"] / et.sum(), 3))
print(T.round(2).to_string(index=False))
