"""v4 step 13a: aggregate the 30 m fluxes to the VIIRS NTL grid (1/240 deg = 15 x 15 px of 1/3600 deg) for the
socio-economic analysis (NTL / population vs NEP).

Per city, on exactly the grid of H:/publications/urban_sust/data_v4/ntl/<city>_ntl.tif:
  NEP_ml_YYYY (10 bands, g C m-2 yr-1, mean of valid 30 m pixels, NaN if < 50 % of the 225 sub-pixels valid).
      Year-to-year changes of NEP_c equal those of NEP_ml (the constraint shifts each pixel's 10-yr level only).
  NEP_c_all, NEP_ml_all, GPP_all, ET_c_all  (2016-2025 means, from the 10_city_summary raster)
  veg_frac_p1/p2 (trees+grass+flooded+crops+shrub share of classified sub-pixels, period mode), tree_frac_p1/p2,
  built_frac_p1/p2, n30_frac (share of the 225 sub-pixels inside the flux domain)
Output H:/publications/urban_sust/data_v4/ntl_grid/<city>_grid.tif (float32). Resumable; status data/v4/ntl_grid_status.csv.
"""
import os, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, rasterio

H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
OUT = H_ROOT / "ntl_grid"; OUT.mkdir(exist_ok=True)
STATUS = D_V4 / "ntl_grid_status.csv"
YEARS = list(range(2016, 2026))
B = 15
NODATA = -32768
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], np.float32)
VEG = [1, 2, 3, 4, 5]
N_WORKERS = 3


def annual_nep(bands):
    v = bands != NODATA
    x = np.where(v, bands, 0).astype(np.float32) * 1e-3
    with np.errstate(all="ignore"):
        a = (x * DAYS[:, None, None]).sum(0) / (v * DAYS[:, None, None]).sum(0) * 365
    a[v.sum(0) < 9] = np.nan
    return -a


def one(cid):
    t0 = time.time()
    with rasterio.open(H_ROOT / "ntl" / f"{cid}_ntl.tif") as s:
        ntr, NH, NW, nprof = s.transform, s.height, s.width, s.profile
    nr0, nc0 = int(round((90 - ntr.f) * 240)), int(round((ntr.c + 180) * 240))
    sm = H_ROOT / "summary" / f"{cid}_summary.tif"
    with rasterio.open(sm) as s:
        tr, H, W = s.transform, s.height, s.width
        summ = {n: s.read(i + 1) for i, n in enumerate(s.descriptions)}
    gr0, gc0 = int(round((90 - tr.f) * 3600)), int(round((tr.c + 180) * 3600))
    pt, pl = gr0 % B, gc0 % B
    pb, pr = (-(H + pt)) % B, (-(W + pl)) % B
    br0, bc0 = (gr0 - pt) // B - nr0, (gc0 - pl) // B - nc0          # block origin in NTL grid indices
    bh, bw = (H + pt + pb) // B, (W + pl + pr) // B

    def blocks(a, fill):
        return np.pad(a, ((pt, pb), (pl, pr)), constant_values=fill).reshape(bh, B, bw, B)

    def place(blk):
        out = np.full((NH, NW), np.nan, np.float32)
        r0, c0 = max(br0, 0), max(bc0, 0); r1, c1 = min(br0 + bh, NH), min(bc0 + bw, NW)
        if r1 > r0 and c1 > c0:
            out[r0:r1, c0:c1] = blk[r0 - br0:r1 - br0, c0 - bc0:c1 - bc0]
        return out

    def bmean(a, minfrac=0.5):
        x = blocks(a.astype(np.float32), np.nan)
        n = np.isfinite(x).sum((1, 3))
        with np.errstate(all="ignore"):
            m = np.nansum(x, (1, 3)) / n
        m[n < minfrac * B * B] = np.nan
        return place(m)

    def to_f(x):
        return np.where(x == NODATA, np.nan, x).astype(np.float32)

    bands, names = [], []
    for y in YEARS:
        with rasterio.open(H_ROOT / "flux" / cid / f"{cid}_{y}_flux.tif") as s:
            bands.append(bmean(annual_nep(s.read(list(range(25, 37))))))
        names.append(f"NEP_ml_{y}")
    for n in ["NEP_c_all", "NEP_ml_all", "GPP_all", "ET_c_all"]:
        bands.append(bmean(to_f(summ[n]))); names.append(n)
    for p in ["p1", "p2"]:
        m = summ[f"DW_mode_{p}"]; cl = m != NODATA
        ncl = blocks(cl.astype(np.float32), 0).sum((1, 3))
        for nm, ks in [("veg", VEG), ("tree", [1]), ("built", [6])]:
            k = blocks(np.isin(m, ks).astype(np.float32), 0).sum((1, 3))
            with np.errstate(all="ignore"):
                f = np.where(ncl >= 0.5 * B * B, k / ncl, np.nan)
            bands.append(place(f)); names.append(f"{nm}_frac_{p}")
    bands.append(place(blocks(np.ones((H, W), np.float32), 0).sum((1, 3)) / B / B)); names.append("n30_frac")
    out = OUT / f"{cid}_grid.tif"; tmp = out.with_suffix(".tif.part")
    nprof.update(count=len(bands), dtype="float32", nodata=np.nan, compress="deflate")
    with rasterio.open(tmp, "w", **nprof) as d:
        d.write(np.stack(bands)); d.descriptions = tuple(names)
        d.update_tags(units="g C m-2 yr-1 (NEP, GPP), mm yr-1 (ET), fraction")
    os.replace(tmp, out)
    return cid, "ok", time.time() - t0


def main():
    cities = pd.read_csv(D_V4 / "analysis" / "summary_status.csv").query("status == 'ok'").city_id.unique().tolist()
    if sys.argv[1:]:
        cities = [c for c in cities if c in sys.argv[1:]]
    done = set(pd.read_csv(STATUS).query("status == 'ok'").city_id) if STATUS.exists() else set()
    todo = [c for c in cities if c not in done]

    def safe(c):
        try:
            return one(c)
        except Exception:                                   # noqa: BLE001
            return c, "error: " + traceback.format_exc().strip().splitlines()[-1][:200], 0

    with ThreadPoolExecutor(N_WORKERS) as pool:
        for i, (cid, status, sec) in enumerate(pool.map(safe, todo), 1):
            pd.DataFrame([{"city_id": cid, "status": status, "seconds": round(sec)}]).to_csv(
                STATUS, mode="a", header=not STATUS.exists(), index=False)
            print(f"[{i}/{len(todo)}] {cid}: {status} {sec:.0f}s", flush=True)


if __name__ == "__main__":
    main()
