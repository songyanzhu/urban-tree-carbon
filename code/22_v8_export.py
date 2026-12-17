r"""v8 step 22: one frozen export from which every figure, table and number of manuscript v8 is regenerated.

1. Copies the upstream analysis tables (steps 03, 07, 10-16, 19-21) into data/v4/analysis/v8/source_data/
   with the same relative layout as data/v4 (so the older scripts run unchanged on it), plus a manifest (sha256).
2. Re-runs 17_v7_numbers.py on that copy (v7 derived tables regenerated inside the export).
3. Adds the v8 tables (source_data/analysis/v8/):
     v8_class_signed.csv    pooled signed and positive NEP by class for the four level choices, mapped and valid area
     v8_denominators.csv    tree contribution ratio with mapped-area and valid-area denominators, per city
     v8_dry.csv             dry-city tree ET vs rainfall: products, greenness thresholds, estimation error (step 20)
     v8_tower_samples.csv   tower statistics for all site-months and for sites with >= 6 months, by radius
4. Writes v8_numbers.txt (every number quoted in v8 that is not in v7_numbers.txt) and source_data_v8.xlsx
   (one sheet per display: the Source Data file for reviewers).
Then run 15_figures_v8.py and 18_make_si_v8.py, which read only from source_data/.
"""
import hashlib, shutil, re
from pathlib import Path
import numpy as np, pandas as pd

CODE = Path(__file__).parent
D = Path(r"D:\publications\urban_sust\data\v4")
SRC = D / "analysis" / "v8" / "source_data"
COPY = ["cities_254.csv", "cities_254.gpkg", "harmonize_summary_all.csv",
        "models/nee_cv_comparison.csv", "models/le_cv_comparison.csv", "models/nep_gpp_prior.csv",
        "models/forc_nep_gpp_ratio.csv", "models/knowledge_prior_test.csv", "models/noLC/noLC_cv.csv"]
COPY += [str(p.relative_to(D)).replace("\\", "/") for p in (D / "analysis").glob("*.csv")]
for sub in ["v7", "v7s", "noLC"]:
    COPY += [str(p.relative_to(D)).replace("\\", "/") for p in (D / "analysis" / sub).iterdir() if p.suffix in (".csv", ".log")]
COPY += ["analysis/v8/" + f for f in ["fold_prior_cv.csv", "fold_prior_cv_sites.csv", "dry_city_sensitivity.csv",
                                      "dry_city_error.csv", "audit.txt"]]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def redirected(script, extra=()):
    """source of a script with the data root pointed at the export"""
    t = (CODE / script).read_text(encoding="utf-8")
    t = t.replace("D:\\publications\\urban_sust\\data\\v4", str(SRC))          # raw-string paths
    t = t.replace("D:/publications/urban_sust/data/v4", str(SRC).replace("\\", "/"))
    for a, b in extra:
        assert a in t, (script, a); t = t.replace(a, b)
    return t


if __name__ == "__main__":
    if SRC.exists():
        shutil.rmtree(SRC)
    man = []
    for f in COPY:
        s, d = D / f, SRC / f
        d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(s, d)
        man.append({"file": f, "sha256_16": sha(d), "bytes": d.stat().st_size})
    pd.DataFrame(man).to_csv(SRC / "MANIFEST_upstream.csv", index=False)
    # ---- 2. v7 derived tables regenerated inside the export
    exec(compile(redirected("17_v7_numbers.py"), "17_v7_numbers[export]", "exec"), {"__name__": "__main__"})

A = SRC / "analysis"; V7 = A / "v7"; V8 = A / "v8"; V8.mkdir(exist_ok=True)
out = []


def P(*x):
    s = " ".join(str(i) for i in x); out.append(s); print(s)


cities = pd.read_csv(SRC / "cities_254.csv").set_index("city_id")
NAME = cities.GC_UCN_MAI_2025
k = pd.read_csv(V7 / "v7_class.csv")
LV = {"NEP_ml": "none", "NEP_com": "common range", "NEP_c": "class IQR (main)", "NEP_med": "class median"}

# ------------------------------------------------------------------ signed class summaries
P("== S  pooled signed and positive NEP by class (254 cities; totals over pixels with a valid 2016-2025 mean)")
g = k.groupby("cls")[["km2", "km2_valid"] + [f"{v}_{t}" for v in LV for t in ["tot", "pos"]]].sum()
rows = []
for cls, r in g.iterrows():
    row = {"cls": cls, "mapped_km2": r.km2, "valid_km2": r.km2_valid, "mapped_share_%": 100 * r.km2 / g.km2.sum(),
           "valid_share_%": 100 * r.km2_valid / g.km2_valid.sum()}
    for v, lab in LV.items():
        row[f"{v}_TgC"] = r[f"{v}_tot"] / 1e3
        row[f"{v}_signed_share_%"] = 100 * r[f"{v}_tot"] / g[f"{v}_tot"].sum()
        row[f"{v}_pos_share_%"] = 100 * r[f"{v}_pos"] / g[f"{v}_pos"].sum()
        row[f"{v}_mean_valid_gCm2"] = r[f"{v}_tot"] * 1e3 / r.km2_valid if r.km2_valid > 0 else np.nan
    rows.append(row)
