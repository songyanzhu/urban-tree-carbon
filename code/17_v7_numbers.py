r"""v4 step 17: numbers for manuscript v7 (Codex pre-submission check). Reads step 10/11b/13/14/16 outputs and writes
data/v4/analysis/v7/v7_numbers.txt (all values quoted in v7) plus small csv tables used by 15_figures_v7.py and the SI.

Sections
  A  mask and valid-flux area by class (item 7)
  B  tree contribution: unrounded counts, bootstrap CI, level choices (none / common / class / median), signed NEP (items 1, 4, 9)
  C  land-cover-free models (40-city subset, step 14) x level choice (item 1)
  D  carbon-water: capped vs uncapped ET, tree-pixel vs city P, IMERG vs ERA5-Land (item 3)
  E  transitions: vegetation->built, valid area, persistent transitions, pre-trends, land-cover-free check (item 5)
  F  composition regression with climate and region, bootstrap and leave-region-out CV (item 6)
  G  towers: site-level metrics, seasonal vs site-mean skill, equal-site weighting (item 2)
  H  consistency checks (items 10, 11)
"""
import importlib.util
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from scipy import stats
import statsmodels.formula.api as smf

D = Path(r"D:\publications\urban_sust\data\v4"); A = D / "analysis"; V = A / "v7"; NL = A / "noLC"
out = []
def P(*x):
    s = " ".join(str(i) for i in x); out.append(s); print(s)
rng = np.random.default_rng(7)
def boot_med(x, n=2000):
    x = np.asarray(x); b = [np.median(rng.choice(x, x.size)) for _ in range(n)]; return np.percentile(b, [2.5, 97.5])

cities = gpd.read_file(D / "cities_254.gpkg").set_index("city_id")
soc = pd.read_csv(A / "results_socio_city.csv").set_index("city_id")
VEGC = ["trees", "grass", "crops", "shrub", "flooded"]

# ------------------------------------------------------------------ A mask
k = pd.read_csv(V / "v7_class.csv")
P("== A  mapped vs valid-flux area by 2016-2025 mode class (all cities)")
g = k.groupby("cls")[["km2", "km2_valid"]].sum(); g["valid_%"] = 100 * g.km2_valid / g.km2
g["pixyear_pred_%"] = 100 * k.groupby("cls").apply(lambda d: np.average(d.pixyear_pred_frac, weights=d.km2), include_groups=False)
P(g.round(1).to_string()); P("total mapped km2 %.0f, valid %.0f" % (g.km2.sum(), g.km2_valid.sum()))
g.to_csv(V / "v7_mask_by_class.csv")

# ------------------------------------------------------------------ B tree contribution under level choices
LV = ["NEP_ml", "NEP_com", "NEP_c", "NEP_med"]
def city_tab(k, levels):
    rows = []
    for cid, d in k.groupby("city_id"):
        km = d.km2.sum(); t = d[d.cls == "trees"]
        r = {"city_id": cid, "tree_area": t.km2.sum() / km}
        for v in levels:
            r[f"{v}_TgC"] = d[f"{v}_tot"].sum() / 1e3
            r[f"{v}_gCm2"] = d[f"{v}_tot"].sum() * 1e3 / km
            r[f"tree_pos_{v}"] = t[f"{v}_pos"].sum() / d[f"{v}_pos"].sum()
            r[f"tree_signed_{v}"] = t[f"{v}_tot"].sum() / d[f"{v}_tot"].sum() if d[f"{v}_tot"].sum() > 0 else np.nan
        if "ET_c_tot" in d:
            r["tshare_ET_c"] = t.ET_c_tot.sum() / d.ET_c_tot.sum(); r["tshare_ET"] = t.ET_tot.sum() / d.ET_tot.sum()
        rows.append(r)
    m = pd.DataFrame(rows).set_index("city_id")
    for v in levels:
        m[f"ratio_{v}"] = m[f"tree_pos_{v}"] / m.tree_area
    return m
