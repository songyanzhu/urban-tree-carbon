"""v4 step 9b: monthly 30 m ET for every city-year with the direct LE model (07b), same inputs as 09.

Reuses 05_predict_city.predict_city_year with only the LE model plugged in (wrapped to return ET in mm d-1 =
LE * 86400 / 2.45e6, so the int16 x1e3 encoding holds up to 32 mm d-1), the per-city EVI2 harmonisation recorded in
batch_status.csv, and the same per-pixel same-month EVI2 climatology for gap months.
Output: H:/publications/urban_sust/data_v4/et/<city>/<city>_<year>_et.tif, bands ET_01..12 (mm d-1 x 1e3) + filled bits.
Resumable; failures are logged in data/v4/et_status.csv and skipped.
usage: python 09b_batch_et.py [CITY_ID ...]
"""
import importlib.util, json, os, sys, time, traceback
from pathlib import Path
import numpy as np, pandas as pd, rasterio, joblib

CODE = Path(__file__).parent
H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
PULL_DIR, ET_DIR = H_ROOT / "hls", H_ROOT / "et"
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
STATUS = D_V4 / "et_status.csv"
YEARS = list(range(2016, 2026))
NODATA = -32768
LE2ET = 86400 / 2.45e6

spec = importlib.util.spec_from_file_location("pred", CODE / "05_predict_city.py")
pred = importlib.util.module_from_spec(spec); spec.loader.exec_module(pred)


class ETModel:
    def __init__(self, m): self.m = m
    def predict(self, X): return self.m.predict(X) * LE2ET


meta = json.loads((D_V4 / "models" / "UFLUX_monthly_LE_meta.json").read_text(encoding="utf-8"))
le = joblib.load(D_V4 / "models" / meta["model_file"]); le.set_params(n_jobs=16)
pred.MODELS = {"ET": (ETModel(le), meta["features"])}
pred.NB = 12


def climatology(cid):
    files = [f for f in (PULL_DIR / cid / f"{cid}_{y}.tif" for y in YEARS) if f.exists()]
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


def main():
    st = pd.read_csv(D_V4 / "batch_status.csv").drop_duplicates("city_id", keep="last").set_index("city_id")
    cities = sys.argv[1:] or st.index.tolist()
    done = set(pd.read_csv(STATUS).city_id) if STATUS.exists() else set()
    for i, cid in enumerate(cities, 1):
        if cid in done:
            continue
        t0 = time.time(); status = "ok"
        try:
            coef = (st.loc[cid, "a"], st.loc[cid, "b"])
            clim = climatology(cid)
            for y in YEARS:
                out = ET_DIR / cid / f"{cid}_{y}_et.tif"
                if out.exists():
                    continue
                p, _ = pred.predict_city_year(str(PULL_DIR), str(ET_DIR), cid, y, coef, clim)
                with rasterio.open(p, "r+") as d:
                    d.descriptions = tuple([f"ET_{m:02d}" for m in range(1, 13)] + ["EVI2_FILLED_MONTH_BITS"])
                    d.update_tags(units="mm d-1", scale_factor="0.001", model=f"v4 direct LE model {meta['model_file']}")
                os.replace(p, out)
            del clim
        except Exception:                                    # noqa: BLE001
            status = "error: " + traceback.format_exc().strip().splitlines()[-1][:200]
        row = pd.DataFrame([{"city_id": cid, "status": status, "seconds": round(time.time() - t0)}])
        row.to_csv(STATUS, mode="a", header=not STATUS.exists(), index=False)
        print(f"[{i}/{len(cities)}] {cid}: {status} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