cs = pd.DataFrame(rows).set_index("cls").reindex(["trees", "grass", "crops", "shrub", "flooded", "built", "bare", "water", "snow"]).dropna(how="all")
cs.to_csv(V8 / "v8_class_signed.csv")
P(cs.round(2).T.to_string())
P("totals Tg C yr-1: " + ", ".join(f"{lab} {cs[f'{v}_TgC'].sum():.2f}" for v, lab in LV.items()))
# per city: tree signed share where the city total is positive
pc = k.pivot_table(index="city_id", columns="cls", values="NEP_c_tot", aggfunc="sum").fillna(0)
tot = pc.sum(1); ts = 100 * pc["trees"] / tot
P("tree share of signed NEP_c, cities with positive total (%d): median %.1f%%, IQR %.1f-%.1f" % (
    (tot > 0).sum(), ts[tot > 0].median(), ts[tot > 0].quantile(.25), ts[tot > 0].quantile(.75)))

# ------------------------------------------------------------------ denominators
P("\n== N  denominators")
kc = k.groupby("city_id")[["km2", "km2_valid", "NEP_c_pos"]].sum()
t = k[k.cls == "trees"].set_index("city_id")
den = pd.DataFrame({"tree_mapped_share": t.km2 / kc.km2, "tree_valid_share": t.km2_valid / kc.km2_valid,
                    "tree_pos_share": t.NEP_c_pos / kc.NEP_c_pos}).dropna()
den["ratio_mapped"] = den.tree_pos_share / den.tree_mapped_share; den["ratio_valid"] = den.tree_pos_share / den.tree_valid_share
den["city_rate_mapped"] = k.groupby("city_id").NEP_c_tot.sum() * 1e3 / kc.km2
den["city_rate_valid"] = k.groupby("city_id").NEP_c_tot.sum() * 1e3 / kc.km2_valid
den.to_csv(V8 / "v8_denominators.csv")
P("tree ratio, mapped-area denominator: median %.2f, >1 in %d/%d; valid-area denominator: median %.2f, >1 in %d/%d" % (
    den.ratio_mapped.median(), (den.ratio_mapped > 1).sum(), len(den), den.ratio_valid.median(), (den.ratio_valid > 1).sum(), len(den)))
P("city NEP_c rate on mapped area: median %.1f; on valid area: median %.1f g C m-2 yr-1; valid/mapped area: median %.3f, min %.3f" % (
    den.city_rate_mapped.median(), den.city_rate_valid.median(), (kc.km2_valid / kc.km2).median(), (kc.km2_valid / kc.km2).min()))
P("tree mapped share: min %.4f%% (%s); cities below 0.05%%: %s" % (
    100 * den.tree_mapped_share.min(), NAME[den.tree_mapped_share.idxmin()],
    ", ".join(f"{NAME[c]} {100 * v:.3f}%" for c, v in den.tree_mapped_share[den.tree_mapped_share < 0.0005].items())))
P("tree positive-NEP share: min %.4f%%" % (100 * den.tree_pos_share.min()))

# ------------------------------------------------------------------ dry cities
P("\n== W  dry-city tree ET vs rainfall (step 20)")
dr = pd.read_csv(V8 / "dry_city_sensitivity.csv", index_col=0)
er = pd.read_csv(V8 / "dry_city_error.csv").iloc[0]
FV = [c.split("_", 3)[3] for c in dr.columns if c.startswith("tree_ETc_imerg_")]
for pn in ["imerg", "era5"]:
    E = dr[[f"tree_ETc_{pn}_{f}" for f in FV]]
    dr[f"ETc_{pn}_min"], dr[f"ETc_{pn}_max"] = E.min(1), E.max(1)
    dr[f"exceed_all_fv_{pn}"] = (E.min(1) > dr[f"tree_P_{pn}"])
dr["ETc_main"] = dr["tree_ETc_imerg_0.10_0.50"]
for qn in ["e_q50", "e_q75", "e_q90"]:
    dr[f"ETc_adj_{qn}"] = dr.ETc_main / (1 + er[qn])
