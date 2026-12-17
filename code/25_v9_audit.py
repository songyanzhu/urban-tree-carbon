"""v9 step 25: worked examples for the SI (extends step 21), written with plain loops.

1. The Madrid tree pixel of step 21 in 2020 under the implemented fixed calendar (February = 28 d, x 365) and under the
   actual 2020 calendar (February = 29 d; x 365 and x 366).
2. LE -> ET for the same pixel-year: the ET GeoTIFF stores the LE model output converted to mm d-1
   (ET = LE * 86400 / 2.45e6, int16 x 1e-3); the equivalent LE is shown, then annual ET, the IMERG annual rainfall of
   the 0.05 deg cell, the greenness fraction fv and the capped ET_c, compared with the implementation.
3. A tree pixel-year with missing months (9-11 valid; annual from the valid months only) and one with < 9 valid
   months (no annual value; the pixel's 2016-2025 mean uses the remaining years).
Output: data/v4/analysis/v9/audit_v9.txt
"""
import importlib.util, calendar
from pathlib import Path
import numpy as np, pandas as pd, rasterio

CODE = Path(__file__).parent
H = Path(r"H:\publications\urban_sust\data_v4"); D = Path(r"D:\publications\urban_sust\data\v4")
OUT = D / "analysis" / "v9"; OUT.mkdir(parents=True, exist_ok=True)
CITY, YEAR, PIX = "Madrid_Spain", 2020, (474, 1325)
YEARS = list(range(2016, 2026)); NODATA = -32768
FIXED = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
LE2ET = 86400 / 2.45e6
spec = importlib.util.spec_from_file_location("s10", CODE / "10_city_summary.py")
s10 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s10)
L = []


def P(*a):
    L.append(" ".join(str(x) for x in a)); print(*a)


def annual_loop(vals, days=FIXED, ny=365):
    num = den = n = 0
    for v, d in zip(vals, days):
        if v != NODATA:
            num += v * 1e-3 * d; den += d; n += 1
    return (num / den * ny if n >= 9 else np.nan), n


def px(path, r, c, bands):
    with rasterio.open(path) as s:
        return s.read(bands, window=((r, r + 1), (c, c + 1)))[:, 0, 0]


actual = [calendar.monthrange(YEAR, m)[1] for m in range(1, 13)]
r, c = PIX
fl = lambda y: H / "flux" / CITY / f"{CITY}_{y}_flux.tif"
etf = lambda y: H / "et" / CITY / f"{CITY}_{y}_et.tif"
with rasterio.open(fl(YEAR)) as s:
    tr = s.transform
raw = px(fl(YEAR), r, c, list(range(1, 37)))
P(f"== 1. calendar: {CITY} pixel {PIX}, {YEAR}")
for name, sl, sign in [("GPP", slice(0, 12), 1), ("NEP = -NEE", slice(24, 36), -1)]:
    a_f = sign * annual_loop(raw[sl])[0]
    a_a = sign * annual_loop(raw[sl], actual, 365)[0]
    a_t = sign * annual_loop(raw[sl], actual, 366)[0]
    P(f"{name}: fixed calendar (implemented) {a_f:.2f}; actual 2020 month lengths x 365 {a_a:.2f}; "
      f"actual x 366 (calendar-year total) {a_t:.2f} g C m-2 yr-1")

# ---------------- 2. LE -> ET
P(f"\n== 2. LE -> ET: same pixel, {YEAR}")
et = px(etf(YEAR), r, c, list(range(1, 13)))
with rasterio.open(H / "hls" / CITY / f"{CITY}_{YEAR}.tif") as s:
    ev = s.read(list(range(1, 13)), window=((r, r + 1), (c, c + 1)))[:, 0, 0]
im = pd.read_parquet(D / "met_imerg" / f"{CITY}.parquet")
g_row0 = int(round((90 - tr.f) * 3600)); g_col0 = int(round((tr.c + 180) * 3600))
r05, c05 = (g_row0 + r) // 180, (g_col0 + c) // 180
p_cell = im[(im.year == YEAR) & (im.row05 == r05) & (im.col05 == c05)].P_mm.sum()
P("month  days  ET(mm d-1, stored)  LE(W m-2) = ET / (86400 / 2.45e6)  EVI2(x1e-4)")
for m in range(12):
    e = et[m] * 1e-3 if et[m] != NODATA else float("nan")
    P(f"{m + 1:5d} {FIXED[m]:5d} {e:19.3f} {e / LE2ET:36.1f} {ev[m] if ev[m] != NODATA else 'NA':>12}")
