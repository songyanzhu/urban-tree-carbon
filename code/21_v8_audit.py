"""v8 step 21: end-to-end check of one pixel-year and one city, written independently of 10/16 (plain loops).

Pixel-year: city CITY, one tree pixel (2016-2025 mode class trees) with 12 valid months in YEAR and one with 9-11.
  monthly GPP / NEE (g C m-2 d-1, int16 x 1e-3 in the flux GeoTIFF) -> annual = 365 * sum(f_m d_m) / sum(d_m)
  -> 2016-2025 pixel mean -> NEP_c = clip(mean NEP_ml, q25 mean GPP, q75 mean GPP) (+ anomaly, which averages to 0)
  compared with 10_city_summary.annual() and the archived summary raster (NEP_c_all, rounded to 1 g C m-2 yr-1).
City: total NEP_c and NEP_ml from the summary raster x pixel area, mapped area (pixels with a mode label) and valid
  area (pixels with a finite 2016-2025 mean), compared with v7_class.csv, city_class_period.csv and results_city.csv.
Output: data/v4/analysis/v8/audit.txt
"""
import importlib.util
from pathlib import Path
import numpy as np, pandas as pd, rasterio

CODE = Path(__file__).parent
H = Path(r"H:\publications\urban_sust\data_v4"); D = Path(r"D:\publications\urban_sust\data\v4")
OUT = D / "analysis" / "v8"; OUT.mkdir(parents=True, exist_ok=True)
CITY, YEAR = "Madrid_Spain", 2020
YEARS = list(range(2016, 2026)); NODATA = -32768
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
spec = importlib.util.spec_from_file_location("s10", CODE / "10_city_summary.py")
s10 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s10)
L = []


def P(*a):
    L.append(" ".join(str(x) for x in a)); print(*a)


def annual_loop(vals):
    """vals: 12 raw int16 -> annual (or nan) by the stated formula"""
    num = den = n = 0
    for v, d in zip(vals, DAYS):
        if v != NODATA:
            num += v * 1e-3 * d; den += d; n += 1
    return (num / den * 365 if n >= 9 else np.nan), n


# ---------------- labels and mode
labs = []
for y in YEARS:
    with rasterio.open(H / "hls" / CITY / f"{CITY}_{y}.tif") as s:
        labs.append(s.read(13))
labs = np.stack(labs)
mode = s10.mode_label(labs)
with rasterio.open(H / "flux" / CITY / f"{CITY}_{YEAR}_flux.tif") as s:
    g = s.read(list(range(1, 13))); tr = s.transform
nv = (g != NODATA).sum(0)
rng = np.random.default_rng(1)
picks = {}
for tag, cond in [("12 valid months", nv == 12), ("9-11 valid months", (nv >= 9) & (nv < 12))]:
    rr, cc = np.nonzero((mode == 1) & cond)
    if len(rr):
        k = rng.integers(len(rr)); picks[tag] = (rr[k], cc[k])
kg = pd.read_csv(D / "cities_254.csv").set_index("city_id").loc[CITY, "KG"]
kg = kg if kg in list("ABCDE") else "C"
lo, me, hi = s10.PRIOR[f"trees_{kg}"]
with rasterio.open(H / "summary" / f"{CITY}_summary.tif") as s:
    summ = {n: s.read(i + 1) for i, n in enumerate(s.descriptions)}

