"""v4 step 5: monthly 30 m GPP and Reco for a city-year with the UFLUX v3.8 final models (read-only model files).

Inputs per 30 m pixel: HLS EVI2 (optionally harmonised to MCD43C4: EVI2' = a + b * EVI2) and IGBP derived from the
Dynamic World annual label; every other feature comes from the pixel's 0.05 deg cell (04_city_met_features.py).

Dynamic World -> IGBP used by the model
  trees  -> forest IGBP of the cell in MCD12Q1 (1-5, 8); else the city's most common one; else by Koppen group
            (A 2 EBF, B 8 WSA, C 4 DBF, D 5 MF, E 1 ENF)
  grass 10 GRA | flooded vegetation 11 WET | crops 12 CRO | shrub 7 OSH
  built 10 GRA (no urban tower in training; built pixels are kept but flagged via DW_label, so analyses can drop
               or down-weight them)
  water, bare, snow -> not predicted (as v3.8 excludes IGBP 15-17)

Output: <out>/<city>/<city>_<year>_flux.tif, int16 bands GPP_01..12, Reco_01..12 (+ NEE_01..12 if the v4 NEE model exists), g C m-2 d-1 x 1e3, nodata -32768.
usage: python 05_predict_city.py PULL_DIR OUT_DIR HARMONISE(none|<summary csv>) YEARS CITY_ID [CITY_ID ...]
"""
import os, sys, json, time
from pathlib import Path
import numpy as np, pandas as pd, rasterio, joblib

MODEL_DIR = Path(r"D:\workspace\UFLUX\2_Monthly")    # read only
MET_DIR = Path(r"D:\publications\urban_sust\data\v4\met")
NODATA = -32768
SCALE = 1e-3
N_THREADS = 16                                         # headroom: 64 logical CPUs on the workstation
KG_FOREST = {"A": 2, "B": 8, "C": 4, "D": 5, "E": 1}
DW2IGBP = {2: 10, 3: 11, 4: 12, 5: 7, 6: 10}           # trees (1) handled separately; 0, 7, 8 excluded

meta = json.loads((MODEL_DIR / "UFLUX_monthly_final_meta.json").read_text(encoding="utf-8"))
MODELS = {}
for target, name in [("GPP_NT", "GPP"), ("Reco_NT", "Reco")]:
    info = meta["final_sets"][target]
    mdl = joblib.load(MODEL_DIR / info["model_file"])
    try:
        mdl.set_params(device="cuda", n_jobs=N_THREADS)
    except Exception:                                  # noqa: BLE001
        mdl.set_params(n_jobs=N_THREADS)
    MODELS[name] = (mdl, info["features"])
# direct NEE model trained in 07_train_nee.py (leave-site-out CV R2 0.44 vs 0.35 for Reco - GPP)
NEE_META = Path(r"D:\publications\urban_sust\data\v4\models\UFLUX_monthly_NEE_meta.json")
if NEE_META.exists():
    nm = json.loads(NEE_META.read_text(encoding="utf-8"))
    mdl = joblib.load(NEE_META.parent / nm["model_file"])
    mdl.set_params(device="cuda", n_jobs=N_THREADS)
    MODELS["NEE"] = (mdl, nm["features"])
NB = 12 * len(MODELS)


def kg_group(code):
    if not np.isfinite(code): return "C"
    return "A" if code <= 3 else "B" if code <= 7 else "C" if code <= 16 else "D" if code <= 28 else "E"