m = city_tab(k, LV)
m.to_csv(V / "v7_city_levels.csv")
P("\n== B  tree contribution by level choice (254 cities; class = 2016-2025 mode)")
for v in LV:
    x = m[f"ratio_{v}"]; ci = boot_med(x)
    P(f"{v:8s} total {m[f'{v}_TgC'].sum():5.1f} TgC/yr | city NEP median {m[f'{v}_gCm2'].median():5.0f} | net-source cities "
      f"{(m[f'{v}_TgC'] < 0).sum():3d} | tree ratio median {x.median():.2f} [95% CI {ci[0]:.2f}-{ci[1]:.2f}] IQR {x.quantile(.25):.2f}-{x.quantile(.75):.2f}"
      f" >1 in {(x > 1).sum()}/254, >=2 in {(x >= 2).sum()} | min {x.min():.3f} ({x.idxmin()})"
      f" | tree share +NEP median {100 * m[f'tree_pos_{v}'].median():.1f}% | pooled tree share signed NEP "
      f"{100 * k[k.cls == 'trees'][f'{v}_tot'].sum() / k[f'{v}_tot'].sum():.0f}% positive {100 * k[k.cls == 'trees'][f'{v}_pos'].sum() / k[f'{v}_pos'].sum():.0f}%")
P("tree area median %.1f%%, pooled %.1f%%" % (100 * m.tree_area.median(), 100 * k[k.cls == 'trees'].km2.sum() / k.km2.sum()))
for v in ["NEP_ml", "NEP_com", "NEP_med"]:
    a, b = m.NEP_c_TgC < 0, m[f"{v}_TgC"] < 0
    P(f"sink/source class changes NEP_c -> {v}: {(a != b).sum()} cities; rank rho of tree ratio {stats.spearmanr(m.ratio_NEP_c, m[f'ratio_{v}'])[0]:.2f}")
low = m.nsmallest(4, "ratio_NEP_c")[["tree_area", "tree_pos_NEP_c", "ratio_NEP_c"]]; P("lowest tree ratios (unrounded):\n" + low.to_string())
# signed class NEP and positive share, pooled and city medians
P("\n-- class NEP, pooled over cities (NEP_c): area %, signed NEP %, positive NEP %, mean g C m-2 yr-1 over valid area")
cl = k.groupby("cls")[["km2", "km2_valid", "NEP_c_tot", "NEP_c_pos", "ET_c_tot", "ET_tot"]].sum()
cl["area_%"] = 100 * cl.km2 / cl.km2.sum(); cl["signed_%"] = 100 * cl.NEP_c_tot / cl.NEP_c_tot.sum()
cl["pos_%"] = 100 * cl.NEP_c_pos / cl.NEP_c_pos.sum(); cl["ETc_%"] = 100 * cl.ET_c_tot / cl.ET_c_tot.sum()
cl["mean_gCm2"] = cl.NEP_c_tot * 1e3 / cl.km2_valid
cl["signed_gC_per_kg"] = cl.NEP_c_tot / cl.ET_c_tot; cl["pos_gC_per_kg"] = cl.NEP_c_pos / cl.ET_c_tot
P(cl[["area_%", "signed_%", "pos_%", "ETc_%", "mean_gCm2", "signed_gC_per_kg", "pos_gC_per_kg"]].round(2).to_string())
cl.to_csv(V / "v7_class_pooled.csv")
# per-city class signed vs positive water efficiency (g C per kg water), cities with class >= 1 %
P("-- city medians of class carbon per water (g C per kg ET_c), cities with class >= 1% of area")
rows = []
for cid, d in k.groupby("city_id"):
    km = d.km2.sum()
    for _, r in d.iterrows():
        if r.km2 / km >= 0.01 and r.ET_c_tot > 0:
            rows.append({"city_id": cid, "cls": r.cls, "signed": r.NEP_c_tot / r.ET_c_tot, "pos": r.NEP_c_pos / r.ET_c_tot})
cw = pd.DataFrame(rows); P(cw.groupby("cls")[["signed", "pos"]].median().round(2).to_string())

