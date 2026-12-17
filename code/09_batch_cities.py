"""v4 step 9: run all cities end to end, resumable.

Per city: pull 2016-2025 HLS EVI2 + Dynamic World (02) -> fit HLS->MCD43C4 EVI2 harmonisation over all years (03;
fallback = median of the cities fitted so far, else identity, when < 30 pairs or r < 0.5) -> per-pixel same-month
climatology to fill months with no clear observation -> monthly 30 m GPP / Reco / NEE (05).
Bulky files go to H (as the user asked); the status table and harmonisation summary stay on D.
Existing outputs are skipped, so the script can be restarted at any time. A failing city is logged and skipped.

usage: python 09_batch_cities.py [CITY_ID ...]        (no ids = all 254, largest population first)
"""
import importlib.util, os, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio

CODE = Path(__file__).parent
H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
PULL_DIR, FLUX_DIR = H_ROOT / "hls", H_ROOT / "flux"
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
STATUS = D_V4 / "batch_status.csv"
HARM = D_V4 / "harmonize_summary_all.csv"
YEARS = list(range(2016, 2026))
NODATA = -32768


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", "").lstrip("0123456789_"), CODE / name)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


pull = load("02_pull_hls_evi2.py")
harm = load("03_harmonize_evi2.py")
pred = load("05_predict_city.py")


def fit_coef(cid, done):
    d = harm.city_pairs(str(PULL_DIR), cid)
    if len(d):
        d.to_csv(PULL_DIR / f"harmonize_{cid}.csv", index=False)
    if len(d) >= 30:
        r = np.corrcoef(d.hls, d.mcd)[0, 1]
        if r >= 0.5:
            b, a = np.polyfit(d.hls, d.mcd, 1)
            return (float(a), float(b)), dict(n=len(d), r=round(r, 3), a=round(a, 4), b=round(b, 3), source="city")
    if len(done) >= 5:
        a, b = float(done.a.median()), float(done.b.median())
        return (a, b), dict(n=len(d), r=np.nan, a=round(a, 4), b=round(b, 3), source="median_of_cities")
    return (0.0, 1.0), dict(n=len(d), r=np.nan, a=0.0, b=1.0, source="identity")


def climatology(cid):
    files = [PULL_DIR / cid / f"{cid}_{y}.tif" for y in YEARS]
    files = [f for f in files if f.exists()]
    with rasterio.open(files[0]) as s:
        H, W = s.height, s.width
    clim = np.full((12, H, W), NODATA, np.int16)
    for m in range(1, 13):
        stack = np.empty((len(files), H, W), np.float32)
        for i, f in enumerate(files):
            with rasterio.open(f) as s:
                stack[i] = s.read(m)
        stack[stack == NODATA] = np.nan
        with np.errstate(all="ignore"):
            med = np.nanmedian(stack, 0)
        clim[m - 1] = np.where(np.isfinite(med), np.round(med), NODATA).astype(np.int16)
        del stack
    return clim


def log_status(row):
    new = not STATUS.exists()
    pd.DataFrame([row]).to_csv(STATUS, mode="a", header=new, index=False)


def main():
    cities = gpd.read_file(D_V4 / "cities_254.gpkg").set_index("city_id", drop=False)
    ids = sys.argv[1:] or cities.city_id.tolist()
    done_h = pd.read_csv(HARM) if HARM.exists() else pd.DataFrame(columns=["city_id", "a", "b"])
    PULL_DIR.mkdir(parents=True, exist_ok=True); FLUX_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(pull.N_WORKERS) as pool:
        for k, cid in enumerate(ids):
            t0 = time.time(); row = dict(city_id=cid, start=time.strftime("%Y-%m-%d %H:%M"))
            try:
                if (FLUX_DIR / cid / f"{cid}_{YEARS[-1]}_flux.tif").exists() and cid in set(done_h.city_id):
                    print(f"[{k + 1}/{len(ids)}] {cid}: already done", flush=True); continue
                r = cities.loc[cid]
                with ThreadPoolExecutor(5) as yp:              # years in parallel; tiles share the GEE pool
                    list(yp.map(lambda y: pull.pull_city_year(r, y, str(PULL_DIR), pool), YEARS))
                row["pull_s"] = round(time.time() - t0)
                ref = done_h[done_h["source"] == "city"] if "source" in done_h.columns else done_h
                coef, info = fit_coef(cid, ref)
                row.update(info)
                done_h = pd.concat([done_h[done_h.city_id != cid], pd.DataFrame([dict(city_id=cid, **info)])])
                done_h.to_csv(HARM, index=False)
                clim = climatology(cid)
                t1 = time.time(); npx = 0
                for y in YEARS:
                    _, n = pred.predict_city_year(str(PULL_DIR), str(FLUX_DIR), cid, y, coef, clim)
                    npx += n
                del clim
                row.update(pred_s=round(time.time() - t1), pixel_months=npx,
                           GB_hls=round(sum(f.stat().st_size for f in (PULL_DIR / cid).glob("*.tif")) / 1e9, 3),
                           GB_flux=round(sum(f.stat().st_size for f in (FLUX_DIR / cid).glob("*.tif")) / 1e9, 3),
                           status="ok")
            except Exception as e:                       # noqa: BLE001
                row.update(status="error", error=repr(e)[:300])
                traceback.print_exc()
            row["total_s"] = round(time.time() - t0)
            log_status(row)
            print(f"[{k + 1}/{len(ids)}] {cid}: {row.get('status')} in {row['total_s']}s "
                  f"(harm {row.get('source')}, r {row.get('r')})", flush=True)


if __name__ == "__main__":
    main()
