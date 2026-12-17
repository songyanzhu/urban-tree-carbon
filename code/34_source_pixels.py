"""v10 step 34: source-pixel prevalence (fourth Codex check, signed vs positive NEP).

For each city and modal 2016-2025 Dynamic World class (same mode rule as steps 10 and 16): mapped area, area with a
valid 2016-2025 mean NEP, and the area whose mean NEP is negative (net source pixels) for the unconstrained model
(NEP_ml) and the constrained model (NEP_c). Means are read from the archived summary rasters (step 10, rounded to
1 g C m-2 yr-1); the annual labels from the HLS stacks (band 13).
Output: data/v4/analysis/v10/source_pixels_city.csv, source_pixels_summary.txt
usage: python 34_source_pixels.py [n_workers]
"""
import importlib.util, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np, pandas as pd, rasterio

CODE = Path(__file__).parent
D = Path(r"D:\publications\urban_sust\data\v4")
H = Path(r"H:\publications\urban_sust\data_v4")
OUT = D / "analysis" / "v10"
YEARS = list(range(2016, 2026))
NODATA = -32768


def s10():
    spec = importlib.util.spec_from_file_location("s10", CODE / "10_city_summary.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def city(cid):
    m = s10()
    with rasterio.open(H / "summary" / f"{cid}_summary.tif") as s:
        summ = {n: s.read(i + 1) for i, n in enumerate(s.descriptions)}; tr = s.transform; Hh, W = s.height, s.width
    lab = np.full((len(YEARS), Hh, W), NODATA, np.int16)
    for i, y in enumerate(YEARS):
        with rasterio.open(H / "hls" / cid / f"{cid}_{y}.tif") as s:
            lab[i] = s.read(13)
    mode = m.mode_label(lab)
    lat = tr.f + (np.arange(Hh) + .5) * tr.e
    area = np.broadcast_to((m.PIX_M ** 2 * np.cos(np.radians(lat)))[:, None], (Hh, W)) / 1e6
    rows = []
    for k, name in m.DW.items():
        sel = mode == k
        if not sel.any():
            continue
        r = {"city_id": cid, "cls": name, "km2": float(area[sel].sum())}
        for v in ["NEP_ml", "NEP_c"]:
            x = summ[f"{v}_all"]
            ok = sel & (x != NODATA)
            r[f"km2_valid_{v}"] = float(area[ok].sum())
            r[f"km2_neg_{v}"] = float(area[ok & (x < 0)].sum())
        rows.append(r)
    return rows


if __name__ == "__main__":
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    ids = pd.read_csv(D / "cities_254.csv").city_id.tolist()
    rows = []
    with ProcessPoolExecutor(nw) as ex:
        fs = {ex.submit(city, c): c for c in ids}
        for i, f in enumerate(as_completed(fs), 1):
            rows += f.result()
            if i % 25 == 0:
                print(i, "cities", flush=True)
    df = pd.DataFrame(rows).sort_values(["city_id", "cls"]); df.to_csv(OUT / "source_pixels_city.csv", index=False)
    L = []
    veg = ["trees", "grass", "flooded", "crops", "shrub"]
    for grp, sel in [("all vegetated", df.cls.isin(veg))] + [(c, df.cls == c) for c in veg + ["built"]]:
        g = df[sel]
        s = g[["km2", "km2_valid_NEP_ml", "km2_neg_NEP_ml", "km2_valid_NEP_c", "km2_neg_NEP_c"]].sum()
        cg = g.groupby("city_id")[["km2_valid_NEP_ml", "km2_neg_NEP_ml", "km2_valid_NEP_c", "km2_neg_NEP_c"]].sum()
        cg = cg[cg.km2_valid_NEP_c > 0]
        L.append(f"{grp:14s} valid {s.km2_valid_NEP_c:9.0f} km2; negative-mean area NEP_ml {100 * s.km2_neg_NEP_ml / s.km2_valid_NEP_ml:5.1f}%, "
                 f"NEP_c {100 * s.km2_neg_NEP_c / s.km2_valid_NEP_c:5.1f}% (city median {100 * (cg.km2_neg_NEP_ml / cg.km2_valid_NEP_ml).median():.1f}% / "
                 f"{100 * (cg.km2_neg_NEP_c / cg.km2_valid_NEP_c).median():.1f}%)")
    (OUT / "source_pixels_summary.txt").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L))