# ------------------------------------------------------------------ C land-cover-free
P("\n== C  land-cover-free models (40-city subset)")
cv = pd.read_csv(D / "models" / "noLC" / "noLC_cv.csv"); P(cv.round(3).to_string(index=False))
nlp = NL / "city_class_period.csv"
if nlp.exists():
    sub = pd.read_csv(NL / "subset.csv").city_id.tolist()
    def from10(p):
        p = p[p.period == "all"].rename(columns=lambda c: c.replace("_tot_GgC", "_tot").replace("_pos_GgC", "_pos"))
        return city_tab(p, ["NEP_ml", "NEP_c", "NEP_med"])
    base = from10(pd.read_csv(A / "city_class_period.csv").query("city_id in @sub"))
    nolc = from10(pd.read_csv(nlp))
    for v in ["NEP_ml", "NEP_c", "NEP_med"]:
        x, y = base[f"ratio_{v}"], nolc[f"ratio_{v}"]
        P(f"{v}: tree ratio median LC {x.median():.2f} -> noLC {y.median():.2f}; >1 {(x > 1).sum()} -> {(y > 1).sum()} of {len(x)};"
          f" rho {stats.spearmanr(x, y.reindex(x.index))[0]:.2f}; total TgC {base[f'{v}_TgC'].sum():.2f} -> {nolc[f'{v}_TgC'].sum():.2f};"
          f" city NEP median {base[f'{v}_gCm2'].median():.0f} -> {nolc[f'{v}_gCm2'].median():.0f}; net sources {(base[f'{v}_TgC'] < 0).sum()} -> {(nolc[f'{v}_TgC'] < 0).sum()}")
    pc = pd.read_csv(nlp).query("period == 'all'"); pb = pd.read_csv(A / "city_class_period.csv").query("period == 'all' and city_id in @sub")
    for nm, p in [("LC", pb), ("noLC", pc)]:
        q = p.groupby("cls")[["km2", "NEP_c_tot_GgC", "NEP_ml_tot_GgC", "GPP_tot_GgC", "GPP_n", "NEP_c_n"]].sum()
        P(f"{nm} class mean NEP_c / NEP_ml / GPP (g C m-2 yr-1, valid area): " + "; ".join(
            f"{c} {q.loc[c, 'NEP_c_tot_GgC'] * 1e3 / q.loc[c, 'km2']:.0f}/{q.loc[c, 'NEP_ml_tot_GgC'] * 1e3 / q.loc[c, 'km2']:.0f}/{q.loc[c, 'GPP_tot_GgC'] * 1e3 / q.loc[c, 'km2']:.0f}"
            for c in ["trees", "grass", "crops", "shrub", "built"] if c in q.index))
    j = base.add_suffix("_LC").join(nolc.add_suffix("_noLC")); j.to_csv(V / "v7_noLC_city.csv")
    tn = NL / "city_transition.csv"
else:
    P("noLC summary not available yet"); tn = None

# ------------------------------------------------------------------ D carbon-water
P("\n== D  carbon-water audit")
tw = pd.read_csv(V / "v7_treewater.csv").set_index("city_id")
cwm = m.join(tw).join(soc[["P_imerg"]])
sel = cwm.tree_area >= 0.01
cwm["cw_capped"] = cwm.tree_pos_NEP_c / cwm.tshare_ET_c; cwm["cw_uncapped"] = cwm.tree_pos_NEP_c / cwm.tshare_ET
for c, lab in [("cw_capped", "ET_c"), ("cw_uncapped", "ET (uncapped)")]:
    x = cwm.loc[sel, c]
    for pn in ["P_imerg", "tree_P_imerg", "tree_P_era5"]:
        r, p = stats.spearmanr(x, cwm.loc[sel, pn])
        P(f"tree +NEP share / {lab} share: >1 in {(x > 1).sum()}/{sel.sum()}, median {x.median():.2f}; rho with {pn} {r:.2f} (P={p:.1g})")
