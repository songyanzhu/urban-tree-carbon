"""v4 step 4e: WorldPop population for the 254 cities, 2016-2025 (socio-economic analysis).

Source: WorldPop R2024B v1 constrained 100 m (3 arc-second) country rasters, people per pixel,
local copy H:/publications/urban_sust/data/1_Worldpop/<ISO>_pop_<year>.tif.
Cross-border cities sum all overlapping country rasters (each pixel belongs to one country, nodata elsewhere).
Outputs
  H:/publications/urban_sust/data_v4/pop/<city>_pop.tif   on the VIIRS NTL grid (1/240 deg, 5x5 WorldPop px):
        bands pop_2016..pop_2025 (people per NTL pixel, whole bbox), inside_frac (fraction of the 25 sub-pixels in the UCDB)
  D:/publications/urban_sust/data/v4/analysis/city_year_pop.csv   per city-year: pop inside the UCDB (100 m precision),
        km2, density (people km-2), countries used
Resumable; status in data/v4/pop_status.csv. usage: python 04e_worldpop.py [CITY_ID ...]
"""
import os, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import geometry_mask
from rasterio.transform import Affine
from rasterio.windows import Window

D_V4 = Path(r"D:\publications\urban_sust\data\v4")
WP = Path(r"H:\publications\urban_sust\data\1_Worldpop")
NTL = Path(r"H:\publications\urban_sust\data_v4\ntl")
OUT = Path(r"H:\publications\urban_sust\data_v4\pop"); OUT.mkdir(parents=True, exist_ok=True)
STATUS = D_V4 / "pop_status.csv"
TAB = D_V4 / "analysis" / "city_year_pop.csv"
YEARS = list(range(2016, 2026))
F = 5                                    # WorldPop px per NTL px
R100 = 1 / 1200
N_WORKERS = 4


def country_bounds():
    b = {}
    for f in sorted(WP.glob("*_pop_2020.tif")):
        with rasterio.open(f) as s:
            b[f.name[:3]] = s.bounds
    return b


BOUNDS = country_bounds()


def one(row):
    cid = row.city_id; t0 = time.time()
    with rasterio.open(NTL / f"{cid}_ntl.tif") as s:
        tr, H, W = s.transform, s.height, s.width
    x0, y1 = tr.c, tr.f; x1, y0 = x0 + W * tr.a, y1 + H * tr.e
    isos = [k for k, b in BOUNDS.items() if b.left < x1 and b.right > x0 and b.bottom < y1 and b.top > y0]
    tr100 = Affine(R100, 0, x0, 0, -R100, y1)
    inside = ~geometry_mask([row.geometry], (H * F, W * F), tr100, all_touched=False)
    lat = y1 - (np.arange(H * F) + .5) * R100
    area = (np.radians(R100) * 6371.0088) ** 2 * np.cos(np.radians(lat))
    km2 = float((inside * area[:, None]).sum())
    used, pops, rows = set(), [], []
    for y in YEARS:
        p = np.zeros((H * F, W * F), np.float64)
        for iso in isos:
            f = WP / f"{iso}_pop_{y}.tif"
            if not f.exists():
                continue
            with rasterio.open(f) as s:
                c0 = int(round((x0 - s.transform.c) / R100)); r0 = int(round((s.transform.f - y1) / R100))
                a = s.read(1, window=Window(c0, r0, W * F, H * F), boundless=True, fill_value=s.nodata).astype(np.float64)
            a[(a == s.nodata) | ~np.isfinite(a) | (a < 0)] = 0
            if a.sum() > 0:
                used.add(iso)
            p += a
        pops.append(p.reshape(H, F, W, F).sum((1, 3)).astype(np.float32))
        pin = float(p[inside].sum())
        rows.append({"city_id": cid, "year": y, "pop": pin, "km2": km2, "density": pin / km2})
    for r in rows:
        r["countries"] = "+".join(sorted(used))
    frac = inside.reshape(H, F, W, F).mean((1, 3)).astype(np.float32)
    out = OUT / f"{cid}_pop.tif"; tmp = out.with_suffix(".tif.part")
    with rasterio.open(tmp, "w", driver="GTiff", height=H, width=W, count=len(YEARS) + 1, dtype="float32",
                       crs="EPSG:4326", transform=tr, compress="deflate") as d:
        d.write(np.stack(pops + [frac]))
        d.descriptions = tuple([f"pop_{y}" for y in YEARS] + ["inside_frac"])
        d.update_tags(source="WorldPop R2024B v1 constrained 100 m, aggregated 5x5 to the VIIRS 15 arc-second grid",
                      units="people per pixel")
    os.replace(tmp, out)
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