et_y, n_y = annual_loop(et)
evmax = max(v for v in ev if v != NODATA) / 1e4
fv = min(max((evmax - s10.EVI_SOIL) / (s10.EVI_VEG - s10.EVI_SOIL), 0), 1)
etc = (1 - fv) * min(et_y, p_cell) + fv * et_y
ref_et = s10.annual(et[:, None, None].astype(np.int16))[0][0, 0]
P(f"annual ET {et_y:.1f} mm yr-1 (implementation {ref_et:.1f}); IMERG rainfall of 0.05 deg cell ({r05}, {c05}) {p_cell:.1f} mm; "
  f"EVI2max {evmax:.3f} -> fv {fv:.3f}; ET_c = (1 - fv) min(ET, P) + fv ET = {etc:.1f} mm yr-1")
ety = []; etcy = []
for y in YEARS:
    e_ = px(etf(y), r, c, list(range(1, 13))); a_ = annual_loop(e_)[0]
    with rasterio.open(H / "hls" / CITY / f"{CITY}_{y}.tif") as s:
        ev_ = s.read(list(range(1, 13)), window=((r, r + 1), (c, c + 1)))[:, 0, 0]
    evm = max([v for v in ev_ if v != NODATA], default=np.nan) / 1e4
    fv_ = min(max((evm - s10.EVI_SOIL) / (s10.EVI_VEG - s10.EVI_SOIL), 0), 1) if np.isfinite(evm) else 0
    p_ = im[(im.year == y) & (im.row05 == r05) & (im.col05 == c05)].P_mm.sum()
    ety.append(a_); etcy.append((1 - fv_) * min(a_, p_) + fv_ * a_)
with rasterio.open(H / "summary" / f"{CITY}_summary.tif") as s:
    summ = {n: s.read(i + 1, window=((r, r + 1), (c, c + 1)))[0, 0] for i, n in enumerate(s.descriptions)}
P(f"2016-2025 mean ET {np.nanmean(ety):.1f}, ET_c {np.nanmean(etcy):.1f} mm yr-1; summary raster ET_all {summ['ET_all']}, "
  f"ET_c_all {summ['ET_c_all']} (int16, rounded)")

# ---------------- 3. missing months
P(f"\n== 3. missing months: tree pixels of {CITY}")
labs = []
for y in YEARS:
    with rasterio.open(H / "hls" / CITY / f"{CITY}_{y}.tif") as s:
        labs.append(s.read(13))
mode = s10.mode_label(np.stack(labs))
rng = np.random.default_rng(3)
found = {}
for y in YEARS:
    with rasterio.open(fl(y)) as s:
        g = s.read(list(range(1, 13)))
    nv = (g != NODATA).sum(0)
    for tag, cond in [("9-11", (nv >= 9) & (nv < 12)), ("<9", (nv > 0) & (nv < 9))]:
        if tag not in found:
            rr, cc = np.nonzero((mode == 1) & cond)
            if len(rr):
                k = rng.integers(len(rr)); found[tag] = (y, rr[k], cc[k])
    if len(found) == 2:
        break
for tag, (y, rr_, cc_) in found.items():
    raw_ = px(fl(y), rr_, cc_, list(range(1, 37)))
    P(f"\n-- pixel ({rr_}, {cc_}), {y}: {tag} valid months")
    P("month  days  GPP  NEE")
    for m in range(12):
        f = lambda x: f"{x * 1e-3:.3f}" if x != NODATA else "missing"
        P(f"{m + 1:5d} {FIXED[m]:5d} {f(raw_[m]):>8} {f(raw_[24 + m]):>8}")
    ga, gn = annual_loop(raw_[:12]); na, _ = annual_loop(raw_[24:36])
    ref = s10.annual(raw_[:12, None, None].astype(np.int16))[0][0, 0]
    vd = sum(d for v, d in zip(raw_[:12], FIXED) if v != NODATA)
    P(f"valid months {gn} covering {vd} days; annual GPP {ga:.2f} (implementation {ref:.2f}), NEP {-na:.2f} g C m-2 yr-1"
      + ("" if gn >= 9 else " -> no annual value; this year is excluded from the pixel's 2016-2025 mean"))
    gy = [annual_loop(px(fl(yy), rr_, cc_, list(range(1, 13))))[0] for yy in YEARS]
    P(f"annual GPP by year: " + ", ".join(f"{yy}: {v:.0f}" if np.isfinite(v) else f"{yy}: none" for yy, v in zip(YEARS, gy))
      + f"; 2016-2025 mean over {int(np.isfinite(gy).sum())} years {np.nanmean(gy):.1f}")
(OUT / "audit_v9.txt").write_text("\n".join(L), encoding="utf-8")
