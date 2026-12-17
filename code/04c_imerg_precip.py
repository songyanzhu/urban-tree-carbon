"""v4 step 4c: gauge-calibrated precipitation (GPM IMERG V07 monthly, GEE NASA/GPM_L3/IMERG_MONTHLY_V07) on each city's
0.05 deg met cells, 2016-2025, for the ET water-supply constraint and ET/P (ERA5-Land P is strongly low over tropical
coasts, e.g. Recife 2019 ~710 mm vs IMERG 1334 mm). Not a model driver (the models keep ERA5-Land as in UFLUX v3.8).
IMERG ends 2025-09: Oct-Dec 2025 are filled with the 2016-2024 same-month mean of the cell (flag column).
Output: data/v4/met_imerg/<city>.parquet (year, month, row05, col05, P_mm, filled). Resumable.
"""
import os, sys
from pathlib import Path
import numpy as np, pandas as pd, ee
from concurrent.futures import ThreadPoolExecutor

ee.Initialize(project=os.environ.get('EE_PROJECT', 'YOUR_GEE_PROJECT'), opt_url='https://earthengine-highvolume.googleapis.com')
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
OUT = D_V4 / "met_imerg"; OUT.mkdir(exist_ok=True)
COL = ee.ImageCollection("NASA/GPM_L3/IMERG_MONTHLY_V07").filterDate("2016-01-01", "2026-01-01").select("precipitation")
MONTHS = [(int(d[:4]), int(d[4:6])) for d in COL.aggregate_array("system:index").getInfo()]
STACK = COL.map(lambda i: i.multiply(ee.Number(i.date().advance(1, "month").difference(i.date(), "hour")))).toBands()


def one(cid):
    out = OUT / f"{cid}.parquet"
    if out.exists():
        return cid, "skip"
    cells = pd.read_parquet(D_V4 / "met" / f"{cid}.parquet", columns=["row05", "col05"]).drop_duplicates()
    r0, r1, c0, c1 = cells.row05.min(), cells.row05.max(), cells.col05.min(), cells.col05.max()
    req = {"expression": STACK, "fileFormat": "NUMPY_NDARRAY",
           "grid": {"dimensions": {"width": int(c1 - c0 + 1), "height": int(r1 - r0 + 1)},
                    "affineTransform": {"scaleX": 0.05, "shearX": 0, "translateX": -180 + c0 * 0.05,
                                        "shearY": 0, "scaleY": -0.05, "translateY": 90 - r0 * 0.05},
                    "crsCode": "EPSG:4326"}}
    a = ee.data.computePixels(req)
    arr = np.stack([a[n] for n in a.dtype.names]).astype(np.float32)          # (months, H, W) mm/month
    rows = []
    for k, (y, m) in enumerate(MONTHS):
        rows.append(pd.DataFrame({"year": y, "month": m, "row05": cells.row05.values, "col05": cells.col05.values,
                                  "P_mm": arr[k, cells.row05.values - r0, cells.col05.values - c0], "filled": False}))
    d = pd.concat(rows)
    clim = d[d.year < 2025].groupby(["month", "row05", "col05"]).P_mm.mean()
    have = set(MONTHS)
    for m in range(1, 13):
        if (2025, m) not in have:
            f = clim.loc[m].reset_index(); f["year"] = 2025; f["month"] = m; f["filled"] = True
            d = pd.concat([d, f[d.columns]])
    d.to_parquet(out, index=False)
    return cid, "ok"


if __name__ == "__main__":
    cities = sys.argv[1:] or sorted(p.stem for p in (D_V4 / "met").glob("*.parquet"))
    with ThreadPoolExecutor(8) as pool:
        for cid, st in pool.map(one, cities):
            print(cid, st, flush=True)
