r"""v4 step 16: pixel-level checks for manuscript v7 (Codex pre-submission check, items 1, 3, 4, 5, 7).

One more pass over the 30 m annual fluxes of each city (same inputs and annual rules as step 10), writing small tables to
data/v4/analysis/v7/:

  v7_class.csv       city x 2016-2025 mode class: mapped km2, km2 with a valid 2016-2025 mean, share of pixel-years
                     predicted, signed and positive totals of NEP under four level choices
                       NEP_ml   unconstrained model
                       NEP_c    class-specific interquartile constraint (main, as step 10)
                       NEP_com  one common vegetation range for every vegetated class (pooled FLUXNET site-mean NEP/GPP)
                       NEP_med  class median ratio
                     and ET, ET_c totals (item 1, 4, 7)
  v7_transition.csv  city x (p1 mode -> p2 mode): mapped km2; km2 valid in both periods; sum of dNEP (p2 - p1 mean of
                     NEP_ml; identical for every level choice); sum of the 2016-2020 NEP slope (pre-trend); the same for
                     persistent transitions (label = from in >= 4 of 5 p1 years and = to in >= 4 of 5 p2 years) (item 5, 7)
  v7_treewater.csv   city: tree-pixel (mode class trees) mean ET, ET_c, IMERG P and ERA5-Land P of the pixels' cells,
                     number of years in which tree ET exceeds IMERG / ERA5 P (item 3)

usage: python 16_v7_pixel_checks.py [n_workers] [--strict]   (--strict: same tables plus strict-transition sums, written to analysis/v7s/)      (resumable: skips cities already in v7/status.csv)
"""
import importlib.util, sys, time, traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np, pandas as pd, geopandas as gpd, rasterio

CODE = Path(__file__).parent
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
OUT = D_V4 / "analysis" / ("v7s" if "--strict" in sys.argv else "v7"); OUT.mkdir(parents=True, exist_ok=True)
YEARS = list(range(2016, 2026))
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], np.float32)
VEG = [1, 2, 3, 4, 5]                    # trees, grass, flooded, crops, shrub
NODATA = -32768