dry = cwm[sel & (cwm.P_imerg < 500)]
P("cities with city IMERG P < 500 mm and trees >= 1%:", len(dry))
dd = dry[["P_imerg", "tree_P_imerg", "tree_P_era5", "tree_ET", "tree_ET_c", "years_ET_gt_P_imerg", "years_ET_gt_P_era5"]].copy()
dd["ratio_imerg"] = dd.tree_ET_c / dd.tree_P_imerg; dd["ratio_era5"] = dd.tree_ET_c / dd.tree_P_era5
P(dd.round(2).to_string())
P("tree ET_c > tree-pixel P: IMERG %d/%d, ERA5-Land %d/%d; median ratio IMERG %.2f ERA5 %.2f; years with tree ET > P: median %d (IMERG), %d (ERA5)" % (
    (dd.ratio_imerg > 1).sum(), len(dd), (dd.ratio_era5 > 1).sum(), len(dd), dd.ratio_imerg.median(), dd.ratio_era5.median(),
    dd.years_ET_gt_P_imerg.median(), dd.years_ET_gt_P_era5.median()))
# all cities: where does tree ET exceed tree-pixel P (both products)
both = sel & (cwm.tree_ET_c > cwm.tree_P_imerg) & (cwm.tree_ET_c > cwm.tree_P_era5)
P("all cities with trees >=1%%: tree ET_c > tree-pixel P in IMERG %d, ERA5 %d, both %d" % (
    (sel & (cwm.tree_ET_c > cwm.tree_P_imerg)).sum(), (sel & (cwm.tree_ET_c > cwm.tree_P_era5)).sum(), both.sum()))
for c in ["Luxor_Egypt", "Cairo_Egypt"]:
    if c in tw.index:
        r = tw.loc[c]; P(f"{c}: city ET {r.city_ET:.0f} ET_c {r.city_ET_c:.0f} mm; P IMERG {r.city_P_imerg:.1f} ERA5 {r.city_P_era5:.1f} mm")
cwm.to_csv(V / "v7_carbon_water_city.csv")

# ------------------------------------------------------------------ E transitions
P("\n== E  transitions (dNEP identical for all level choices; adjusted by unchanged pixels of the same initial class)")
NAT = ["trees", "grass", "shrub"]
def path(f, to):
    if to == "built" and f in VEGC: return "vegetation->built"
    if to == "built" and f != "built": return "other->built"
    if to in NAT and f in ["built", "bare", "water", "crops", "snow", "flooded"]: return "greening"
    if f in VEGC and to == "bare": return "clearing (veg->bare)"
    if f in NAT and to == "crops": return "agricultural expansion"
    if f == "crops" and to in NAT: return "agricultural abandonment"
    if to in ["water", "flooded"] or f in ["water", "flooded"]: return "inundation/water change"
    return "other"
def trans(t, nmin=50):
    t = t.copy()
    same = t[t["from"] == t["to"]].set_index(["city_id", "from"])
    ref = (same.dNEP_sum / same.n_valid).rename("ref"); refs = (same.slope_sum / same.n_slope).rename("ref_s")
    tc = t[t["from"] != t["to"]].join(ref, on=["city_id", "from"]).join(refs, on=["city_id", "from"])
    tc["path"] = [path(f, to) for f, to in zip(tc["from"], tc["to"])]
    tc["adj_sum"] = tc.dNEP_sum - tc.n_valid * tc.ref
    tc["adj_pers_sum"] = tc.dNEP_pers_sum - tc.n_pers * tc.ref
    tc["pre_sum"] = tc.slope_sum - tc.n_slope * tc.ref_s
    rows = []
    for pth, d in tc.groupby("path"):
        cityv = d.groupby("city_id")[["adj_sum", "n_valid", "adj_pers_sum", "n_pers", "pre_sum", "n_slope"]].sum()
        ce = cityv[cityv.n_valid >= nmin]; cp = cityv[cityv.n_pers >= nmin]; cs = cityv[cityv.n_slope >= nmin]
        a = ce.adj_sum / ce.n_valid; ap = cp.adj_pers_sum / cp.n_pers; pre = cs.pre_sum / cs.n_slope
        rows.append({"path": pth, "km2_mapped": d.km2.sum(), "km2_valid": d.km2_valid.sum(), "km2_pers": d.km2_pers.sum(),
                     "n_city": len(ce), "adj_mean": d.adj_sum.sum() / d.n_valid.sum(), "adj_city_median": a.median(),
                     "share_neg": (a < 0).mean(), "share_pos": (a > 0).mean(),
                     "n_city_pers": len(cp), "adj_pers_mean": d.adj_pers_sum.sum() / max(d.n_pers.sum(), 1), "share_neg_pers": (ap < 0).mean(),
                     "pretrend_mean_per_yr": d.pre_sum.sum() / max(d.n_slope.sum(), 1), "pretrend_city_median": pre.median()})
    return pd.DataFrame(rows).set_index("path").sort_values("km2_mapped", ascending=False), tc
