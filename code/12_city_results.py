"""v4 step 12: first-pass synthesis of the 254-city summaries (10_city_summary outputs) -> data/v4/analysis/results_*.csv.
NEP_ml = unconstrained ML, NEP_c = knowledge-constrained (main), NEP_med = median-ratio sensitivity. Biogenic only."""
import numpy as np, pandas as pd
from pathlib import Path
A = Path(r"D:\publications\urban_sust\data\v4\analysis")
pd.set_option("display.width", 250)
NEP = ["NEP_ml", "NEP_c", "NEP_med"]
p = pd.read_csv(A / "city_class_period.csv")
print("classes:", p.cls.unique().tolist(), "cities:", p.city_id.nunique())
a = p[p.period == "all"]
# 1) global totals by class
g = a.groupby("cls")[["km2"] + [f"{v}_tot_GgC" for v in ["GPP", "Reco"] + NEP]].sum()
g["area_%"] = 100 * g.km2 / g.km2.sum()
for v in NEP:
    g[f"{v}_%"] = 100 * g[f"{v}_tot_GgC"] / g[f"{v}_tot_GgC"].sum()
    g[f"{v}_gCm2"] = g[f"{v}_tot_GgC"] / g.km2 * 1e3   # GgC/km2 -> gC/m2 : 1e9 g / 1e6 m2 = 1e3
print("\n== 254 cities, 2016-2025, by mode class ==\n", g.round(1).to_string())
g.to_csv(A / "results_class_totals.csv")
# 2) per-city totals and tree share
c = a.groupby("city_id").apply(lambda d: pd.Series({
    "KG": d.KG.iloc[0], "km2": d.km2.sum(),
    **{f"{v}_TgC": d[f"{v}_tot_GgC"].sum() / 1e3 for v in ["GPP"] + NEP},
    **{f"{v}_gCm2": d[f"{v}_tot_GgC"].sum() / d.km2.sum() * 1e3 for v in NEP},
    "tree_area_%": 100 * d.loc[d.cls == "trees", "km2"].sum() / d.km2.sum(),
    **{f"tree_{v}_%": 100 * d.loc[d.cls == "trees", f"{v}_pos_GgC"].sum() / d[f"{v}_pos_GgC"].sum() for v in NEP},
    "built_area_%": 100 * d.loc[d.cls == "built", "km2"].sum() / d.km2.sum(),
    "ET_mm": (d.ET_mean * d.ET_n).sum() / d.ET_n.sum(),
    "ET_c_mm": (d.ET_c_mean * d.ET_c_n).sum() / d.ET_c_n.sum()}), include_groups=False)
met = pd.read_csv(A / "city_year_met.csv").groupby("city_id")[["P", "P_imerg", "T"]].mean()
c = c.join(met); c["ET_P"] = c.ET_mm / c.P_imerg; c["ET_c_P"] = c.ET_c_mm / c.P_imerg      # P = IMERG
c["outside_training_P"] = c.P_imerg < 160            # driest LE/NEE training tower ~160 mm/yr
c.to_csv(A / "results_city.csv")
num = c.drop(columns="KG").astype(float)
print("\n== per-city distribution (median [IQR]) ==")
for k in num.columns:
    q = num[k].quantile([.25, .5, .75]); print(f"{k:16s} {q[.5]:9.2f} [{q[.25]:.2f}, {q[.75]:.2f}]")
print("\n== by Koppen group (median) ==\n", c.groupby("KG")[[k for k in num.columns]].median().round(2).assign(n=c.groupby("KG").size()).to_string())
print("\nrank corr NEP_ml vs NEP_c city gCm2:", num.NEP_ml_gCm2.corr(num.NEP_c_gCm2, method="spearman").round(3),
      " NEP_c vs NEP_med:", num.NEP_c_gCm2.corr(num.NEP_med_gCm2, method="spearman").round(3))
print("ET/P > 1 cities (model ET):", (c.ET_P > 1).sum(), " (ET_c):", (c.ET_c_P > 1).sum())
print(c.loc[c.ET_c_P > 1, ["KG", "P", "P_imerg", "ET_mm", "ET_c_mm", "ET_P", "ET_c_P"]].round(2).to_string())
print("cities with P below the driest training tower (160 mm/yr):", c.index[c.outside_training_P].tolist())
# 3) transitions p1 -> p2 (mean = change of annual value)
t = pd.read_csv(A / "city_transition.csv")
tt = t.groupby(["from", "to"]).apply(lambda d: pd.Series({"km2": d.km2.sum(), "n_city": d.city_id.nunique(),
     **{f"d{v}": (d[f"{v}_mean"] * d[f"{v}_n"]).sum() / d[f"{v}_n"].sum() for v in ["GPP"] + NEP + ["ET", "ET_c"]},
     **{f"d{v}_GgC": d[f"{v}_tot_GgC"].sum() for v in NEP}}), include_groups=False).reset_index()
tt = tt[tt.km2 > 50].sort_values("km2", ascending=False)
print("\n== transitions p1(2016-20) mode -> p2(2021-25) mode, change in annual flux (>50 km2) ==\n", tt.round(1).to_string(index=False))
tt.to_csv(A / "results_transitions.csv", index=False)
# 4) centre vs periphery
z = pd.read_csv(A / "city_zone_class.csv")
zz = z.groupby(["city_id", "zone"]).apply(lambda d: pd.Series({"km2": d.km2.sum(),
     "veg_%": 100 * d.loc[d.cls.isin(["trees", "grass", "crops", "shrub_and_scrub", "flooded_vegetation"]), "km2"].sum() / d.km2.sum(),
     **{f"{v}_gCm2": d[f"{v}_tot_GgC"].sum() / d.km2.sum() * 1e3 for v in NEP}}), include_groups=False).unstack()
r = pd.DataFrame({k: zz[(k, "centre")] for k in ["veg_%"] + [f"{v}_gCm2" for v in NEP]}).add_suffix("_centre").join(
    pd.DataFrame({k: zz[(k, "periphery")] for k in ["veg_%"] + [f"{v}_gCm2" for v in NEP]}).add_suffix("_periph"))
r.to_csv(A / "results_zone.csv")
print("\n== centre vs periphery (median over cities) ==\n", r.median().round(1).to_string())
print("cities with periphery NEP_c > centre:", (r.NEP_c_gCm2_periph > r.NEP_c_gCm2_centre).sum(), "/", len(r))