P(f"== pixel-year check: {CITY}, Koppen group {kg}, tree prior q25/median/q75 = {lo:.3f}/{me:.3f}/{hi:.3f}")
for tag, (r, c) in picks.items():
    lat = tr.f + (r + .5) * tr.e; lon = tr.c + (c + .5) * tr.a
    P(f"\n-- pixel ({r}, {c}) lat {lat:.5f} lon {lon:.5f}, mode class trees, {tag} in {YEAR}")
    gpp_y, nep_y = {}, {}
    for y in YEARS:
        with rasterio.open(H / "flux" / CITY / f"{CITY}_{y}_flux.tif") as s:
            raw = s.read(window=((r, r + 1), (c, c + 1)))[:, 0, 0]
        ga, gn = annual_loop(raw[0:12]); na, nn = annual_loop(raw[24:36])
        gpp_y[y], nep_y[y] = ga, -na
        if y == YEAR:
            P("month  days  GPP(gC m-2 d-1)  NEE(gC m-2 d-1)")
            for m in range(12):
                P(f"{m + 1:5d} {DAYS[m]:5d} " + "  ".join(f"{(x * 1e-3 if x != NODATA else float('nan')):15.3f}"
                                                         for x in [raw[m], raw[24 + m]]))
            ref_g = s10.annual(raw[0:12, None, None].astype(np.int16))[0][0, 0]
            ref_n = -s10.annual(raw[24:36, None, None].astype(np.int16))[0][0, 0]
            P(f"annual {YEAR}: GPP {ga:.2f} (implementation {ref_g:.2f}), NEP_ml = -NEE {-na:.2f} (implementation {ref_n:.2f}), "
              f"valid months {gn}; formula 365 * sum(f_m d_m) / sum(d_m) over valid months")
    gm = np.nanmean(list(gpp_y.values())); nm = np.nanmean(list(nep_y.values()))
    nc = float(np.clip(nm, lo * gm, hi * gm))
    nyr = int(np.isfinite(list(nep_y.values())).sum())
    P(f"2016-2025 ({nyr} valid years): mean GPP {gm:.1f}, mean NEP_ml {nm:.1f}, range [{lo * gm:.1f}, {hi * gm:.1f}] "
      f"-> NEP_c {nc:.1f} g C m-2 yr-1")
    P(f"summary raster: NEP_ml_all {summ['NEP_ml_all'][r, c]}, NEP_c_all {summ['NEP_c_all'][r, c]}, GPP_all {summ['GPP_all'][r, c]} "
      f"(int16, rounded)")

# ---------------- city
lat = tr.f + (np.arange(labs.shape[1]) + .5) * tr.e
area = np.broadcast_to((s10.PIX_M ** 2 * np.cos(np.radians(lat)))[:, None], labs.shape[1:])
mapped = mode != NODATA
P(f"\n== city check: {CITY}")
P(f"mapped area (pixels with a 2016-2025 mode label): {area[mapped].sum() / 1e6:.2f} km2")
for v in ["NEP_ml_all", "NEP_c_all"]:
    x = summ[v].astype(float); f = mapped & (summ[v] != NODATA)
    tot = (x[f] * area[f]).sum() / 1e12
    P(f"{v}: valid area {area[f].sum() / 1e6:.2f} km2; total {tot:.5f} Tg C yr-1; "
      f"rate on mapped area {tot * 1e12 / area[mapped].sum():.1f}, on valid area {tot * 1e12 / area[f].sum():.1f} g C m-2 yr-1")
v7 = pd.read_csv(D / "analysis" / "v7" / "v7_class.csv").query("city_id == @CITY")
cp = pd.read_csv(D / "analysis" / "city_class_period.csv").query("city_id == @CITY and period == 'all'")
rc = pd.read_csv(D / "analysis" / "results_city.csv").set_index("city_id").loc[CITY]
P(f"v7_class.csv: mapped {v7.km2.sum():.2f} km2, valid {v7.km2_valid.sum():.2f} km2, NEP_ml {v7.NEP_ml_tot.sum() / 1e3:.5f}, "
  f"NEP_c {v7.NEP_c_tot.sum() / 1e3:.5f} Tg C yr-1")
P(f"city_class_period.csv: {cp.km2.sum():.2f} km2, NEP_c {cp.NEP_c_tot_GgC.sum() / 1e3:.5f} Tg C yr-1")
P(f"results_city.csv: {rc.km2:.2f} km2, NEP_c {rc.NEP_c_TgC:.5f} Tg C yr-1, {rc.NEP_c_gCm2:.1f} g C m-2 yr-1 (mapped-area rate)")
tr_ = v7[v7.cls == "trees"].iloc[0]
pos = v7.NEP_c_pos.sum()
P(f"trees: mapped {tr_.km2:.2f} km2 ({100 * tr_.km2 / v7.km2.sum():.2f}% of mapped; {100 * tr_.km2_valid / v7.km2_valid.sum():.2f}% of valid), "
  f"positive NEP_c {tr_.NEP_c_pos:.3f} Gg C of {pos:.3f} ({100 * tr_.NEP_c_pos / pos:.1f}%) -> ratio "
  f"{(tr_.NEP_c_pos / pos) / (tr_.km2 / v7.km2.sum()):.3f} (mapped-area denominator), "
  f"{(tr_.NEP_c_pos / pos) / (tr_.km2_valid / v7.km2_valid.sum()):.3f} (valid-area denominator)")
(OUT / "audit.txt").write_text("\n".join(L), encoding="utf-8")