tt, tcv = trans(pd.read_csv(V / "v7_transition.csv"))
P(tt.round(2).to_string()); tt.to_csv(V / "v7_pathways.csv")
same_all = pd.read_csv(V / "v7_transition.csv"); ch = same_all[same_all["from"] != same_all["to"]].groupby("city_id").km2.sum() / same_all.groupby("city_id").km2.sum()
P("changed mapped area per city median %.1f%%" % (100 * ch.median()))
if tn is not None and tn.exists():
    # land-cover-free check from the step-10 transition table of the noLC subset (dNEP = NEP_ml mean change)
    def from10t(t):
        t = t.copy(); t["n_valid"] = t.NEP_ml_n; t["dNEP_sum"] = t.NEP_ml_mean * t.NEP_ml_n
        t["km2_valid"] = t.km2; t["km2_pers"] = 0; t["n_pers"] = 0; t["dNEP_pers_sum"] = 0; t["n_slope"] = 0; t["slope_sum"] = 0
        return trans(t)[0]
    sub = pd.read_csv(NL / "subset.csv").city_id.tolist()
    a = from10t(pd.read_csv(A / "city_transition.csv").query("city_id in @sub")); b = from10t(pd.read_csv(tn))
    P("-- 40-city subset, with vs without land cover in the models (adjusted dNEP, g C m-2 yr-1; share of cities negative)")
    P(a[["n_city", "adj_mean", "share_neg"]].join(b[["adj_mean", "share_neg"]], rsuffix="_noLC").round(2).to_string())
    a.join(b, rsuffix="_noLC").to_csv(V / "v7_pathways_noLC.csv")

# ------------------------------------------------------------------ F composition regression
P("\n== F  composition regression (city NEP_c, g C m-2 yr-1)")
r = soc[["green_frac", "tree_frac", "NEP_c_gCm2", "region", "KG"]].copy()
r = r.join(m[["NEP_c_gCm2"]], rsuffix="_v7"); r["NEP"] = r.NEP_c_gCm2
r["tshare"] = r.tree_frac / r.green_frac; r["G"] = r.green_frac
r = r.join(cwm[["P_imerg"]]); r["logP"] = np.log(r.P_imerg)
r["KG2"] = r.KG.replace({"E": "C"})
r = r.dropna(subset=["NEP", "G", "tshare"])
fits = {"G": "NEP ~ G", "G+T": "NEP ~ G + tshare", "G+T+KG": "NEP ~ G + tshare + C(KG2)",
        "G+T+KG+region": "NEP ~ G + tshare + C(KG2) + C(region)", "G+T+KG+region+logP": "NEP ~ G + tshare + C(KG2) + C(region) + logP",
        "G+KG+region+logP": "NEP ~ G + C(KG2) + C(region) + logP"}