def load(name):
    spec = importlib.util.spec_from_file_location("s10", CODE / name)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def common_prior():
    mon = pd.read_parquet(D_V4 / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
    d = pd.DataFrame({"id": mon.index.get_level_values("ID").astype(str), "IGBP": mon.IGBP.values,
                      "nep": -mon.NEE.values, "gpp": mon.GPP_NT.values}).dropna()
    s = d.groupby("id").agg(IGBP=("IGBP", "first"), n=("nep", "size"), nep=("nep", "mean"), gpp=("gpp", "mean"))
    s = s[(s.n >= 12) & (s.gpp > 0.3) & ~s.IGBP.isin([13, 15, 16, 17])]
    r = s.nep / s.gpp
    return float(r.quantile(.25)), float(r.median()), float(r.quantile(.75)), int(len(r))


def city(cid, kg):
    s10 = load("10_city_summary.py")
    annual, mode_label, PRIOR, PIX_M, DW = s10.annual, s10.mode_label, s10.PRIOR, s10.PIX_M, s10.DW
    q25c, _, q75c, _ = common_prior()
    kg = kg if kg in list("ABCDE") else "C"
    fl = [H_ROOT / "flux" / cid / f"{cid}_{y}_flux.tif" for y in YEARS]
    with rasterio.open(fl[0]) as s:
        H, W = s.height, s.width; tr = s.transform
    lat = tr.f + (np.arange(H) + .5) * tr.e
    area = np.broadcast_to((PIX_M ** 2 * np.cos(np.radians(lat)))[:, None], (H, W)).astype(np.float32)
    Y = len(YEARS)
    gpp = np.full((Y, H, W), np.nan, np.float32); nep = gpp.copy(); et = gpp.copy(); etc = gpp.copy()
    lab = np.full((Y, H, W), NODATA, np.int16)
    g_row0 = int(round((90 - tr.f) * 3600)); g_col0 = int(round((tr.c + 180) * 3600))
    r05 = (g_row0 + np.arange(H)) // 180; c05 = (g_col0 + np.arange(W)) // 180
    im = pd.read_parquet(D_V4 / "met_imerg" / f"{cid}.parquet")
    p_im = im.groupby(["year", "row05", "col05"]).P_mm.sum()
    me = pd.read_parquet(D_V4 / "met" / f"{cid}.parquet")
    me["P_mm"] = me.precipitation_mm_day * me.month.map(lambda m: DAYS[m - 1])
    p_er = me.groupby(["year", "row05", "col05"]).P_mm.sum()
    pim = np.full((Y, H, W), np.nan, np.float32); per = pim.copy()
    for i, y in enumerate(YEARS):
        with rasterio.open(fl[i]) as s:
            gpp[i] = annual(s.read(list(range(1, 13))))[0]
            nep[i] = -annual(s.read(list(range(25, 37))))[0]
        etf = H_ROOT / "et" / cid / f"{cid}_{y}_et.tif"
        if etf.exists():
            with rasterio.open(etf) as s:
                et[i] = annual(s.read(list(range(1, 13))))[0]
        with rasterio.open(H_ROOT / "hls" / cid / f"{cid}_{y}.tif") as s:
            lab[i] = s.read(13)
            ev = s.read(list(range(1, 13))).astype(np.float32); ev[ev == NODATA] = np.nan
        with np.errstate(all="ignore"):
            fv = np.clip((np.nanmax(ev, 0) / 1e4 - s10.EVI_SOIL) / (s10.EVI_VEG - s10.EVI_SOIL), 0, 1)
        fv[~np.isfinite(fv)] = 0
        pim[i] = p_im.loc[y].unstack().reindex(index=r05, columns=c05).to_numpy(np.float32)
        if y in p_er.index.get_level_values(0):
            per[i] = p_er.loc[y].unstack().reindex(index=r05, columns=c05).to_numpy(np.float32)
        etc[i] = np.where(np.isfinite(pim[i]), (1 - fv) * np.minimum(et[i], pim[i]) + fv * et[i], et[i])
        del ev, fv
    with np.errstate(all="ignore"):
        g_mean = np.nanmean(gpp, 0); n_mean = np.nanmean(nep, 0)
        e_mean = np.nanmean(et, 0); ec_mean = np.nanmean(etc, 0)
    mode_all = mode_label(lab)
    lo, med, hi = (np.full((H, W), np.nan, np.float32) for _ in range(3))
    for k, name in DW.items():
        key = f"trees_{kg}" if name == "trees" else name
        if key in PRIOR:
            sel = mode_all == k
            lo[sel], med[sel], hi[sel] = PRIOR[key]
    veg = np.isin(mode_all, VEG)
    with np.errstate(all="ignore"):
        lev = {"NEP_ml": n_mean,
               "NEP_c": np.where(np.isfinite(lo), np.clip(n_mean, lo * g_mean, hi * g_mean), n_mean),
               "NEP_com": np.where(veg, np.clip(n_mean, q25c * g_mean, q75c * g_mean), n_mean),
               "NEP_med": np.where(np.isfinite(med), med * g_mean, n_mean)}
    # ---- class table
    rows = []
    npred = np.isfinite(nep).sum(0)
    for k in np.unique(mode_all[mode_all != NODATA]):
        sel = mode_all == k; a = area[sel]; v = np.isfinite(n_mean[sel])
        r = {"city_id": cid, "KG": kg, "cls": DW[int(k)], "km2": a.sum() / 1e6, "km2_valid": a[v].sum() / 1e6,
             "pixyear_pred_frac": npred[sel].sum() / (sel.sum() * Y)}
        for nm, x in list(lev.items()) + [("ET", e_mean), ("ET_c", ec_mean)]:
            xs = x[sel]; f = np.isfinite(xs)
            r[f"{nm}_tot"] = float((xs[f] * a[f]).sum() / 1e9)            # Gg C (or 1e6 m3)
            r[f"{nm}_pos"] = float((np.maximum(xs[f], 0) * a[f]).sum() / 1e9)
        rows.append(r)
    # ---- transitions
    m1, m2 = mode_label(lab[:5]), mode_label(lab[5:])
    with np.errstate(all="ignore"):
        d = np.nanmean(nep[5:], 0) - np.nanmean(nep[:5], 0)
        t = np.arange(5, dtype=np.float32) - 2
        ok5 = np.isfinite(nep[:5]).sum(0) >= 4
        x = np.where(np.isfinite(nep[:5]), nep[:5], 0); w = np.isfinite(nep[:5])
        tm = (w * t[:, None, None]).sum(0) / w.sum(0)
        slope = ((w * (t[:, None, None] - tm) * x).sum(0) / (w * (t[:, None, None] - tm) ** 2).sum(0))
        slope[~ok5] = np.nan
    pers = ((lab[:5] == m1).sum(0) >= 4) & ((lab[5:] == m2).sum(0) >= 4)
    strict = ((lab[:5] == m1).sum(0) == 5) & ((lab[5:] == m2).sum(0) == 5)   # label fixed in every year of both periods
    trows = []
    key = np.where((m1 != NODATA) & (m2 != NODATA), m1.astype(np.int64) * 9 + m2, -1)
    for kk in np.unique(key[key >= 0]):
        sel = key == kk; a = area[sel]; dv = d[sel]; f = np.isfinite(dv); sv = slope[sel]; fs = np.isfinite(sv) & f
        ps = pers[sel] & f
        trows.append({"city_id": cid, "KG": kg, "from": DW[int(kk // 9)], "to": DW[int(kk % 9)],
                      "km2": a.sum() / 1e6, "km2_valid": a[f].sum() / 1e6, "n_valid": int(f.sum()),
                      "dNEP_sum": float(dv[f].sum()), "dNEP_wsum": float((dv[f] * a[f]).sum()),
                      "n_slope": int(fs.sum()), "slope_sum": float(sv[fs].sum()),
                      "n_pers": int(ps.sum()), "km2_pers": a[ps].sum() / 1e6, "dNEP_pers_sum": float(dv[ps].sum()),
                      **(lambda st: {"n_strict": int(st.sum()), "km2_strict": a[st].sum() / 1e6, "dNEP_strict_sum": float(dv[st].sum()),
                         "n_strict_slope": int((st & fs).sum()), "slope_strict_sum": float(sv[st & fs].sum())})(strict[sel] & f)})
    # ---- tree water
    sel = mode_all == 1
    wrow = {"city_id": cid, "KG": kg, "tree_km2": area[sel].sum() / 1e6}
    if sel.any():
        a = area[sel]
        for nm, x in [("ET", e_mean), ("ET_c", ec_mean), ("P_imerg", np.nanmean(pim, 0)), ("P_era5", np.nanmean(per, 0))]:
            xs = x[sel]; f = np.isfinite(xs); wrow[f"tree_{nm}"] = float(np.average(xs[f], weights=a[f])) if f.any() else np.nan
        for nm, P in [("imerg", pim), ("era5", per)]:
            ny = 0
            for i in range(Y):
                e_i, p_i = et[i][sel], P[i][sel]; f = np.isfinite(e_i) & np.isfinite(p_i)
                if f.any() and np.average(e_i[f], weights=a[f]) > np.average(p_i[f], weights=a[f]):
                    ny += 1
            wrow[f"years_ET_gt_P_{nm}"] = ny
        allv = mode_all != NODATA
        for nm, x in [("ET", e_mean), ("ET_c", ec_mean), ("P_imerg", np.nanmean(pim, 0)), ("P_era5", np.nanmean(per, 0))]:
            xs = x[allv]; f = np.isfinite(xs); wrow[f"city_{nm}"] = float(np.average(xs[f], weights=area[allv][f]))
    return rows, trows, [wrow]


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    nw = int(args[0]) if args else 8
    cities = gpd.read_file(D_V4 / "cities_254.gpkg")
    stf = OUT / "status.csv"
    done = set(pd.read_csv(stf).query("status == 'ok'").city_id) if stf.exists() else set()
    todo = [(r.city_id, r.KG) for r in cities.itertuples() if r.city_id not in done]
    print("common prior q25/median/q75/n:", common_prior(), "| to do:", len(todo), flush=True)
    names = ["v7_class", "v7_transition", "v7_treewater"]
    with ProcessPoolExecutor(nw) as ex:
        fut = {ex.submit(city, c, k): c for c, k in todo}
        for i, f in enumerate(as_completed(fut), 1):
            cid = fut[f]
            try:
                tabs = f.result(); status = "ok"
                for n, rows in zip(names, tabs):
                    p = OUT / f"{n}.csv"
                    pd.DataFrame(rows).to_csv(p, mode="a", header=not p.exists(), index=False)
            except Exception:                                    # noqa: BLE001
                status = "error: " + traceback.format_exc().strip().splitlines()[-1][:200]
            pd.DataFrame([{"city_id": cid, "status": status}]).to_csv(stf, mode="a", header=not stf.exists(), index=False)
            print(f"[{i}/{len(todo)}] {cid}: {status}", flush=True)


if __name__ == "__main__":
    main()
