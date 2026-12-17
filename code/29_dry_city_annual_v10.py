"""v10 step 29 (= step 20 with product-matched annual caps): dry-city tree ET vs rainfall -- sensitivity to the precipitation product, the greenness thresholds of
the water-supply cap, and the ET estimation error.

Cities: tree-labelled area >= 1% and city-mean P < 500 mm yr-1 in IMERG OR in ERA5-Land (union of the two
eligibility sets). Tree pixels = 2016-2025 mode Dynamic World class trees (as in v7).
Per city (tree pixels, area-weighted, 2016-2025 means):
  ET (uncapped), ET_c with the cap rainfall from IMERG (main) or ERA5-Land, for greenness thresholds
  (EVI2_soil, EVI2_veg) in {(0.05,0.4), (0.10,0.4), (0.10,0.5) main, (0.10,0.6), (0.15,0.6), (0.20,0.7)}
  P_imerg, P_era5 at the tree pixels (all years, and 2016-2024 only: IMERG Oct-Dec 2025 are climatology-filled)
  number of years with tree ET_c > P and with uncapped ET > P, for each product; v10: the annual ET_c is capped with
  the rainfall of the same product (step 20 capped the annual series with IMERG only)
Estimation error (in 21_v8_numbers / here): relative error of the held-out annual site-mean ET of the LE model at
FLUXNET sites with P < 600 mm (le_cv_site_annual.csv; positive = model too high). Tree ET_c / (1 + e) is compared
with P for e at the 50th, 75th and 90th percentile.
Output data/v4/analysis/v8/dry_city_sensitivity.csv, dry_city_error.csv
"""
import sys, importlib.util
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, rasterio

CODE = Path(__file__).parent
H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
OUT = D_V4 / "analysis" / "v10"; OUT.mkdir(parents=True, exist_ok=True)
YEARS = list(range(2016, 2026)); NODATA = -32768
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], np.float32)
FV = [(0.05, 0.4), (0.10, 0.4), (0.10, 0.5), (0.10, 0.6), (0.15, 0.6), (0.20, 0.7)]


