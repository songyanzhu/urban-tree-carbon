r"""v4 step 11b: validate the 30 m monthly maps against urban eddy-covariance towers.

Observed monthly values from half-hourly data (none of these urban files is gap-filled):
  quality: QC flag <= 1 where given, |NEE| < 50 umol m-2 s-1, LE in [-100, 800] W m-2
  monthly mean = mean of the mean diurnal cycle (48 half-hour slots, >= 3 values per slot, >= 40 slots, missing slots
  interpolated circularly), so day/night gaps do not bias the month. NEE umol m-2 s-1 -> g C m-2 d-1 x 1.0377;
  LE W m-2 -> ET mm d-1 x 0.035265.  Muenster DEHsb/DEStr: daily gap-filled sums, monthly mean if >= 20 days.
Model: mean of the 30 m monthly NEE / GPP / Reco / ET over predicted pixels within radius R of the tower (R = 250, 500,
1000 m; 500 m is the main one), plus the Dynamic World composition of that circle.
Tower groups: 'vegetated' (turfgrass, cropland) vs 'urban' (mixed urban / city-centre towers, whose NEE includes
fossil-fuel and human CO2 that the biogenic model does not simulate: there only ET and the seasonal NEE shape are
comparable).
Writes data/v4/analysis/tower_monthly.csv, tower_metrics.csv.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio

sys.path.insert(0, r"D:\workspace\UFLUX\0_Data\Urban EC HH")
import urban_ec                                                   # noqa: E402  (read-only loader)
import importlib.util                                             # noqa: E402
_sp = importlib.util.spec_from_file_location("s10", Path(__file__).parent / "10_city_summary.py")
S10 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(S10)   # annual(), mode_label(), PRIOR

D_V4 = Path(r"D:\publications\urban_sust\data\v4")
T_ROOT = Path(r"H:\publications\urban_sust\data_v4\towers")
OUT = D_V4 / "analysis"; OUT.mkdir(exist_ok=True)
EC = Path(r"D:\publications\urban_sust\data\0_EC_data")
NODATA = -32768
C_FAC, ET_FAC = 12.011e-6 * 86400, 86400 / 2.45e6
GROUP = {"US-INA": "vegetated", "US-INB": "vegetated", "US-IND": "vegetated", "US-INE": "vegetated",
         "US-INI": "vegetated", "US-INJ": "vegetated", "US-INN": "vegetated", "US-INP": "vegetated",
         "DEStr": "vegetated"}                                   # everything else: urban
COVER = {"US-INA": "turfgrass", "US-INB": "turfgrass", "US-IND": "cropland", "US-INE": "cropland", "US-INI": "cropland",
         "US-INJ": "cropland", "US-INN": "cropland", "US-INP": "cropland", "US-INC": "mixed urban", "US-ING": "mixed urban"}


def diel_monthly(s):
    s = s.dropna()
    if s.empty:
        return pd.Series(dtype=float)
    d = pd.DataFrame({"v": s.values, "m": s.index.to_period("M"), "slot": s.index.hour * 2 + s.index.minute // 30})
    g = d.groupby(["m", "slot"]).v.agg(["mean", "size"])
    g = g[g["size"] >= 3]["mean"].unstack("slot").reindex(columns=range(48))
    ok = g.notna().sum(1) >= 40
    g = g[ok]
    filled = pd.concat([g, g, g], axis=1).T.reset_index(drop=True).interpolate().T.iloc[:, 48:96]
    return filled.mean(1)


def obs_halfhourly(site):
    if site in ("DE-BeR",):
        f = pd.read_csv(EC / "0_ICOS-urbanecosystem_towers" / "ICOSETC_DE-BeR_FLUXES_L2.csv", na_values=[-9999])
        f.index = pd.to_datetime(f.TIMESTAMP_START.astype(str), format="%Y%m%d%H%M")
        # NEE columns are empty in this L2 release; FC (storage not added) with its SSITC flag is used instead
        return f.FC.where(f.FC_SSITC_TEST <= 1), f.LE.where(f.LE_SSITC_TEST <= 1)
    if site in ("US-MWS", "US-MWU"):
        v = "2-5" if site == "US-MWS" else "3-5"
        f = pd.read_csv(EC / "0_AmeriFlux_urban_towers" / f"AMF_{site}_BASE-BADM_{v}" / f"AMF_{site}_BASE_HH_{v}.csv",
                        comment="#", na_values=[-9999])
        f.index = pd.to_datetime(f.TIMESTAMP_START.astype(str), format="%Y%m%d%H%M")
        nee = f.FC.where(f.FC_SSITC_TEST <= 1); le = f.LE.where(f.LE_SSITC_TEST <= 1)
        return nee, le
    d = urban_ec.load_site(site)
    nee = d.NEE.where(d.NEE_QC <= 1) if "NEE_QC" in d else d.NEE
    return nee, d.get("LE")


def obs_monthly(site):
    if site in ("DEHsb", "DEStr"):
        d = pd.read_excel(Path("operator_supplied_tower_files") / f"{site}_daily_CO2_fluxes.xlsx")
        d.index = pd.to_datetime(d.date_yyyymmdd.astype(str))
        m = d.groupby(d.index.to_period("M")).agg(NEE=("NEE_f_sum_gC_m2_day", "mean"), GPP=("GPP_f_sum_gC_m2_day", "mean"),
                                                  Reco=("Reco_sum_gC_m2_day", "mean"), n=("NEE_f_sum_gC_m2_day", "count"))
        return m[m.n >= 20].drop(columns="n").assign(ET=np.nan)
    nee, le = obs_halfhourly(site)
    nee = nee.where(nee.abs() < 50)
    out = pd.DataFrame({"NEE": diel_monthly(nee) * C_FAC})
    if le is not None:
        out["ET"] = diel_monthly(le.where((le > -100) & (le < 800))) * ET_FAC
    return out


def model_monthly(cid, lat, lon, radius):
    rows = []
    for y in range(2016, 2026):
        f = T_ROOT / "flux" / cid / f"{cid}_{y}_flux.tif"
        e = T_ROOT / "et" / cid / f"{cid}_{y}_et.tif"
        h = T_ROOT / "hls" / cid / f"{cid}_{y}.tif"
        if not f.exists():
            continue
        with rasterio.open(f) as s:
            a = s.read(); tr = s.transform
        H, W = a.shape[1:]
        yy = tr.f + (np.arange(H) + .5) * tr.e; xx = tr.c + (np.arange(W) + .5) * tr.a
        dy = (yy[:, None] - lat) * 111195; dx = (xx[None, :] - lon) * 111195 * np.cos(np.radians(lat))
        circ = np.hypot(dx, dy) <= radius
        with rasterio.open(h) as s:
            lab = s.read(13)
        comp = {f"frac_{k}": float((lab[circ] == i).mean()) for i, k in
                enumerate(["water", "trees", "grass", "flooded", "crops", "shrub", "built", "bare", "snow"])}
        et = None
        if e.exists():
            with rasterio.open(e) as s:
                et = s.read(list(range(1, 13)))
        for m in range(12):
            r = {"month": pd.Period(f"{y}-{m + 1:02d}", "M"), **comp}
            for name, b in [("GPP", 0), ("Reco", 12), ("NEE", 24)]:
                v = a[b + m][circ]; v = v[v != NODATA]
                r[f"{name}_mod"] = v.mean() * 1e-3 if v.size else np.nan
                if name == "NEE":
                    r["pred_frac"] = v.size / circ.sum()
            if et is not None:
                v = et[m][circ]; v = v[v != NODATA]; r["ET_mod"] = v.mean() * 1e-3 if v.size else np.nan
            rows.append(r)
    return pd.DataFrame(rows).set_index("month")


def level_shift(cid, lat, lon, radius):
    """mean over the circle of the knowledge constraint's level change (NEP_c - NEP_ml, g C m-2 yr-1), exactly as
    10_city_summary.py applies it (2016-2025 pixel means, mode DW class, NEP/GPP q25-q75 range)"""
    kc = pd.read_parquet(D_V4 / "met_towers" / f"{cid}.parquet").KOPPEN_code.median()
    kg = "A" if kc <= 3 else "B" if kc <= 7 else "C" if kc <= 16 else "D" if kc <= 28 else "E"
    G, N, L = [], [], []
    for y in range(2016, 2026):
        with rasterio.open(T_ROOT / "flux" / cid / f"{cid}_{y}_flux.tif") as s:
            G.append(S10.annual(s.read(list(range(1, 13))))[0]); N.append(-S10.annual(s.read(list(range(25, 37))))[0])
            tr = s.transform
        with rasterio.open(T_ROOT / "hls" / cid / f"{cid}_{y}.tif") as s:
            L.append(s.read(13))
    with np.errstate(all="ignore"):
        g, n = np.nanmean(G, 0), np.nanmean(N, 0)
    mode = S10.mode_label(np.stack(L))
    lev = n.copy()
    for k, name in S10.DW.items():
        key = f"trees_{kg}" if name == "trees" else name
        if key in S10.PRIOR:
            q25, _, q75 = S10.PRIOR[key]; sel = mode == k
            lev[sel] = np.clip(n[sel], q25 * g[sel], q75 * g[sel])
    H, W = g.shape
    yy = tr.f + (np.arange(H) + .5) * tr.e; xx = tr.c + (np.arange(W) + .5) * tr.a
    circ = np.hypot((xx[None, :] - lon) * 111195 * np.cos(np.radians(lat)), (yy[:, None] - lat) * 111195) <= radius
    d = (lev - n)[circ]
    return float(np.nanmean(d)) if np.isfinite(d).any() else 0.0


def metrics(o, p):
    ok = np.isfinite(o) & np.isfinite(p); o, p = o[ok], p[ok]
    if ok.sum() < 3:
        return {"n": int(ok.sum())}
    return {"n": int(ok.sum()), "obs_mean": o.mean(), "mod_mean": p.mean(), "bias": (p - o).mean(),
            "rmse": np.sqrt(((p - o) ** 2).mean()), "r": np.corrcoef(o, p)[0, 1]}


def main():
    g = gpd.read_file(D_V4 / "towers.gpkg")
    allm, rows = [], []
    for t in g.itertuples():
        try:
            ob = obs_monthly(t.site)
        except Exception as ex:                                   # noqa: BLE001
            print(t.site, "obs failed:", ex); continue
        for R in (250, 500, 1000):
            md = model_monthly(t.city_id, t.latitude, t.longitude, R)
            j = ob.join(md, how="inner")
            j = j.assign(site=t.site, radius=R, group=GROUP.get(t.site, "urban"), cover=COVER.get(t.site, "urban"))
            j["NEE_c_mod"] = j.NEE_mod - level_shift(t.city_id, t.latitude, t.longitude, R) / 365   # NEE = -NEP
            j["NEE_c"] = j.NEE
            allm.append(j.reset_index())
            for v in ["NEE", "NEE_c", "GPP", "Reco", "ET"]:
                if v in j and f"{v}_mod" in j:
                    rows.append({"site": t.site, "radius": R, "group": GROUP.get(t.site, "urban"), "var": v,
                                 **metrics(j[v].to_numpy(float), j[f"{v}_mod"].to_numpy(float)),
                                 "frac_trees": j.frac_trees.mean(), "frac_built": j.frac_built.mean()})
        print(t.site, "months", len(ob), flush=True)
    M = pd.concat(allm, ignore_index=True); M.to_csv(OUT / "tower_monthly.csv", index=False)
    T = pd.DataFrame(rows)
    pooled = []
    for R in (250, 500, 1000):
        for grp in ["vegetated", "urban", "all"]:
            d = M[M.radius == R] if grp == "all" else M[(M.radius == R) & (M.group == grp)]
            for v in ["NEE", "NEE_c", "ET"]:
                if v in d and f"{v}_mod" in d:
                    pooled.append({"site": f"POOLED_{grp}", "radius": R, "group": grp, "var": v,
                                   **metrics(d[v].to_numpy(float), d[f"{v}_mod"].to_numpy(float))})
    T = pd.concat([T, pd.DataFrame(pooled)], ignore_index=True)
    T.to_csv(OUT / "tower_metrics.csv", index=False)
    pd.set_option("display.width", 220)
    print(T[T.radius == 500].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
