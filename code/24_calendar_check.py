"""v9 step 24: does the calendar used for annualisation matter?

The pipeline (10_city_summary.annual) turns 12 monthly mean daily rates f_m into an annual total
    F = 365 * sum_m(f_m d_m) / sum_m(d_m)   over valid months (>= 9),
with a fixed common-year calendar d = (31, 28, 31, ...): February has 28 days in every year, also 2016, 2020 and 2024,
and every year is expressed per 365 days. This script recomputes, for all 254 cities, the 2016-2025 pixel means and the
city aggregates under three calendars:
    fixed   : d_m of a common year, x 365 (as implemented)
    actual  : actual d_m of each year (February 29 in leap years), x 365 (mean daily rate per 365-day year)
    total   : actual d_m, x 366 in leap years (actual calendar-year totals)
and the constrained NEP_c (class-range clip of the 2016-2025 mean, priors as in step 10).
Output: data/v4/analysis/v9/calendar_city.csv (one row per city x calendar), calendar_summary.txt
"""
import importlib.util, sys, calendar
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, rasterio

CODE = Path(__file__).parent
H = Path(r"H:\publications\urban_sust\data_v4"); D = Path(r"D:\publications\urban_sust\data\v4")
OUT = D / "analysis" / "v9"; OUT.mkdir(parents=True, exist_ok=True)
YEARS = list(range(2016, 2026)); NODATA = -32768
FIXED = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], np.float32)
CALS = {"fixed": lambda y: (FIXED, 365.0),
        "actual": lambda y: (np.array([calendar.monthrange(y, m)[1] for m in range(1, 13)], np.float32), 365.0),
        "total": lambda y: (np.array([calendar.monthrange(y, m)[1] for m in range(1, 13)], np.float32),
                            366.0 if calendar.isleap(y) else 365.0)}
_s10 = None