dr["name"] = NAME.reindex(dr.index)
dr.to_csv(V8 / "v8_dry.csv")
P("ET error at %d dry FLUXNET sites (P < 600 mm; held-out annual site means; + = model high): mean %+.1f%%, quantiles 10/25/50/75/90 %%: %s" % (
    er.n_sites, 100 * er["mean"], "/".join(f"{100 * er[q]:+.0f}" for q in ["e_q10", "e_q25", "e_q50", "e_q75", "e_q90"])))
for setn, sel in [("IMERG-defined set (city IMERG P < 500 mm)", dr.elig_imerg), ("ERA5-Land-defined set (city ERA5-Land P < 500 mm)", dr.elig_era5)]:
    x = dr[sel]
    P(f"{setn}: {len(x)} cities: " + ", ".join(x.name))
    P("  tree ET_c > tree P (main thresholds): IMERG %d, ERA5-Land %d, both %d; for all six greenness thresholds: IMERG %d, ERA5-Land %d, both %d" % (
        (x.ETc_main > x.tree_P_imerg).sum(), (x["tree_ETc_era5_0.10_0.50"] > x.tree_P_era5).sum(),
        ((x.ETc_main > x.tree_P_imerg) & (x["tree_ETc_era5_0.10_0.50"] > x.tree_P_era5)).sum(),
        x.exceed_all_fv_imerg.sum(), x.exceed_all_fv_era5.sum(), (x.exceed_all_fv_imerg & x.exceed_all_fv_era5).sum()))
    P("  after removing the dry-site ET error (ET_c/(1+e)) vs IMERG P: median error %d, 75th pct %d, 90th pct %d; vs max(IMERG, ERA5) P at 75th pct %d" % (
        (x.ETc_adj_e_q50 > x.tree_P_imerg).sum(), (x.ETc_adj_e_q75 > x.tree_P_imerg).sum(), (x.ETc_adj_e_q90 > x.tree_P_imerg).sum(),
        (x.ETc_adj_e_q75 > np.maximum(x.tree_P_imerg, x.tree_P_era5)).sum()))
    P("  ratio ET_c/P IMERG: median %.2f (range %.2f-%.2f); ERA5-Land (ERA5 cap): median %.2f (range %.2f-%.2f)" % (
        (x.ETc_main / x.tree_P_imerg).median(), (x.ETc_main / x.tree_P_imerg).min(), (x.ETc_main / x.tree_P_imerg).max(),
        (x["tree_ETc_era5_0.10_0.50"] / x.tree_P_era5).median(), (x["tree_ETc_era5_0.10_0.50"] / x.tree_P_era5).min(),
        (x["tree_ETc_era5_0.10_0.50"] / x.tree_P_era5).max()))
    P("  years with capped ET > P: IMERG median %d (min %d), ERA5 median %d (min %d); uncapped IMERG median %d (min %d)" % (
        x.years_ETc_gt_P_imerg.median(), x.years_ETc_gt_P_imerg.min(), x.years_ETc_gt_P_era5.median(), x.years_ETc_gt_P_era5.min(),
        x.years_ET_gt_P_imerg.median(), x.years_ET_gt_P_imerg.min()))
    P("  greenness thresholds: ET_c range across six settings, median width %.0f mm (max %.0f, %s)" % (
        (x.ETc_imerg_max - x.ETc_imerg_min).median(), (x.ETc_imerg_max - x.ETc_imerg_min).max(), x.name[(x.ETc_imerg_max - x.ETc_imerg_min).idxmax()]))
x = dr[dr.elig_imerg]
robust = x[x.exceed_all_fv_imerg & x.exceed_all_fv_era5 & (x.ETc_adj_e_q75 > np.maximum(x.tree_P_imerg, x.tree_P_era5))]
P("IMERG set, exceedance under both products, all thresholds and the 75th-pct error vs the wetter product: %d (%s); not robust: %s" % (
    len(robust), ", ".join(robust.name), ", ".join(x.name[~x.index.isin(robust.index)])))
P("IMERG 2016-2024 only (no climatology-filled months): tree P changes by median %.1f mm; ET_c > P in %d/%d" % (
    (x.tree_P_imerg_2016_2024 - x.tree_P_imerg).abs().median(), (x.ETc_main > x.tree_P_imerg_2016_2024).sum(), len(x)))