res = {}
for nm, f in fits.items():
    fit = smf.ols(f, r).fit(cov_type="HC3"); res[nm] = fit
    ci = fit.conf_int().loc["tshare"].values * 0.6 if "tshare" in f else [np.nan, np.nan]
    P(f"{nm:22s} R2 {fit.rsquared:.3f} adjR2 {fit.rsquared_adj:.3f}" + (
        f" | tshare coef {fit.params.tshare:.0f} (P={fit.pvalues.tshare:.2g}); 80%-20% contrast {0.6 * fit.params.tshare:.0f} [95% CI {ci[0]:.0f}, {ci[1]:.0f}]" if "tshare" in f else ""))
# city bootstrap of the contrast in the full model
b = []
for _ in range(1000):
    s = r.sample(len(r), replace=True, random_state=int(rng.integers(1e9)))
    try: b.append(0.6 * smf.ols(fits["G+T+KG+region+logP"], s).fit().params.tshare)
    except Exception: pass
P("bootstrap (cities) contrast, full model: median %.0f, 95%% %.0f to %.0f" % tuple(np.percentile(b, [50, 2.5, 97.5])))
# leave-one-region-out CV: does the tree share add predictive skill?
def lro(f):
    pred = pd.Series(np.nan, r.index)
    for reg in r.region.unique():
        tr_, te = r[r.region != reg], r[r.region == reg]
        ff = f.replace(" + C(region)", "")
        fit = smf.ols(ff, tr_).fit(); pred[te.index] = fit.predict(te)
    return 1 - ((r.NEP - pred) ** 2).sum() / ((r.NEP - r.NEP.mean()) ** 2).sum()
for nm in ["G", "G+T", "G+KG+region+logP", "G+T+KG+region+logP"]:
    P(f"leave-one-region-out CV R2 {nm:22s} {lro(fits[nm]):.3f}")
# added-variable data for Fig. 2c (full model)
ctrl = "G + C(KG2) + C(region) + logP"
ry = smf.ols("NEP ~ " + ctrl, r).fit().resid; rx = smf.ols("tshare ~ " + ctrl, r).fit().resid
pd.DataFrame({"res_NEP": ry, "res_tshare": rx, "KG": r.KG, "region": r.region}).to_csv(V / "v7_added_variable.csv")
P("added-variable slope %.0f (equals full-model coefficient %.0f)" % (np.polyfit(rx, ry, 1)[0], res["G+T+KG+region+logP"].params.tshare))

# ------------------------------------------------------------------ G towers
P("\n== G  towers (500 m)")
tm = pd.read_csv(A / "tower_monthly.csv"); tm = tm[tm.radius == 500].copy()
tm["month"] = pd.to_datetime(tm.m).dt.month; tm["year"] = pd.to_datetime(tm.m).dt.year
rows = []
for (grp, var, obs, mod) in [("vegetated", "NEE", "NEE", "NEE_mod"), ("vegetated", "NEE_c", "NEE", "NEE_c_mod"),
                             ("vegetated", "ET", "ET", "ET_mod"), ("urban", "ET", "ET", "ET_mod"), ("urban", "NEE", "NEE", "NEE_mod")]:
    d = tm[(tm.group == grp)].dropna(subset=[obs, mod])
    st = d.groupby("site").agg(n=(obs, "size"), o=(obs, "mean"), p=(mod, "mean"))
    st = st[st.n >= 6]; d = d[d.site.isin(st.index)]
    an = d.assign(oa=d[obs] - d.groupby("site")[obs].transform("mean"), pa=d[mod] - d.groupby("site")[mod].transform("mean"))
    pooled_r = stats.pearsonr(d[obs], d[mod])[0]; anom_r = stats.pearsonr(an.oa, an.pa)[0]
    sm_r = stats.pearsonr(st.o, st.p)[0] if len(st) > 2 else np.nan
    site_bias = st.p - st.o; site_rmse = d.groupby("site").apply(lambda e: np.sqrt(((e[mod] - e[obs]) ** 2).mean()), include_groups=False)
    rows.append({"group": grp, "var": var, "n_sites": len(st), "n_months": len(d), "r_pooled": pooled_r, "r_within_site": anom_r,
                 "r_site_means": sm_r, "bias_pooled": (d[mod] - d[obs]).mean(), "bias_site_median": site_bias.median(),
                 "bias_site_min": site_bias.min(), "bias_site_max": site_bias.max(), "rmse_site_median": site_rmse.median(),
                 "sites_negative_bias": int((site_bias < 0).sum())})