def predict_city_year(pull_dir, out_dir, cid, year, coef, clim=None):
    """clim: optional (12, H, W) int16 per-pixel same-month EVI2 climatology (median over all pulled years, raw HLS
    scale) used to fill months with no clear observation; filled months are flagged in the last band (bit m-1)."""
    src = Path(pull_dir) / cid / f"{cid}_{year}.tif"
    out = Path(out_dir) / cid / f"{cid}_{year}_flux.tif"
    if out.exists():
        return out, 0
    with rasterio.open(src) as s:
        a = s.read(); prof = s.profile; tr = s.transform
    H, W = a.shape[1:]
    g_row0 = int(round((90 - tr.f) * 3600)); g_col0 = int(round((tr.c + 180) * 3600))
    row05 = (g_row0 + np.arange(H)) // 180; col05 = (g_col0 + np.arange(W)) // 180
    met = pd.read_parquet(MET_DIR / f"{cid}.parquet")
    met = met[met.year == year]
    # forest IGBP per cell
    cell = met[met.month == 1].set_index(["row05", "col05"])
    forest_ok = cell.IGBP_modis.isin([1, 2, 3, 4, 5, 8])
    city_forest = int(cell.IGBP_modis[forest_ok].mode().iloc[0]) if forest_ok.any() else \
        KG_FOREST[kg_group(cell.KOPPEN_code.median())]
    cell_forest = cell.IGBP_modis.where(forest_ok, city_forest)

    lab = a[12]
    igbp = np.full((H, W), -1, np.int16)
    for k, v in DW2IGBP.items():
        igbp[lab == k] = v
    trees = lab == 1
    if trees.any():
        rr, cc = np.nonzero(trees)
        key = pd.MultiIndex.from_arrays([row05[rr], col05[cc]])
        igbp[rr, cc] = cell_forest.reindex(key).fillna(city_forest).to_numpy().astype(np.int16)

    res = np.full((NB + 1, H, W), NODATA, np.int16)
    filled = np.zeros((H, W), np.int16)
    n_tot = 0
    for m in range(1, 13):
        ev = a[m - 1].astype(np.float32)
        if clim is not None:
            miss = (ev == NODATA) & (clim[m - 1] != NODATA)
            ev[miss] = clim[m - 1][miss]
            filled[miss] |= np.int16(1 << (m - 1))
        ok = (ev != NODATA) & (igbp > 0)
        ev = ev * 1e-4
        if coef is not None:
            ev = coef[0] + coef[1] * ev
        ok &= (ev >= 0) & (ev <= 1)
        rr, cc = np.nonzero(ok)
        if len(rr) == 0:
            continue
        mm = met[met.month == m].set_index(["row05", "col05"])
        pos = mm.index.get_indexer(pd.MultiIndex.from_arrays([row05[rr], col05[cc]]))
        good = pos >= 0
        rr, cc, pos = rr[good], cc[good], pos[good]
        for j, (name, (mdl, feats)) in enumerate(MODELS.items()):
            X = np.empty((len(rr), len(feats)), np.float32)
            for i, f in enumerate(feats):
                if f == "EVI2":
                    X[:, i] = ev[rr, cc]
                elif f == "IGBP_code":
                    X[:, i] = igbp[rr, cc]
                else:
                    X[:, i] = mm[f].to_numpy(np.float32)[pos]
            p = mdl.predict(X)
            if name != "NEE":
                p = np.clip(p, 0, None)          # GPP, Reco >= 0 (as v3.8); NEE keeps its sign
            res[j * 12 + m - 1, rr, cc] = np.clip(np.round(p / SCALE), -32767, 32767).astype(np.int16)
        n_tot += len(rr)
    res[NB] = np.where(lab != NODATA, filled, NODATA)
    out.parent.mkdir(parents=True, exist_ok=True)
    prof.update(count=NB + 1)
    tmp = str(out) + ".part"
    with rasterio.open(tmp, "w", **prof) as d:
        d.write(res)
        d.descriptions = tuple([f"{n}_{m:02d}" for n in MODELS for m in range(1, 13)] + ["EVI2_FILLED_MONTH_BITS"])
        d.update_tags(units="g C m-2 d-1", scale_factor=str(SCALE), model="UFLUX monthly v3.8 final (GPP M_HEAT, Reco M_SOIL)",
                      evi2_harmonisation=str(coef), city_forest_igbp=str(city_forest))
    os.replace(tmp, out)
    return out, n_tot


def main():
    pull_dir, out_dir, harm, years = sys.argv[1:5]
    y = [int(v) for v in years.split("-")]
    coefs = {}
    if harm != "none":
        h = pd.read_csv(harm)
        coefs = {r.city_id: (r.a, r.b) for r in h.itertuples()}
    for cid in sys.argv[5:]:
        for yr in range(y[0], y[-1] + 1):
            t0 = time.time()
            p, n = predict_city_year(pull_dir, out_dir, cid, yr, coefs.get(cid) if harm != "none" else None)
            print(f"{cid} {yr}: {n:,} pixel-months, {time.time() - t0:.0f}s, {os.path.getsize(p) / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    main()