# ------------------------------------------------------------------ towers: samples by radius
P("\n== T  tower samples")
tm = pd.read_csv(A / "tower_monthly.csv")
rows = []
for rad in [250, 500, 1000]:
    t_ = tm[tm.radius == rad]
    for grp, ov, mv in [("vegetated", "NEE", "NEE_c_mod"), ("vegetated", "ET", "ET_mod"), ("urban", "ET", "ET_mod"), ("urban", "NEE", "NEE_c_mod")]:
        d = t_[t_.group == grp].dropna(subset=[ov, mv])
        n_site = d.groupby("site").size()
        for samp, dd in [("all site-months", d), (">= 6 months", d[d.site.isin(n_site[n_site >= 6].index)])]:
            st = dd.groupby("site").agg(o=(ov, "mean"), p=(mv, "mean"))
            an_o = dd[ov] - dd.groupby("site")[ov].transform("mean"); an_p = dd[mv] - dd.groupby("site")[mv].transform("mean")
            rows.append({"radius_m": rad, "group": grp, "var": ov, "sample": samp, "n_sites": dd.site.nunique(), "n_months": len(dd),
                         "r_pooled": np.corrcoef(dd[ov], dd[mv])[0, 1], "r_within": np.corrcoef(an_o, an_p)[0, 1],
                         "r_site_means": np.corrcoef(st.o, st.p)[0, 1] if len(st) > 2 else np.nan,
                         "bias_pooled": (dd[mv] - dd[ov]).mean(), "bias_site_median": (st.p - st.o).median(),
                         "sites_negative_bias": int(((st.p - st.o) < 0).sum()),
                         "rmse_pooled": np.sqrt(((dd[mv] - dd[ov]) ** 2).mean()), "mae_site_means": (st.p - st.o).abs().mean()})
ts = pd.DataFrame(rows); ts.to_csv(V8 / "v8_tower_samples.csv", index=False)
P(ts.round(2).to_string(index=False))
t5 = tm[tm.radius == 500]
sb = t5.dropna(subset=["NEE", "NEE_c_mod"]).groupby(["site", "group"]).agg(n=("NEE", "size"), bias=("NEE_c_mod", "mean"))
sb["bias"] = sb["bias"] - t5.dropna(subset=["NEE", "NEE_c_mod"]).groupby(["site", "group"]).NEE.mean()
P("vegetated NEE site biases (500 m, all months):", sb.xs("vegetated", level=1).round(2).to_dict("index"))
fr = t5.groupby(["site", "group"])[["frac_trees", "frac_built", "frac_grass"]].mean()
P("mapped tree fraction within 500 m (>= 30%):", fr[fr.frac_trees >= 0.3].round(2).to_dict("index"))

# ------------------------------------------------------------------ fold-calibrated constraint (step 19)
P("\n== F  fold-calibrated constraint on held-out site means (step 19)")
fc = pd.read_csv(V8 / "fold_prior_cv.csv")
P(fc[fc.group == "all vegetated"].round(3).to_string(index=False))
P(fc[(fc.group == "trees")].round(3).to_string(index=False))

(V8 / "v8_numbers.txt").write_text("\n".join(out), encoding="utf-8")

# ------------------------------------------------------------------ Source Data workbook
SHEETS = {"Fig1_city": A / "results_city.csv", "Fig2a_tree_levels": V7 / "v7_city_levels.csv",
          "Fig2b_class_ratio": A / "city_class_period.csv", "Fig2c_added_variable": V7 / "v7_added_variable.csv",
          "Fig3_carbon_water": V7 / "v7_carbon_water_city.csv", "Fig3c_dry_sensitivity": V8 / "v8_dry.csv",
          "Fig4a_transitions": V7 / "v7_transition.csv", "Fig4b_zones": A / "results_zone.csv",
          "Fig5_towers_monthly": A / "tower_monthly.csv", "Fig5_tower_samples": V8 / "v8_tower_samples.csv",
          "SFig2_noLC": V7 / "v7_noLC_city.csv", "STab_class_signed": V8 / "v8_class_signed.csv",
          "STab_denominators": V8 / "v8_denominators.csv", "STab_fold_prior_cv": V8 / "fold_prior_cv.csv",
          "STab_pathways": V7 / "v7_pathways.csv", "STab_mask": V7 / "v7_mask_by_class.csv"}
with pd.ExcelWriter(V8 / "source_data_v8.xlsx") as xw:
    readme = pd.DataFrame({"sheet": list(SHEETS), "file in source_data": [str(p.relative_to(SRC)) for p in SHEETS.values()]})
    readme.to_excel(xw, sheet_name="README", index=False)
    for nm, p in SHEETS.items():
        df = pd.read_csv(p)
        if nm == "Fig2b_class_ratio":
            df = df[df.period == "all"]
        df.to_excel(xw, sheet_name=nm[:31], index=False)
man = [{"file": str(p.relative_to(SRC)).replace("\\", "/"), "sha256_16": sha(p), "bytes": p.stat().st_size}
       for p in sorted(SRC.rglob("*")) if p.is_file() and p.name != "MANIFEST.csv"]
pd.DataFrame(man).to_csv(SRC / "MANIFEST.csv", index=False)
print("export:", SRC, len(man), "files")
