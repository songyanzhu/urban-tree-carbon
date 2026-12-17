"""v4 step 4d: VIIRS night-time lights for the 254 cities, 2016-2025 (socio-economic analysis).

Source: GEE NOAA/VIIRS/DNB/ANNUAL_V21 (2016-2021) + ANNUAL_V22 (2022-2025), as the v2 notebook (band 'average'),
plus 'average_masked' (background/outlier-masked) and 'cf_cvg' (cloud-free coverage days) for QA.
Native 15 arc-second grid (1/240 deg, aligned to -180/90, so 12 px per 0.05 deg met cell), cropped to the UCDB bbox.
Outputs
  H:/publications/urban_sust/data_v4/ntl/<city>_ntl.tif   30 float32 bands: avg_YYYY, avgm_YYYY, cfcvg_YYYY;
                                                          inside-UCDB mask in a tag-free 31st band (1/0)
  D:/publications/urban_sust/data/v4/analysis/city_year_ntl.csv   per city-year inside the UCDB polygon:
      area-weighted mean and sum (nW cm-2 sr-1 x km2) of avg / avgm, mean cf_cvg, lit fraction (avgm > 0)
Resumable; status in data/v4/ntl_status.csv. usage: python 04d_viirs_ntl.py [CITY_ID ...]
"""
import os, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio, ee
from rasterio.features import geometry_mask
from rasterio.transform import Affine

ee.Initialize(project=os.environ.get('EE_PROJECT', 'YOUR_GEE_PROJECT'), opt_url='https://earthengine-highvolume.googleapis.com')
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
OUT = Path(r"H:\publications\urban_sust\data_v4\ntl"); OUT.mkdir(parents=True, exist_ok=True)
STATUS = D_V4 / "ntl_status.csv"
TAB = D_V4 / "analysis" / "city_year_ntl.csv"
YEARS = list(range(2016, 2026))
RES = 1 / 240
BANDS = ["average", "average_masked", "cf_cvg"]
SHORT = {"average": "avg", "average_masked": "avgm", "cf_cvg": "cfcvg"}
N_WORKERS = 8


def year_img(y):
    col = "NOAA/VIIRS/DNB/ANNUAL_V21" if y <= 2021 else "NOAA/VIIRS/DNB/ANNUAL_V22"
    im = ee.ImageCollection(col).filterDate(f"{y}-01-01", f"{y + 1}-01-01").first().select(BANDS)
    return im.rename([f"{SHORT[b]}_{y}" for b in BANDS]).toFloat()


STACK = ee.Image.cat([year_img(y) for y in YEARS])
NAMES = [f"{SHORT[b]}_{y}" for y in YEARS for b in BANDS]


def one(row):
    cid = row.city_id; out = OUT / f"{cid}_ntl.tif"
    t0 = time.time()
    x0, y0, x1, y1 = row.geometry.bounds
    c0, c1 = int(np.floor((x0 + 180) / RES)), int(np.ceil((x1 + 180) / RES))
    r0, r1 = int(np.floor((90 - y1) / RES)), int(np.ceil((90 - y0) / RES))
    W, H = c1 - c0, r1 - r0
    tr = Affine(RES, 0, -180 + c0 * RES, 0, -RES, 90 - r0 * RES)
    if not out.exists():
        req = {"expression": STACK, "fileFormat": "NUMPY_NDARRAY",
               "grid": {"dimensions": {"width": W, "height": H},
                        "affineTransform": {"scaleX": RES, "shearX": 0, "translateX": tr.c,
                                            "shearY": 0, "scaleY": -RES, "translateY": tr.f},
                        "crsCode": "EPSG:4326"}}
        a = ee.data.computePixels(req)
        arr = np.stack([a[n] for n in NAMES]).astype(np.float32)
        inside = (~geometry_mask([row.geometry], (H, W), tr, all_touched=False)).astype(np.float32)
        tmp = out.with_suffix(".tif.part")
        with rasterio.open(tmp, "w", driver="GTiff", height=H, width=W, count=len(NAMES) + 1, dtype="float32",
                           crs="EPSG:4326", transform=tr, compress="deflate", nodata=np.nan) as d:
            d.write(np.concatenate([arr, inside[None]]))
            d.descriptions = tuple(NAMES + ["inside_ucdb"])
            d.update_tags(source="NOAA/VIIRS/DNB/ANNUAL_V21 (2016-2021), ANNUAL_V22 (2022-2025)",
                          units="nW cm-2 sr-1 (avg, avgm); days (cfcvg)")
        os.replace(tmp, out)
    with rasterio.open(out) as s:
        arr = s.read(); inside = arr[-1] > 0
    lat = tr.f + (np.arange(H) + .5) * tr.e
    area = np.broadcast_to((np.radians(RES) * 6371.0088) ** 2 * np.cos(np.radians(lat))[:, None], (H, W))
    rows = []
    for y in YEARS:
        g = {b: arr[NAMES.index(f"{SHORT[b]}_{y}")] for b in BANDS}
        ok = inside & np.isfinite(g["average"])
        w = area[ok]
        rows.append({"city_id": cid, "year": y, "km2": float(area[inside].sum()), "valid_frac": float(w.sum() / area[inside].sum()),
                     "ntl_avg_mean": float(np.average(g["average"][ok], weights=w)),
                     "ntl_avg_sum": float((g["average"][ok] * w).sum()),
                     "ntl_avgm_mean": float(np.average(np.nan_to_num(g["average_masked"][ok]), weights=w)),
                     "ntl_avgm_sum": float((np.nan_to_num(g["average_masked"][ok]) * w).sum()),
                     "lit_frac": float(w[np.nan_to_num(g["average_masked"][ok]) > 0].sum() / w.sum()),
                     "cf_cvg_mean": float(np.average(g["cf_cvg"][ok], weights=w))})
    return cid, rows, time.time() - t0


def main():
    cities = gpd.read_file(D_V4 / "cities_254.gpkg")
    if sys.argv[1:]:
        cities = cities[cities.city_id.isin(sys.argv[1:])]
    done = set(pd.read_csv(STATUS).query("status == 'ok'").city_id) if STATUS.exists() else set()
    todo = [r for r in cities.itertuples() if r.city_id not in done]

    def safe(r):
        try:
            return one(r)
        except Exception:                                   # noqa: BLE001
            return r.city_id, "error: " + traceback.format_exc().strip().splitlines()[-1][:200], 0

    with ThreadPoolExecutor(N_WORKERS) as pool:
        for i, (cid, rows, sec) in enumerate(pool.map(safe, todo), 1):
            status = rows if isinstance(rows, str) else "ok"
            if status == "ok":
                pd.DataFrame(rows).to_csv(TAB, mode="a", header=not TAB.exists(), index=False)
            pd.DataFrame([{"city_id": cid, "status": status, "seconds": round(sec)}]).to_csv(
                STATUS, mode="a", header=not STATUS.exists(), index=False)
            print(f"[{i}/{len(todo)}] {cid}: {status} {sec:.0f}s", flush=True)


if __name__ == "__main__":
    main()