def load(name):
    spec = importlib.util.spec_from_file_location("s10", CODE / name)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def city(cid):
    s10 = load("10_city_summary.py")
    annual, mode_label, PIX_M = s10.annual, s10.mode_label, s10.PIX_M
    fl = H_ROOT / "flux" / cid / f"{cid}_{YEARS[0]}_flux.tif"
    with rasterio.open(fl) as s:
        H, W = s.height, s.width; tr = s.transform
    lat = tr.f + (np.arange(H) + .5) * tr.e
    area = np.broadcast_to((PIX_M ** 2 * np.cos(np.radians(lat)))[:, None], (H, W)).astype(np.float32)
    Y = len(YEARS)
    g_row0 = int(round((90 - tr.f) * 3600)); g_col0 = int(round((tr.c + 180) * 3600))
    r05 = (g_row0 + np.arange(H)) // 180; c05 = (g_col0 + np.arange(W)) // 180
    im = pd.read_parquet(D_V4 / "met_imerg" / f"{cid}.parquet")
    p_im = im.groupby(["year", "row05", "col05"]).P_mm.sum()
    me = pd.read_parquet(D_V4 / "met" / f"{cid}.parquet")
    me["P_mm"] = me.precipitation_mm_day * me.month.map(lambda m: DAYS[m - 1])
    p_er = me.groupby(["year", "row05", "col05"]).P_mm.sum()
    lab = np.full((Y, H, W), NODATA, np.int16)
    et = np.full((Y, H, W), np.nan, np.float32); emax = et.copy(); pim = et.copy(); per = et.copy()
    for i, y in enumerate(YEARS):
        etf = H_ROOT / "et" / cid / f"{cid}_{y}_et.tif"
        if etf.exists():
            with rasterio.open(etf) as s:
                et[i] = annual(s.read(list(range(1, 13))))[0]
        with rasterio.open(H_ROOT / "hls" / cid / f"{cid}_{y}.tif") as s:
            lab[i] = s.read(13)
            ev = s.read(list(range(1, 13))).astype(np.float32); ev[ev == NODATA] = np.nan
        with np.errstate(all="ignore"):
            emax[i] = np.nanmax(ev, 0) / 1e4
        del ev
        pim[i] = p_im.loc[y].unstack().reindex(index=r05, columns=c05).to_numpy(np.float32)
        if y in p_er.index.get_level_values(0):
            per[i] = p_er.loc[y].unstack().reindex(index=r05, columns=c05).to_numpy(np.float32)
    sel = mode_label(lab) == 1
    a = area[sel]; E = et[:, sel]; EM = emax[:, sel]; PI = pim[:, sel]; PE = per[:, sel]

    def wmean(x):                       # area-weighted mean over tree pixels of a per-pixel value
        f = np.isfinite(x); return float(np.average(x[f], weights=a[f])) if f.any() else np.nan

    def capped(P, soil, veg):           # (Y, n) capped ET
        with np.errstate(all="ignore"):
            fv = np.clip((EM - soil) / (veg - soil), 0, 1)
        fv[~np.isfinite(fv)] = 0
        return np.where(np.isfinite(P), (1 - fv) * np.minimum(E, P) + fv * E, E)

    row = {"city_id": cid, "tree_km2": a.sum() / 1e6}
    with np.errstate(all="ignore"):
        row["tree_ET"] = wmean(np.nanmean(E, 0))
        row["tree_P_imerg"] = wmean(np.nanmean(PI, 0)); row["tree_P_era5"] = wmean(np.nanmean(PE, 0))
        row["tree_P_imerg_2016_2024"] = wmean(np.nanmean(PI[:-1], 0)); row["tree_P_era5_2016_2024"] = wmean(np.nanmean(PE[:-1], 0))
        row["tree_EVI2max"] = wmean(np.nanmean(EM, 0))
        for soil, veg in FV:
            for pn, P in [("imerg", PI), ("era5", PE)]:
                row[f"tree_ETc_{pn}_{soil:.2f}_{veg:.2f}"] = wmean(np.nanmean(capped(P, soil, veg), 0))
        for pn, P in [("imerg", PI), ("era5", PE)]:
            ec = capped(P, 0.10, 0.50)          # v10: annual ET_c capped with the same product as the rainfall it is compared with
            n_c = n_u = 0
            for i in range(Y):
                pi = wmean(P[i])
                if not np.isfinite(pi):
                    continue
                n_c += wmean(ec[i]) > pi; n_u += wmean(E[i]) > pi
            row[f"years_ETc_gt_P_{pn}"] = n_c; row[f"years_ET_gt_P_{pn}"] = n_u
            row[f"years_P_{pn}"] = int(sum(np.isfinite(wmean(P[i])) for i in range(Y)))
    return row


def main():
    cw = pd.read_csv(D_V4 / "analysis" / "v7" / "v7_carbon_water_city.csv", index_col=0)
    s = cw[cw.tree_area >= 0.01]
    cand = s[(s.P_imerg < 500) | (s.city_P_era5 < 500)]
    ids = list(cand.index) if len(sys.argv) < 2 else sys.argv[1:]
    with ProcessPoolExecutor(10) as ex:
        rows = list(ex.map(city, ids))
    r = pd.DataFrame(rows).set_index("city_id")
    r = r.join(cand[["P_imerg", "city_P_era5", "tree_area"]].rename(columns={"P_imerg": "city_P_imerg"}))
    r["elig_imerg"] = r.city_P_imerg < 500; r["elig_era5"] = r.city_P_era5 < 500
    # ET estimation error at dry FLUXNET sites (held-out annual site means)
    le = pd.read_csv(D_V4 / "analysis" / "le_cv_site_annual.csv")
    dry = le[le.P < 600]; e = (dry.p - dry.o) / dry.o
    q = {f"e_q{int(k * 100)}": float(e.quantile(k)) for k in [.1, .25, .5, .75, .9]}
    pd.DataFrame([{"n_sites": len(dry), "mean": e.mean(), **q}]).to_csv(OUT / "dry_city_error.csv", index=False)
    for k in ["e_q50", "e_q75", "e_q90"]:
        r[f"tree_ETc_adj_{k}"] = r["tree_ETc_imerg_0.10_0.50"] / (1 + q[k])
    r.to_csv(OUT / "dry_city_sensitivity.csv")
    pd.set_option("display.width", 250)
    print(r.round(2).T.to_string())
    print(q)


if __name__ == "__main__":
    main()