def s10():
    global _s10
    if _s10 is None:
        spec = importlib.util.spec_from_file_location("s10", CODE / "10_city_summary.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); _s10 = m
    return _s10


def annual(bands, days, ny, scale=1e-3):
    v = bands != NODATA
    x = np.where(v, bands, 0).astype(np.float32) * scale
    with np.errstate(all="ignore"):
        a = (x * days[:, None, None]).sum(0) / (v * days[:, None, None]).sum(0) * ny
    a[v.sum(0) < 9] = np.nan
    return a


def city(cid, kg):
    m = s10()
    fl = [H / "flux" / cid / f"{cid}_{y}_flux.tif" for y in YEARS]
    with rasterio.open(fl[0]) as s:
        Hh, W = s.height, s.width; tr = s.transform
    lat = tr.f + (np.arange(Hh) + .5) * tr.e
    area = np.broadcast_to((m.PIX_M ** 2 * np.cos(np.radians(lat)))[:, None], (Hh, W)).astype(np.float32)
    raw = {"GPP": [], "NEE": [], "ET": []}; lab = []
    for i, y in enumerate(YEARS):
        with rasterio.open(fl[i]) as s:
            raw["GPP"].append(s.read(list(range(1, 13)))); raw["NEE"].append(s.read(list(range(25, 37))))
        etf = H / "et" / cid / f"{cid}_{y}_et.tif"
        with rasterio.open(etf) as s:
            raw["ET"].append(s.read(list(range(1, 13))))
        with rasterio.open(H / "hls" / cid / f"{cid}_{y}.tif") as s:
            lab.append(s.read(13))
    lab = np.stack(lab); mode = m.mode_label(lab); mapped = mode != NODATA
    kg = kg if kg in list("ABCDE") else "C"
    lo, hi = np.full((Hh, W), np.nan, np.float32), np.full((Hh, W), np.nan, np.float32)
    for k, name in m.DW.items():
        key = f"trees_{kg}" if name == "trees" else name
        if key in m.PRIOR:
            sel = mode == k; lo[sel], hi[sel] = m.PRIOR[key][0], m.PRIOR[key][2]
    tree = mode == 1
    rows, keep = [], {}
    for cal, fn in CALS.items():
        mean = {}
        for v in raw:
            st = np.stack([annual(raw[v][i], *fn(y)) for i, y in enumerate(YEARS)])
            with np.errstate(all="ignore"):
                mean[v] = np.nanmean(st, 0)
        g, nml, et = mean["GPP"], -mean["NEE"], mean["ET"]
        with np.errstate(all="ignore"):
            nc = np.where(np.isfinite(lo), np.clip(nml, lo * g, hi * g), nml)
        keep[cal] = nc
        r = {"city_id": cid, "calendar": cal, "mapped_km2": area[mapped].sum() / 1e6}
        for name, x in [("GPP", g), ("NEP_ml", nml), ("NEP_c", nc), ("ET", et)]:
            f = mapped & np.isfinite(x)
            r[f"{name}_tot"] = float((x[f] * area[f]).sum() / 1e9)      # Gg C yr-1 (ET: 1e6 m3 yr-1)
        f = mapped & np.isfinite(nc); pos = np.maximum(nc, 0)
        r["pos_tot"] = float((pos[f] * area[f]).sum() / 1e9)
        r["pos_tree"] = float((pos[f & tree] * area[f & tree]).sum() / 1e9)
        r["tree_share_area"] = float(area[tree].sum() / area[mapped].sum())
        r["ratio"] = (r["pos_tree"] / r["pos_tot"]) / r["tree_share_area"] if r["pos_tot"] > 0 and r["tree_share_area"] > 0 else np.nan
        rows.append(r)
    f = mapped & np.isfinite(keep["fixed"]) & (np.abs(keep["fixed"]) > 50)
    for cal in ["actual", "total"]:
        d = (keep[cal][f] - keep["fixed"][f]) / np.abs(keep["fixed"][f])
        rows[list(CALS).index(cal)]["pix_NEPc_reldiff_p50"] = float(np.median(d)) if d.size else np.nan
        rows[list(CALS).index(cal)]["pix_NEPc_absreldiff_max"] = float(np.abs(d).max()) if d.size else np.nan
    print(cid, flush=True)
    return rows


if __name__ == "__main__":
    c = pd.read_csv(D / "cities_254.csv")
    todo = list(zip(c.city_id, c.KG))
    if len(sys.argv) > 1:
        todo = todo[:int(sys.argv[1])]
    out = []
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 16) as ex:
        for rows in ex.map(city, *zip(*todo)):
            out += rows
    df = pd.DataFrame(out)
    df.to_csv(OUT / "calendar_city.csv", index=False)
    L = []
    w = df.pivot(index="city_id", columns="calendar")
    for cal in ["actual", "total"]:
        L.append(f"== {cal} vs fixed calendar ({len(w)} cities)")
        for v in ["GPP_tot", "NEP_ml_tot", "NEP_c_tot", "ET_tot", "ratio"]:
            d = (w[v][cal] - w[v]["fixed"]) / w[v]["fixed"].abs()
            L.append(f"  {v:11s}: city rel. diff median {100 * d.median():+.3f}%, range {100 * d.min():+.3f}% to {100 * d.max():+.3f}%")
        for v in ["GPP_tot", "NEP_c_tot", "ET_tot"]:
            L.append(f"  pooled {v}: fixed {w[v]['fixed'].sum() / 1e3:.3f}, {cal} {w[v][cal].sum() / 1e3:.3f} "
                     f"({100 * (w[v][cal].sum() / w[v]['fixed'].sum() - 1):+.3f}%)")
        pr = lambda s: (s.pos_tree.sum() / s.pos_tot.sum()) / ((s.tree_share_area * s.mapped_km2).sum() / s.mapped_km2.sum())
        rr = w["ratio"][cal]
        L.append(f"  tree ratio: median {rr.median():.3f} (fixed {w['ratio']['fixed'].median():.3f}), cities > 1: {(rr > 1).sum()} "
                 f"(fixed {(w['ratio']['fixed'] > 1).sum()}); net-source cities {(w['NEP_c_tot'][cal] < 0).sum()} "
                 f"(fixed {(w['NEP_c_tot']['fixed'] < 0).sum()})")
        L.append(f"  pixel NEP_c (|NEP_c| > 50): median rel. diff {100 * w['pix_NEPc_reldiff_p50'][cal].median():+.3f}%, "
                 f"max |rel. diff| over all cities {100 * w['pix_NEPc_absreldiff_max'][cal].max():.3f}%")
    (OUT / "calendar_summary.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