gt = pd.DataFrame(rows); P(gt.round(2).to_string(index=False)); gt.to_csv(V / "v7_tower_skill.csv", index=False)
cov = tm.groupby(["site", "group", "cover"]).agg(n_NEE=("NEE", "count"), n_ET=("ET", "count"), trees=("frac_trees", "first"), built=("frac_built", "first"))
P(cov.to_string())
P("sites with NEE months: %d, with ET months: %d" % ((cov.n_NEE > 0).sum(), (cov.n_ET > 0).sum()))

# ------------------------------------------------------------------ H consistency
P("\n== H  consistency")
P("UCDB polygon area (GC_UCA_KM2_2025) sum %.0f km2; mapped 30-m pixel area sum %.0f km2" % (cities.GC_UCA_KM2_2025.sum(), k.km2.sum()))
h = pd.read_csv(D / "harmonize_summary_all.csv"); P("HLS-MCD43C4 r median %.3f IQR %.3f-%.3f (n=%d fitted)" % (h.r.median(), h.r.quantile(.25), h.r.quantile(.75), len(h)))
pc = (m.NEP_c_TgC * 1e9 / soc.pop_mean.reindex(m.index))       # kg C per person per yr
P("per-capita NEP from the city totals: median %.1f IQR %.1f-%.1f kg C/person/yr; net loss in %d cities (same as total NEP: %d)" % (
    pc.median(), pc.quantile(.25), pc.quantile(.75), (pc < 0).sum(), (m.NEP_c_TgC < 0).sum()))
pd.DataFrame({"pc_kgC": pc}).to_csv(V / "v7_percapita.csv")
z = pd.read_csv(A / "results_zone.csv", index_col=0); P("periphery > centre NEP_c in %d/%d" % ((z.NEP_c_gCm2_periph > z.NEP_c_gCm2_centre).sum(), len(z)))
(V / "v7_numbers.txt").write_text("\n".join(out), encoding="utf-8")

# ------------------------------------------------------------------ E2 strict transitions (step 16 --strict)
SP = A / "v7s" / "v7_transition.csv"
if SP.exists():
    t = pd.read_csv(SP)
    same = t[t["from"] == t["to"]].set_index(["city_id", "from"])
    ref = (same.dNEP_sum / same.n_valid).rename("ref"); refs = (same.slope_sum / same.n_slope).rename("ref_s")
    tc = t[t["from"] != t["to"]].join(ref, on=["city_id", "from"]).join(refs, on=["city_id", "from"])
    tc["path"] = [path(f, to) for f, to in zip(tc["from"], tc["to"])]
    tc["adj_s"] = tc.dNEP_strict_sum - tc.n_strict * tc.ref; tc["pre_s"] = tc.slope_strict_sum - tc.n_strict_slope * tc.ref_s
    rows = []
    for pth, d in tc.groupby("path"):
        cv_ = d.groupby("city_id")[["adj_s", "n_strict"]].sum(); cv_ = cv_[cv_.n_strict >= 50]; a_ = cv_.adj_s / cv_.n_strict
        rows.append({"path": pth, "km2_strict": d.km2_strict.sum(), "n_city_strict": len(cv_), "adj_strict_mean": d.adj_s.sum() / max(d.n_strict.sum(), 1),
                     "share_neg_strict": (a_ < 0).mean(), "pre_strict_mean": d.pre_s.sum() / max(d.n_strict_slope.sum(), 1)})
    ss = pd.DataFrame(rows).set_index("path"); ss.to_csv(A / "v7s" / "v7_pathways_strict.csv")
    P("\n== E2  strict transitions (label fixed in all 10 years apart from one change between 2020 and 2021)"); P(ss.round(2).to_string())
    (V / "v7_numbers.txt").write_text("\n".join(out), encoding="utf-8")
