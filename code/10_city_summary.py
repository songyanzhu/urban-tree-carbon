r"""v4 step 10: city summaries from the 30 m monthly fluxes (09) and ET (09b), with the ForC knowledge prior.

Per pixel and year: annual GPP, Reco, NEP_ml (= -NEE, direct model), ET (when 09b output exists), in g C m-2 yr-1 / mm yr-1
= sum over months of (monthly mean daily flux x days); a year counts only with >= 9 valid months (missing months are
filled with the mean of the valid ones). Dynamic World label of that year comes from the HLS pull (band 13).

Knowledge-constrained NEP (user 2026-12-05: constrain every class, as a constraint only):
  the ML keeps its seasonal / interannual dynamics; only its 2016-2025 mean level per pixel is constrained:
      NEP_c   = clip(mean NEP_ml, q25 * mean GPP, q75 * mean GPP) + [NEP_ml - mean NEP_ml]     (main)
      NEP_med = r_median * mean GPP + [NEP_ml - mean NEP_ml]                                    (sensitivity)
  with the NEP/GPP range of the pixel's 2016-2025 mode Dynamic World class:
      trees           ForC forest plots by Koppen group (B uses C, E uses D)          (independent of the towers)
      grass           FLUXNET grassland towers (IGBP 10) site means      } towers of the training set, but the
      crops           cropland towers (12)                               } class-level ratio, which the ML does
      shrub           shrubland towers (6, 7)                            } not reproduce (across-site R2 ~0)
      flooded veg     wetland towers (11)
  NEP_ml (unconstrained) is kept as the upper bound (tropical cities in particular).
ET water-supply constraint (ET_c, main; ET = model, upper bound). The LE model has no hyper-arid training sites
  (driest tower P ~160 mm/yr) and stays at ~300-450 mm/yr over desert built/bare pixels. Per pixel and year, the
  non-vegetated fraction can evaporate at most the rain, the vegetated fraction may be irrigated:
      ET_c = (1 - fv) * min(ET, P) + fv * ET,   fv = clip((EVI2_max - 0.1) / (0.5 - 0.1), 0, 1)
  P = annual GPM IMERG V07 precipitation of the 0.05 deg cell (04c; ERA5-Land P is far too low on tropical coasts), EVI2_max = annual max of the monthly HLS EVI2 (soil 0.1, full
  canopy 0.5). Wherever ET <= P (humid cities) ET_c = ET.
  Built, bare, water, snow pixels are NOT constrained (vegetation classes only; the ecosystem NEP/GPP range does not
  apply to impervious-dominated pixels, where a biogenic net source is plausible) -> NEP_c = NEP_med = NEP_ml there.

Outputs (small, on D: data/v4/analysis/):
  city_class_year.csv    city x year x DW class: pixels, km2, mean and total of GPP/Reco/NEP_ml/NEP_c/NEP_med/ET,
                         positive-NEP totals, valid-month fraction
  city_class_period.csv  same on per-pixel period means (all 2016-2025, p1 2016-2020, p2 2021-2025), class = period mode
  city_transition.csv    p1-mode -> p2-mode class pairs: km2 and mean change p2 - p1 of NEP_ml/NEP_c/NEP_med/GPP/ET
  city_zone_class.csv    centre (inner 30 % of radial distance from the UCDB centroid) vs periphery, by class, all years
  city_year_met.csv      pixel-weighted city mean P, T, VPD, SW for each year (from the 0.05 deg drivers)
and one compact raster per city on H (data_v4/summary/<city>_summary.tif, int16, 30 m):
  NEP_ml_all, NEP_c_all, NEP_ml_p1, NEP_ml_p2, GPP_all, ET_all (g C m-2 yr-1 / mm yr-1), DW_mode_p1, DW_mode_p2
Resumable per city (status in analysis/summary_status.csv). usage: python 10_city_summary.py [CITY_ID ...]
"""
import os, sys, time, traceback
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio

H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
OUT = D_V4 / "analysis"; OUT.mkdir(exist_ok=True)
RAS = H_ROOT / "summary"; RAS.mkdir(exist_ok=True)
YEARS = list(range(2016, 2026)); P1, P2 = YEARS[:5], YEARS[5:]
NODATA = -32768
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], np.float32)
DW = {0: "water", 1: "trees", 2: "grass", 3: "flooded", 4: "crops", 5: "shrub", 6: "built", 7: "bare", 8: "snow"}
def priors():
    """(q25, median, q75) NEP/GPP per DW class (trees per Koppen group); also written to models/nep_gpp_prior.csv"""
    f = pd.read_csv(D_V4 / "models" / "forc_nep_gpp_ratio.csv").set_index("KG")
    pr = {f"trees_{k}": tuple(f.loc[v, ["q25", "median", "q75"]]) for k, v in
          {"A": "A", "B": "C", "C": "C", "D": "D", "E": "D"}.items()}
    mon = pd.read_parquet(D_V4 / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
    d = pd.DataFrame({"id": mon.index.get_level_values("ID").astype(str), "IGBP": mon.IGBP.values,
                      "nep": -mon.NEE.values, "gpp": mon.GPP_NT.values}).dropna()
    s = d.groupby("id").agg(IGBP=("IGBP", "first"), n=("nep", "size"), nep=("nep", "mean"), gpp=("gpp", "mean"))
    s = s[(s.n >= 12) & (s.gpp > 0.3)]; s["r"] = s.nep / s.gpp
    for cls, ig in {"grass": [10], "crops": [12], "shrub": [6, 7], "flooded": [11]}.items():
        r = s[s.IGBP.isin(ig)].r
        pr[cls] = (r.quantile(.25), r.median(), r.quantile(.75))
    pd.DataFrame(pr, index=["q25", "median", "q75"]).T.to_csv(D_V4 / "models" / "nep_gpp_prior.csv")
    return pr


PRIOR = priors()
PIX_M = 6371008.8 * np.pi / 180 / 3600                       # 1 arc-second in metres at the equator
VARS = ["GPP", "Reco", "NEP_ml", "NEP_c", "NEP_med", "ET", "ET_c"]
EVI_SOIL, EVI_VEG = 0.1, 0.5


def annual(bands, scale=1e-3):
    """bands (12, H, W) int16 monthly mean daily -> annual total (H, W) float32, NaN if < 9 valid months"""
    v = bands != NODATA
    x = np.where(v, bands, 0).astype(np.float32) * scale
    n = v.sum(0)
    with np.errstate(all="ignore"):
        tot = (x * DAYS[:, None, None]).sum(0)
        dsum = (v * DAYS[:, None, None]).sum(0)
        a = tot / dsum * 365
    a[n < 9] = np.nan
    return a, n


def mode_label(lab):
    """lab (Y, H, W) int16 -> per-pixel mode over years (ignoring NODATA)"""
    cnt = np.stack([(lab == k).sum(0) for k in range(9)])
    m = cnt.argmax(0).astype(np.int16)
    m[cnt.max(0) == 0] = NODATA
    return m


def agg(df_keys, vals, area, out_rows, extra):
    """aggregate arrays by integer key -> rows with pixel counts, km2, means and totals"""
    key = df_keys
    ok = key >= 0
    k = key[ok]
    a = area[ok]
    res = {"n": np.bincount(k), "km2": np.bincount(k, a) / 1e6}
    for name, v in vals.items():
        x = v[ok]; f = np.isfinite(x)
        res[f"{name}_n"] = np.bincount(k[f], minlength=len(res["n"]))
        res[f"{name}_tot_GgC"] = np.bincount(k[f], (x * a)[f], minlength=len(res["n"])) / 1e9    # g -> Gg (or 1e6 m3 for ET)
        res[f"{name}_pos_GgC"] = np.bincount(k[f], (np.maximum(x, 0) * a)[f], minlength=len(res["n"])) / 1e9
        with np.errstate(all="ignore"):
            res[f"{name}_mean"] = res[f"{name}_tot_GgC"] * 1e9 / np.bincount(k[f], a[f], minlength=len(res["n"]))
    for kk in np.nonzero(res["n"])[0]:
        out_rows.append({**extra(kk), **{c: v[kk] for c, v in res.items()}})


def city(cid, row):
    t0 = time.time()
    fl = [H_ROOT / "flux" / cid / f"{cid}_{y}_flux.tif" for y in YEARS]
    with rasterio.open(fl[0]) as s:
        H, W = s.height, s.width; tr = s.transform; prof = s.profile
    lat = tr.f + (np.arange(H) + .5) * tr.e
    area = np.broadcast_to((PIX_M ** 2 * np.cos(np.radians(lat)))[:, None], (H, W)).astype(np.float32)
    kg = row.KG if row.KG in list("ABCDE") else "C"
    Y = len(YEARS)
    stack = {v: np.full((Y, H, W), np.nan, np.float32) for v in ["GPP", "Reco", "NEP_ml", "ET"]}
    lab = np.full((Y, H, W), NODATA, np.int16)
    stack["ET_c"] = np.full((Y, H, W), np.nan, np.float32)
    # annual P of the 0.05 deg cell under each pixel
    met = pd.read_parquet(D_V4 / "met" / f"{cid}.parquet")
    g_row0 = int(round((90 - tr.f) * 3600)); g_col0 = int(round((tr.c + 180) * 3600))
    r05 = (g_row0 + np.arange(H)) // 180; c05 = (g_col0 + np.arange(W)) // 180
    im = pd.read_parquet(D_V4 / "met_imerg" / f"{cid}.parquet")
    pann = im.groupby(["year", "row05", "col05"]).P_mm.sum()
    nvalid = np.zeros((Y, H, W), np.int8)
    for i, y in enumerate(YEARS):
        with rasterio.open(fl[i]) as s:
            for j, v in enumerate(["GPP", "Reco", "NEP_ml"]):
                a, n = annual(s.read(list(range(j * 12 + 1, j * 12 + 13))))
                stack[v][i] = -a if v == "NEP_ml" else a
                if v == "GPP":
                    nvalid[i] = n
        etf = H_ROOT / "et" / cid / f"{cid}_{y}_et.tif"
        if etf.exists():
            with rasterio.open(etf) as s:
                stack["ET"][i] = annual(s.read(list(range(1, 13))))[0]
        with rasterio.open(H_ROOT / "hls" / cid / f"{cid}_{y}.tif") as s:
            lab[i] = s.read(13)
            ev = s.read(list(range(1, 13))).astype(np.float32); ev[ev == NODATA] = np.nan
        with np.errstate(all="ignore"):
            fv = np.clip((np.nanmax(ev, 0) / 1e4 - EVI_SOIL) / (EVI_VEG - EVI_SOIL), 0, 1)
        fv[~np.isfinite(fv)] = 0
        del ev
        p_pix = pann.loc[y].unstack().reindex(index=r05, columns=c05).to_numpy(np.float32)
        et = stack["ET"][i]
        stack["ET_c"][i] = np.where(np.isfinite(p_pix), (1 - fv) * np.minimum(et, p_pix) + fv * et, et)
        del fv, p_pix
    has_et = bool(np.isfinite(stack["ET"]).any())
    # knowledge constraint on the 2016-2025 mean level, by the pixel's mode class over 2016-2025
    with np.errstate(all="ignore"):
        g_mean = np.nanmean(stack["GPP"], 0); n_mean = np.nanmean(stack["NEP_ml"], 0)
    mode_all = mode_label(lab)
    lo, med, hi = (np.full((H, W), np.nan, np.float32) for _ in range(3))
    for k, name in DW.items():
        key = f"trees_{kg}" if name == "trees" else name
        if key in PRIOR:
            sel = mode_all == k
            lo[sel], med[sel], hi[sel] = PRIOR[key]
    anom = stack["NEP_ml"] - n_mean[None]
    with np.errstate(all="ignore"):
        lev_c = np.where(np.isfinite(lo), np.clip(n_mean, lo * g_mean, hi * g_mean), n_mean)
        lev_m = np.where(np.isfinite(med), med * g_mean, n_mean)
    stack["NEP_c"] = lev_c[None] + anom
    stack["NEP_med"] = lev_m[None] + anom
    del anom

    meta = dict(city_id=cid, KG=row.KG)
    # ---- per year x class
    ry = []
    for i, y in enumerate(YEARS):
        vals = {v: stack[v][i] for v in VARS}
        agg(np.where(lab[i] != NODATA, lab[i], -1).astype(np.int64), vals, area, ry,
            lambda k, y=y: {**meta, "year": y, "cls": DW[k]})
        # valid-month fraction per year (all classes)
    # ---- per period x class (pixel means, period mode label)
    rp, modes = [], {}
    for pname, yrs in [("all", YEARS), ("p1", P1), ("p2", P2)]:
        idx = [YEARS.index(y) for y in yrs]
        m = mode_label(lab[idx]); modes[pname] = m
        with np.errstate(all="ignore"):
            vals = {v: np.nanmean(stack[v][idx], 0) for v in VARS}
        agg(np.where(m != NODATA, m, -1).astype(np.int64), vals, area, rp, lambda k, p=pname: {**meta, "period": p, "cls": DW[k]})
    # ---- transitions p1 -> p2
    rt = []
    m1, m2 = modes["p1"], modes["p2"]
    with np.errstate(all="ignore"):
        dvals = {v: np.nanmean(stack[v][5:], 0) - np.nanmean(stack[v][:5], 0) for v in VARS}
    key = np.where((m1 != NODATA) & (m2 != NODATA), m1.astype(np.int64) * 9 + m2, -1)
    agg(key, dvals, area, rt, lambda k: {**meta, "from": DW[k // 9], "to": DW[k % 9]})
    # ---- centre / periphery (radial distance from UCDB centroid; inner 30 % = centre)
    rz = []
    cx, cy = row.geometry.centroid.x, row.geometry.centroid.y
    lon = tr.c + (np.arange(W) + .5) * tr.a
    dist = np.hypot((lon[None, :] - cx) * np.cos(np.radians(cy)), lat[:, None] - cy).astype(np.float32)
    inside = modes["all"] != NODATA
    thr = np.quantile(dist[inside], 0.3) if inside.any() else 0
    zone = np.where(dist <= thr, 0, 1)
    with np.errstate(all="ignore"):
        vals = {v: np.nanmean(stack[v], 0) for v in VARS}
    key = np.where(inside, zone * 9 + modes["all"], -1).astype(np.int64)
    agg(key, vals, area, rz, lambda k: {**meta, "zone": ["centre", "periphery"][k // 9], "cls": DW[k % 9]})
    # ---- compact raster
    def q(x):
        return np.where(np.isfinite(x), np.clip(np.round(x), -32767, 32767), NODATA).astype(np.int16)
    with np.errstate(all="ignore"):
        bands = [q(vals["NEP_ml"]), q(vals["NEP_c"]), q(np.nanmean(stack["NEP_ml"][:5], 0)),
                 q(np.nanmean(stack["NEP_ml"][5:], 0)), q(vals["GPP"]), q(vals["ET"]), m1, m2, q(vals["ET_c"])]
    names = ["NEP_ml_all", "NEP_c_all", "NEP_ml_p1", "NEP_ml_p2", "GPP_all", "ET_all", "DW_mode_p1", "DW_mode_p2", "ET_c_all"]
    prof.update(count=len(bands))
    tmp = RAS / f"{cid}_summary.tif.part"
    with rasterio.open(tmp, "w", **prof) as d:
        d.write(np.stack(bands)); d.descriptions = tuple(names)
        d.update_tags(units="g C m-2 yr-1 (NEP, GPP), mm yr-1 (ET)", prior=str({k: [round(x, 3) for x in v] for k, v in PRIOR.items()}), KG=str(row.KG))
    os.replace(tmp, RAS / f"{cid}_summary.tif")
    # ---- met (pixel-weighted cell means)
    rr, cc = np.nonzero(inside)
    w = pd.DataFrame({"row05": r05[rr], "col05": c05[cc], "a": area[rr, cc]}).groupby(["row05", "col05"]).a.sum()
    mt = met.set_index(["row05", "col05"]).join(w, how="inner")
    mt["P_mm"] = mt.precipitation_mm_day * mt.month.map(lambda m: DAYS[m - 1])
    rm = []
    for y, g in mt.groupby("year"):
        ww = g.groupby(level=[0, 1]).a.first()
        ann = g.groupby(level=[0, 1]).agg(P=("P_mm", "sum"), T=("temperature_2m_C", "mean"), VPD=("VPD_hPa", "mean"),
                                          SW=("shortwave_radiation_W_m2", "mean"))
        pim = pann.loc[int(y)].reindex(ann.index)
        rm.append({**meta, "year": int(y), **{c: float(np.average(ann[c], weights=ww.reindex(ann.index))) for c in ann},
                   "P_imerg": float(np.average(pim, weights=ww.reindex(ann.index)))})
    return ry, rp, rt, rz, rm, has_et, time.time() - t0


def main():
    cities = gpd.read_file(D_V4 / "cities_254.gpkg").set_index("city_id", drop=False)
    ids = sys.argv[1:] or cities.index.tolist()
    stf = OUT / "summary_status.csv"
    done = set(pd.read_csv(stf).query("status == 'ok'").city_id) if stf.exists() else set()
    files = ["city_class_year", "city_class_period", "city_transition", "city_zone_class", "city_year_met"]
    for i, cid in enumerate(ids, 1):
        if cid in done:
            continue
        try:
            *tabs, has_et, sec = city(cid, cities.loc[cid])
            for name, rows in zip(files, tabs):
                f = OUT / f"{name}.csv"
                if f.exists():                                  # drop an older partial entry of this city
                    old = pd.read_csv(f); old = old[old.city_id != cid]
                    pd.concat([old, pd.DataFrame(rows)]).to_csv(f, index=False)
                else:
                    pd.DataFrame(rows).to_csv(f, index=False)
            status = "ok" if has_et else "ok_noET"
        except Exception:                                         # noqa: BLE001
            status, sec, has_et = "error: " + traceback.format_exc().strip().splitlines()[-1][:200], 0, False
        pd.DataFrame([{"city_id": cid, "status": status, "seconds": round(sec)}]).to_csv(
            stf, mode="a", header=not stf.exists(), index=False)
        print(f"[{i}/{len(ids)}] {cid}: {status} {sec:.0f}s", flush=True)


if __name__ == "__main__":
    main()
