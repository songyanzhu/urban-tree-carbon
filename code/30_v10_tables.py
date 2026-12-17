"""v10 step 30: step 26 with product-matched annual dry-city counts (fourth Codex check), from frozen inputs only.

Only change from step 26: the dry-city input is analysis/v10/dry_city_sensitivity.csv (step 29), in which the annual
ET_c of each year is capped with the same precipitation product it is compared with; outputs are named v10_*.

Inputs (under ROOT, = data/v4 or a frozen export with the same layout):
    analysis/v10/dry_city_sensitivity.csv, dry_city_error.csv  (step 29)
    analysis/v7/v7_class.csv, v7_carbon_water_city.csv         (step 16)
    analysis/v8/fold_prior_cv.csv                               (step 19)
    analysis/v9/calendar_city.csv, calendar_summary.txt, audit_v9.txt (steps 24, 25)
Outputs (under OUTD):
    v10_dry.csv        one row per dry-city candidate: set membership from city-mean rainfall of each product, city and
                      tree-pixel rainfall of both products, uncapped ET, ET_c for both cap products x six greenness
                      threshold pairs, min/max, exceedance flags, ET-error reductions; the single source of
                      Supplementary Tables 10a,b, Fig. 3c and all dry-city counts
    v10_carbon_water_class.csv   signed and positive carbon per water and the share of positive NEP offset by negative
                      pixels, by class, for the constrained and the unconstrained model
    v9_numbers.txt
Usage: python 30_v10_tables.py [ROOT] [OUTD]
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\publications\urban_sust\data\v4")
OUTD = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "analysis" / "v10"
OUTD.mkdir(parents=True, exist_ok=True)
A = ROOT / "analysis"
TH = ["0.05_0.40", "0.10_0.40", "0.10_0.50", "0.10_0.60", "0.15_0.60", "0.20_0.70"]
MAIN = "0.10_0.50"
PR = ["imerg", "era5"]
L = []


def P(*a):
    L.append(" ".join(str(x) for x in a)); print(*a)


# ------------------------------------------------------------------ dry cities
d = pd.read_csv(A / "v10" / "dry_city_sensitivity.csv").set_index("city_id")
er = pd.read_csv(A / "v10" / "dry_city_error.csv").iloc[0]
o = pd.DataFrame(index=d.index)
o["name"] = pd.read_csv(ROOT / "cities_254.csv").set_index("city_id").GC_UCN_MAI_2025.reindex(d.index)
o["tree_pct"] = 100 * d.tree_area
for p in PR:
    o[f"city_P_{p}"] = d[f"city_P_{p}"]; o[f"tree_P_{p}"] = d[f"tree_P_{p}"]
o["elig_imerg"] = (d.city_P_imerg < 500) & (d.tree_area >= 0.01)
o["elig_era5"] = (d.city_P_era5 < 500) & (d.tree_area >= 0.01)
assert (o.elig_imerg == d.elig_imerg).all() and (o.elig_era5 == d.elig_era5).all(), "membership rule differs from step 20"
o["set"] = np.where(o.elig_imerg & o.elig_era5, "I, E", np.where(o.elig_imerg, "I", "E"))
o["tree_ET"] = d.tree_ET
for p in PR:
    for t in TH:
        o[f"ETc_{p}_{t}"] = d[f"tree_ETc_{p}_{t}"]
    cols = [f"ETc_{p}_{t}" for t in TH]
    o[f"ETc_{p}_min"] = o[cols].min(axis=1); o[f"ETc_{p}_max"] = o[cols].max(axis=1)
    o[f"exceed_all_th_{p}"] = (o[cols].gt(o[f"tree_P_{p}"], axis=0)).all(axis=1)       # cap and rainfall from the same product
    o[f"factor_{p}"] = o[f"ETc_{p}_{MAIN}"] / o[f"tree_P_{p}"]
    o[f"years_ETc_gt_P_{p}"] = d[f"years_ETc_gt_P_{p}"]; o[f"years_P_{p}"] = d[f"years_P_{p}"]
allc = [f"ETc_{p}_{t}" for p in PR for t in TH]
o["ETc_min"] = o[allc].min(axis=1); o["ETc_max"] = o[allc].max(axis=1)
o["P_wetter"] = o[["tree_P_imerg", "tree_P_era5"]].max(axis=1)
for q in ["e_q50", "e_q75", "e_q90"]:
    o[f"ETc_min_adj_{q}"] = o.ETc_min / (1 + er[q])
    o[f"robust_{q}"] = o[f"ETc_min_adj_{q}"] > o.P_wetter          # lowest of 12 scenarios, reduced by the error, vs wetter product
    o[f"robust_main_{q}"] = o[[f"ETc_imerg_{MAIN}", f"ETc_era5_{MAIN}"]].min(axis=1) / (1 + er[q]) > o.P_wetter   # main thresholds
o["exceed_both_all_th"] = o.exceed_all_th_imerg & o.exceed_all_th_era5
o = o.sort_values(["elig_imerg", "tree_P_imerg"], ascending=[False, True])
o.to_csv(OUTD / "v10_dry.csv")

P("== dry cities (one table: v10_dry.csv)")
P(f"membership: city-mean rainfall < 500 mm yr-1 in the product and >= 1% mapped tree cover; candidates {len(o)}")
I, E = o[o.elig_imerg], o[o.elig_era5]
P(f"IMERG set {len(I)}: {', '.join(I['name'])}")
P(f"ERA5-Land set {len(E)}: {len(E[E.elig_imerg])} also in the IMERG set, {len(E[~E.elig_imerg])} only in ERA5-Land; "
  f"IMERG-only: {', '.join(o[o.elig_imerg & ~o.elig_era5]['name'])}")
P("  city means (IMERG / ERA5-Land, mm yr-1) of the cities whose tree-pixel rainfall crosses 500 in one product: " +
  "; ".join(f"{r['name']} {r.city_P_imerg:.0f}/{r.city_P_era5:.0f} (tree pixels {r.tree_P_imerg:.0f}/{r.tree_P_era5:.0f})"
            for _, r in o[((o.tree_P_imerg < 500) != (o.city_P_imerg < 500)) | ((o.tree_P_era5 < 500) != (o.city_P_era5 < 500))
                         | o.name.isin(["Kabul", "Denver"])].iterrows()))
for nm, S in [("IMERG set", I), ("ERA5-Land set", E)]:
    P(f"{nm} ({len(S)}): tree ET_c > tree-pixel rainfall at the main thresholds with IMERG {int((S[f'ETc_imerg_{MAIN}'] > S.tree_P_imerg).sum())}, "
      f"ERA5-Land {int((S[f'ETc_era5_{MAIN}'] > S.tree_P_era5).sum())}; for all six threshold pairs with IMERG {int(S.exceed_all_th_imerg.sum())}, "
      f"ERA5-Land {int(S.exceed_all_th_era5.sum())}, both {int(S.exceed_both_all_th.sum())}; "
      f"lowest of the 12 product x threshold scenarios reduced by the 50/75/90th-pct ET error still above the wetter product: "
      f"{int(S.robust_e_q50.sum())}/{int(S.robust_e_q75.sum())}/{int(S.robust_e_q90.sum())}; median factor (main thresholds) "
      f"IMERG {S.factor_imerg.median():.1f}, ERA5-Land {S.factor_era5.median():.1f}; years with ET_c > P (IMERG) min "
      f"{int(S.years_ETc_gt_P_imerg.min())}/{int(S.years_P_imerg.max())}, (ERA5-Land, own cap) min "
      f"{int(S.years_ETc_gt_P_era5.min())}/{int(S.years_P_era5.max())}; cities with >= 9/10 in both: "
      f"{int(((S.years_ETc_gt_P_imerg >= 9) & (S.years_ETc_gt_P_era5 >= 9)).sum())}")
    P(f"   main thresholds, lower of the two cap products reduced by the 50/75/90th-pct error, vs the wetter product: "
      f"{int(S.robust_main_e_q50.sum())}/{int(S.robust_main_e_q75.sum())}/{int(S.robust_main_e_q90.sum())}; not at 75th: "
      f"{', '.join(S['name'][~S.robust_main_e_q75]) or 'none'}")
    P(f"   joint test (lowest of 12) robust at the 75th pct: {', '.join(S['name'][S.robust_e_q75]) or 'none'}; not: {', '.join(S['name'][~S.robust_e_q75]) or 'none'}")
P(f"ET error at {int(er.n_sites)} dry FLUXNET sites: 50/75/90th pct {100 * er.e_q50:+.0f}/{100 * er.e_q75:+.0f}/{100 * er.e_q90:+.0f}%")

# ------------------------------------------------------------------ carbon per water, signed vs positive, c vs ml
k = pd.read_csv(A / "v7" / "v7_class.csv")
P("\n== carbon per water by class (g C per kg ET_c); neg. offset = share of positive NEP cancelled by negative-NEP pixels")
rows = []
for v in ["NEP_c", "NEP_ml"]:
    pooled = k.groupby("cls")[[f"{v}_tot", f"{v}_pos", "ET_c_tot", "ET_tot"]].sum()
    for cls, r in pooled.iterrows():
        rows.append({"model": v, "cls": cls, "scope": "pooled", "signed_gC_per_kg": r[f"{v}_tot"] / r.ET_c_tot,
                     "pos_gC_per_kg": r[f"{v}_pos"] / r.ET_c_tot, "neg_offset_pct": 100 * (r[f"{v}_pos"] - r[f"{v}_tot"]) / r[f"{v}_pos"]})
    cw = []
    for cid, g in k.groupby("city_id"):
        km = g.km2.sum()
        for _, r in g.iterrows():
            if r.km2 / km >= 0.01 and r.ET_c_tot > 0:
                cw.append({"cls": r.cls, "signed": r[f"{v}_tot"] / r.ET_c_tot, "pos": r[f"{v}_pos"] / r.ET_c_tot,
                           "neg": 100 * (r[f"{v}_pos"] - r[f"{v}_tot"]) / r[f"{v}_pos"] if r[f"{v}_pos"] > 0 else np.nan})
    cw = pd.DataFrame(cw).groupby("cls").median()
    for cls, r in cw.iterrows():
        rows.append({"model": v, "cls": cls, "scope": "city median", "signed_gC_per_kg": r.signed, "pos_gC_per_kg": r.pos,
                     "neg_offset_pct": r.neg})
cwc = pd.DataFrame(rows); cwc.to_csv(OUTD / "v10_carbon_water_class.csv", index=False)
show = cwc[cwc.cls.isin(["trees", "grass", "crops", "shrub", "built"])]
P(show.pivot_table(index=["scope", "cls"], columns="model", values=["signed_gC_per_kg", "pos_gC_per_kg", "neg_offset_pct"]).round(2).to_string())

# ------------------------------------------------------------------ precipitation products
m = pd.read_csv(A / "v7" / "v7_carbon_water_city.csv")
q = np.maximum(m.city_P_imerg / m.city_P_era5, m.city_P_era5 / m.city_P_imerg)
P(f"\n== IMERG vs ERA5-Land city-mean rainfall (254 cities): ratio of the larger to the smaller median {q.median():.2f}, "
  f"90th pct {q.quantile(.9):.2f}, > 2 in {(q > 2).sum()} cities, max {q.max():.1f} ({m.city_id[q.idxmax()]})")
x = m[m.city_ET_c > m.city_P_imerg]
P(f"city-wide ET_c > IMERG rainfall: {len(x)} cities, Koppen groups {x.KG.value_counts().to_dict()}")

# ------------------------------------------------------------------ fold-calibrated constraint
f = pd.read_csv(A / "v8" / "fold_prior_cv.csv").set_index(["group", "variant"])
P("\n== fold-calibrated constraint (held-out FLUXNET site means, g C m-2 yr-1)")
for g in ["all vegetated", "trees", "grass", "crops", "shrub", "flooded"]:
    a, b = f.loc[(g, "ml")], f.loc[(g, "c_fold")]
    P(f"{g:14s} n {int(a.n_sites)}: bias {a.bias:+.0f} -> {b.bias:+.0f}, MAE {a.MAE:.0f} -> {b.MAE:.0f}, RMSE {a.RMSE:.0f} -> {b.RMSE:.0f}, "
      f"R2 {a.R2:.2f} -> {b.R2:.2f}")

# ------------------------------------------------------------------ calendar and worked examples
cal = A / "v9" / "calendar_summary.txt"
if cal.exists():
    P("\n== calendar (step 24)\n" + cal.read_text(encoding="utf-8"))
(OUTD / "v10_numbers.txt").write_text("\n".join(L), encoding="utf-8")
