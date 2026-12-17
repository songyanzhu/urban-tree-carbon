r"""Build manuscript_git/supplementary_v7.tex from supplementary_v6.tex plus the v7 tables (steps 14, 16, 17).
Never touches v5/v6 files. Run after 17_v7_numbers.py (and after the --strict pass of step 16)."""
import re
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd

G = Path(r"D:\publications\urban_sust\manuscript_git"); D = Path(r"D:\publications\urban_sust\data\v4"); V = D / "analysis" / "v7"
src = (G / "supplementary_v6.tex").read_text(encoding="utf-8")
s = src.replace("% Supplementary Information, v6 (2026-12-08), from supplementary.tex; rebuilt for the 254-city v4 analysis",
                "% Supplementary Information, v7 (2026-12-08), from supplementary_v6.tex; adds the sensitivity and audit analyses (code/v4 steps 14, 16, 17, 18)")
def rep(old, new, count=1):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, count)
def esc(x):
    return (str(x).replace("\\", "/").replace("&", "\\&").replace("%", "\\%").replace("_", " ").replace("#", "\\#"))
def fix(x):
    try:
        return x.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return x
def tex_table(cap, lab, cols, head, rows, size="small"):
    return ("\\begin{table}[h]\\centering\\" + size + "\n" + f"\\supptablecaption{{{cap[0]}}}{{{cap[1]}}}\\label{{{lab}}}\n"
            + f"\\begin{{tabular}}{{{cols}}}\\toprule {head}\\\\\\midrule\n" + "\n".join(r + "\\\\" for r in rows) + "\n\\bottomrule\\end{tabular}\\end{table}\n")

# ---------------- naming of scenarios (item 4)
for a, b in [("(upper bound)", "(unconstrained scenario)"), ("the lower-sensitivity estimate", "the median-ratio scenario"),
             ("the unconstrained model is therefore reported as an upper bound", "the unconstrained model is therefore reported as a separate scenario"),
             ("ET model estimate (upper bound)", "unconstrained model ET")]:
    s = s.replace(a, b)

# ---------------- item 10: harmonisation r
rep("Across cities the median correlation was 0.94 (interquartile range 0.91--0.96)", "Across cities the median correlation was 0.945 (interquartile range 0.908--0.964)")

# ---------------- item 7: mask
mk = pd.read_csv(V / "v7_mask_by_class.csv", index_col=0)
order = ["trees", "grass", "crops", "shrub", "flooded", "built", "bare", "water", "snow"]
rows = [f"{k.capitalize()} & {mk.loc[k, 'km2']:,.0f} & {mk.loc[k, 'km2_valid']:,.0f} & {mk.loc[k, 'valid_%']:.1f} & {mk.loc[k, 'pixyear_pred_%']:.1f}".replace(",", "{,}") for k in order]
rows.append(f"All & {mk.km2.sum():,.0f} & {mk.km2_valid.sum():,.0f} & {100 * mk.km2_valid.sum() / mk.km2.sum():.1f} & ".replace(",", "{,}"))
mask_tab = tex_table(("Prediction mask by modal land-cover class.", "Classes are the modal Dynamic World label of 2016--2025. Mapped: area of the class inside the 254 urban-centre polygons. Valid: area with at least one predicted pixel-year and hence a valid 2016--2025 mean. Pixel-years: share of the class's pixel-years that were predicted (annual label a vegetation class or built)."),
                     "tab:mask", "lrrrr", "Modal class & Mapped (km$^2$) & Valid (km$^2$) & Valid (\\%) & Pixel-years predicted (\\%)", rows)
rep("Water, bare ground and snow/ice were not predicted, as in UFLUX v3.8, which excludes IGBP 15--17. Built pixels are therefore predicted with the grassland response and their greenness; no urban site was in training.",
    "The mask is applied per year: a pixel-year is predicted when its annual label is a vegetation class or built, and pixel-years labelled water, bare ground or snow/ice are not predicted, as in UFLUX v3.8, which excludes IGBP 15--17. A pixel whose modal 2016--2025 class is water or bare ground therefore has a mean flux only from the years in which it carried another label (Supplementary Table~\\ref{tab:mask}); this is why bare ground and water appear with small flux shares in the main figures. All class means and shares use the area with a valid mean. Built pixels are predicted with the grassland response and their greenness; no urban site was in training.\n" + mask_tab)

# ---------------- item 1: level choices and land-cover-free models (new note after the priors table)
txt = (V / "v7_numbers.txt").read_text(encoding="utf-8")
lev = pd.read_csv(V / "v7_city_levels.csv", index_col=0)
cp = re.search(r"common prior q25/median/q75/n: \(([\d.]+), ([\d.]+), ([\d.]+), (\d+)\)", (D / "analysis" / "v7" / "run.log").read_text()) if (D / "analysis" / "v7" / "run.log").exists() else None
q25c, medc, q75c, nc = (0.047, 0.159, 0.263, 521) if cp is None else (float(cp.group(1)), float(cp.group(2)), float(cp.group(3)), int(cp.group(4)))
names = {"NEP_ml": "None (unconstrained model)", "NEP_com": f"Common vegetation range ({q25c:.3f}--{q75c:.3f})", "NEP_c": "Class-specific IQR (main)", "NEP_med": "Class-specific median"}
rows = []
for v, n in names.items():
    x = lev[f"ratio_{v}"]
    rows.append(f"{n} & {lev[f'{v}_TgC'].sum():.1f} & {lev[f'{v}_gCm2'].median():.0f} & {(lev[f'{v}_TgC'] < 0).sum()} & {x.median():.2f} & {(x > 1).sum()} & {100 * lev[f'tree_pos_{v}'].median():.1f}")
lev_tab = tex_table(("Sensitivity of the main results to the long-term NEP level.", "All 254 cities; classes by modal 2016--2025 label. Ratio: tree share of positive NEP divided by tree share of mapped area (city median and number of cities above one). The NEP changes between periods are identical in all four versions."),
                    "tab:levels", "lrrrrrr", "Level constraint & Total (Tg\\,C\\,yr$^{-1}$) & City median (g\\,C\\,m$^{-2}$\\,yr$^{-1}$) & Net sources & Tree ratio & Ratio $>1$ & Tree share of +NEP (\\%)", rows, size="footnotesize")
nl = V / "v7_noLC_city.csv"; nolc_tab = ""
if nl.exists():
    j = pd.read_csv(nl, index_col=0); rows = []
    for v, n in [("NEP_ml", "Unconstrained"), ("NEP_c", "Class IQR (main)"), ("NEP_med", "Class median")]:
        a_, b_ = j[f"ratio_{v}_LC"], j[f"ratio_{v}_noLC"]
        rows.append(f"{n} & {a_.median():.2f} & {b_.median():.2f} & {(a_ > 1).sum()}/{len(a_)} & {(b_ > 1).sum()}/{len(b_)} & {j[f'{v}_TgC_LC'].sum():.2f} & {j[f'{v}_TgC_noLC'].sum():.2f} & {(j[f'{v}_TgC_LC'] < 0).sum()} & {(j[f'{v}_TgC_noLC'] < 0).sum()}")
    nolc_tab = tex_table(("Models with and without land cover as a predictor (40-city subset).", "The GPP, NEE and LE models were retrained without the plant functional type (same site table, features, settings and folds) and the 40 cities were re-predicted for all ten years. Tree ratio: city median; Total: sum over the 40 cities (Tg\\,C\\,yr$^{-1}$); Sources: cities with negative NEP."),
                         "tab:noLC", "lrrrrrrrr", "Level & Ratio LC & Ratio no-LC & $>1$ LC & $>1$ no-LC & Total LC & Total no-LC & Sources LC & Sources no-LC", rows, size="footnotesize")
pn = V / "v7_pathways_noLC.csv"
if pn.exists():
    t_ = pd.read_csv(pn, index_col=0); rows = []
    for k, lb in [("vegetation->built", r"Vegetation$\rightarrow$built"), ("other->built", r"Bare or water$\rightarrow$built"), ("greening", "Greening"),
                  ("clearing (veg->bare)", "Clearing"), ("agricultural expansion", "Agricultural expansion"), ("inundation/water change", "Inundation/water change")]:
        r_ = t_.loc[k]
        rows.append(f"{lb} & {int(r_.n_city)} & {r_.adj_mean:.0f} & {100 * r_.share_neg:.0f} & {r_.adj_mean_noLC:.0f} & {100 * r_.share_neg_noLC:.0f}")
    nolc_tab += tex_table(("Transition-associated NEP changes with and without land cover in the models (40-city subset).", "Adjusted change of mean NEP (g\,C\,m$^{-2}$\,yr$^{-1}$, pixel mean) and share of cities with a negative city-mean change, from the step-10 transition tables of the same 40 cities."),
                          "tab:noLC_transitions", "lrrrrr", "Pathway & Cities & Adjusted LC & Neg. LC (\%) & Adjusted no-LC & Neg. no-LC (\%)", rows)
cv = pd.read_csv(D / "models" / "noLC" / "noLC_cv.csv").set_index("model")
note_lev = ("\\suppnote{Land cover, priors and the tree result}\\label{note:levels}\n"
            "Two model choices could produce the disproportionate contribution of trees by construction: the plant functional type that the flux models receive from the land-cover map, and the class-specific NEP/GPP ranges used to constrain the long-term level. We tested both. "
            f"First, the long-term level was recomputed with no constraint, with one common range for all vegetation classes (interquartile range of site-mean NEP/GPP across all {nc} non-urban FLUXNET training sites with at least 12 months and mean GPP above 0.3\\,g\\,C\\,m$^{{-2}}$\\,d$^{{-1}}$, {q25c:.3f}--{q75c:.3f}), with the class-specific ranges (main) and with the class medians (Supplementary Table~\\ref{{tab:levels}}). "
            "Second, all three flux models were retrained without the plant functional type and 40 cities, sampled in proportion to the climate mix of the 254 cities, were re-predicted (Supplementary Table~\\ref{tab:noLC}). "
            f"In leave-site-out cross-validation the land-cover-free models explained {100 * cv.loc['GPP_noLC', 'R2']:.0f}\\% of monthly GPP, {100 * cv.loc['NEE_noLC', 'R2']:.0f}\\% of monthly NEE (44\\% with land cover; site-mean $R^2$ {cv.loc['NEE_noLC', 'R2_site_mean']:.2f}) and {100 * cv.loc['LE_noLC', 'R2']:.0f}\\% of monthly LE (78\\%). "
            "The FLUXNET class ranges were computed from all training towers and were not refitted within cross-validation folds; they are independent of the urban towers used for evaluation but not of the training sites.\n" + lev_tab + nolc_tab)
anchor = "\\suppnote{Water-supply constraint and ET/P}"
rep(anchor, note_lev + anchor)

# ---------------- item 3: carbon-water audit
cw = pd.read_csv(V / "v7_carbon_water_city.csv", index_col=0)
nm = gpd.read_file(D / "cities_254.gpkg").set_index("city_id").GC_UCN_MAI_2025
dry = cw[(cw.tree_area >= 0.01) & (cw.P_imerg < 500)].sort_values("tree_P_imerg")
rows = [f"{esc(fix(nm[i]))} & {r.tree_P_imerg:.0f} & {r.tree_P_era5:.0f} & {r.tree_ET:.0f} & {r.tree_ET_c:.0f} & {r.tree_ET_c / r.tree_P_imerg:.2f} & {r.tree_ET_c / r.tree_P_era5:.2f} & {int(r.years_ET_gt_P_imerg)} & {int(r.years_ET_gt_P_era5)}" for i, r in dry.iterrows()]
dry_tab = tex_table(("Tree evapotranspiration and precipitation in the driest cities.", "Cities with IMERG precipitation below 500\\,mm\\,yr$^{-1}$ and at least 1\\% tree cover. $P$: area-weighted mean over tree pixels of the precipitation of their 0.05$^\\circ$ cells (IMERG V07 or ERA5-Land); ET: unconstrained model; ET$_c$: water-supply-constrained. Years: number of years in 2016--2025 in which mean tree-pixel ET exceeded tree-pixel $P$."),
                    "tab:dry", "lrrrrrrrr", "City & $P_{\\mathrm{IMERG}}$ & $P_{\\mathrm{ERA5}}$ & ET & ET$_c$ & ET$_c$/$P_{\\mathrm{IMERG}}$ & ET$_c$/$P_{\\mathrm{ERA5}}$ & Years (IMERG) & Years (ERA5)", rows, size="footnotesize")
sel = cw.tree_area >= 0.01
from scipy.stats import spearmanr
r1 = spearmanr(cw.loc[sel, "cw_uncapped"], cw.loc[sel, "tree_P_imerg"])[0]; r2 = spearmanr(cw.loc[sel, "cw_uncapped"], cw.loc[sel, "tree_P_era5"])[0]
audit = ("\n\\textbf{Audit of the carbon--water result.} The cap on non-vegetated ET could raise the tree carbon--water ratio by lowering ET elsewhere. With uncapped ET the tree share of positive NEP exceeded the tree share of ET in "
         f"{(cw.loc[sel, 'cw_uncapped'] > 1).sum()} of {sel.sum()} cities (capped: {(cw.loc[sel, 'cw_capped'] > 1).sum()}), and the ratio still declined with precipitation averaged over tree pixels (Spearman $\\rho={r1:.2f}$ with IMERG, ${r2:.2f}$ with ERA5-Land). "
         f"In all {len(dry)} dry cities tree-pixel ET$_c$ exceeded tree-pixel precipitation with both products, in at least {int(dry[['years_ET_gt_P_imerg', 'years_ET_gt_P_era5']].min().min())} of the 10 years (Supplementary Table~\\ref{{tab:dry}}). "
         "In Luxor and Cairo, city-domain precipitation is 5 and 36\\,mm\\,yr$^{-1}$, so ET/P values of 112 and 11 express an irrigated Nile valley water budget that the satellite and reanalysis precipitation cannot close; they are listed as water-budget discrepancies, not as estimates of irrigation, and both cities lie outside the precipitation range of the training towers.\n" + dry_tab)
anchor = "\\suppnote{Land-cover transition pathways}"
rep(anchor, audit + anchor)

# ---------------- item 5/7: transitions table
pw = pd.read_csv(V / "v7_pathways.csv", index_col=0)
st = V.parent / "v7s" / "v7_pathways_strict.csv"
rows = []
lab = {"vegetation->built": "Vegetation$\\rightarrow$built", "other->built": "Bare, water or snow$\\rightarrow$built", "greening": "Greening",
       "clearing (veg->bare)": "Clearing (vegetation$\\rightarrow$bare)", "agricultural expansion": "Agricultural expansion",
       "inundation/water change": "Inundation/water change", "other": "Other"}
sdf = pd.read_csv(st, index_col=0) if st.exists() else None
for k in ["vegetation->built", "other->built", "greening", "clearing (veg->bare)", "agricultural expansion", "inundation/water change", "other"]:
    r = pw.loc[k]
    extra = ""
    if sdf is not None and k in sdf.index:
        e = sdf.loc[k]; extra = f" & {e.km2_strict:.0f} & {e.adj_strict_mean:.0f} & {e.pre_strict_mean:+.1f}" if e.km2_strict > 0 else " & 0 & -- & --"
    else:
        extra = " & & &"
    rows.append(f"{lab[k]} & {r.km2_mapped:.0f} & {r.km2_valid:.0f} & {int(r.n_city)} & {r.adj_mean:.0f} & {r.adj_city_median:.0f} & {100 * r.share_neg:.0f} & {r.adj_pers_mean:.0f} & {r.pretrend_mean_per_yr:+.1f}" + extra)
new_pw = tex_table(("NEP changes by transition pathway.", "Mapped: area of the transition; Valid: area with valid NEP in both periods, used for all values. Adjusted: change of mean NEP (2021--2025 minus 2016--2020) minus the mean change of unchanged pixels of the same initial class in the same city, g\\,C\\,m$^{-2}$\\,yr$^{-1}$ (pixel mean over all cities, and median of city means for cities with at least 50 valid pixels). Neg.: share of these cities with a negative adjusted change. Persistent: label equal to the initial class in at least four of five years of 2016--2020 and to the final class in at least four of five years of 2021--2025. Pre-trend: adjusted 2016--2020 slope (g\\,C\\,m$^{-2}$\\,yr$^{-2}$). Strict: label fixed in all ten years except for the single change between 2020 and 2021 (area, adjusted change and 2016--2020 pre-trend)."),
                   "tab:pathways", "lrrrrrrrrrrr", "Pathway & Mapped & Valid & Cities & Adjusted & City median & Neg. (\\%) & Persistent & Pre-trend & Strict area & Strict adj. & Strict pre-trend", rows, size="scriptsize")
s = re.sub(r"\\begin\{table\}\[h\]\\centering\\small\n\\supptablecaption\{NEP changes by transition pathway\.\}.*?\\end\{table\}\n", lambda m_: new_pw, s, flags=re.S)
rep("\\emph{urbanisation}, any class to built;", "\\emph{vegetation to built}, trees, grass, crops, shrub or flooded vegetation to built; \\emph{bare or water to built}, other classes to built;")

# ---------------- item 6: composition regression
fx = [l for l in txt.splitlines() if l.startswith(("G ", "G+", "leave-one-region", "bootstrap"))]
reg = {}
for l in fx:
    m_ = re.match(r"(G[\w+]*)\s+R2 ([\d.]+) adjR2 ([\d.]+)(?: \| tshare coef (-?\d+) \(P=([\d.e-]+)\); 80%-20% contrast (-?\d+) \[95% CI (-?\d+), (-?\d+)\])?", l)
    if m_: reg[m_.group(1)] = m_.groups()[1:]
lro = {re.match(r"leave-one-region-out CV R2 (\S+)\s+([\d.-]+)", l).group(1): float(re.match(r"leave-one-region-out CV R2 (\S+)\s+([\d.-]+)", l).group(2)) for l in fx if l.startswith("leave")}
lbl = {"G": "Green-space fraction", "G+T": "+ tree share of green space", "G+T+KG": "+ K\\\"oppen group", "G+T+KG+region": "+ region", "G+T+KG+region+logP": "+ log precipitation", "G+KG+region+logP": "Full model without tree share"}
rows = []
for k, lb in lbl.items():
    r2_, ar2, coef, p_, con, lo, hi = reg[k]
    rows.append(f"{lb} & {float(r2_):.2f} & {lro.get(k, float('nan')):.2f} & " + (f"{con} [{lo}, {hi}] & {float(p_):.2g}" if coef else " & "))
rows = [r_.replace("nan", "") for r_ in rows]
comp_tab = tex_table(("City NEP and the composition of green space.", "Ordinary least squares across 254 cities, HC3 standard errors. Contrast: fitted NEP difference between cities whose green space is 80\\% and 20\\% trees at equal values of the other predictors (g\\,C\\,m$^{-2}$\\,yr$^{-1}$, 95\\% interval). CV: leave-one-region-out cross-validated $R^2$ (region effects omitted when predicting the held-out region)."),
                     "tab:composition", "lrrrr", "Model & $R^2$ & CV $R^2$ & Contrast & $P$", rows)
note_comp = ("\\suppnote{Composition of green space and city NEP}\\label{note:composition}\n"
             "Green-space fraction explained a fifth of the variance of city NEP and the tree share of green space added little; once K\\\"oppen group, region and precipitation were included the tree-share coefficient was close to zero (Supplementary Table~\\ref{tab:composition}), and the tree share did not improve leave-one-region-out predictions. "
             "The cross-city association between tree-dominated green space and higher NEP is therefore explained by climate and is not reported as a finding; the within-city contribution of trees (Supplementary Table~\\ref{tab:levels}) does not depend on this comparison.\n" + comp_tab)
anchor = "\\suppnote{Population and night-time lights}"
rep(anchor, note_comp + anchor)

# ---------------- item 2: tower skill table
ts = pd.read_csv(V / "v7_tower_skill.csv")
rows = [f"{r.group} & {r['var'].replace('NEE_c', 'NEE$_c$')} & {int(r.n_sites)} & {int(r.n_months)} & {r.r_pooled:.2f} & {r.r_within_site:.2f} & {r.r_site_means:.2f} & {r.bias_pooled:.2f} & {r.bias_site_median:.2f} [{r.bias_site_min:.2f}, {r.bias_site_max:.2f}] & {int(r.sites_negative_bias)}" for _, r in ts.iterrows()]
tw_tab = tex_table(("Seasonal and site-level skill at urban towers (500\\,m).", "Sites with at least six months. $r$ pooled: all site-months; $r$ within: after removing each site's mean (seasonal and interannual skill); $r$ sites: correlation of site means. Bias: pooled and median over sites [range] (model $-$ observed; NEE g\\,C\\,m$^{-2}$\\,d$^{-1}$, ET mm\\,d$^{-1}$); Neg.: sites with negative bias. Urban NEE observations include fossil-fuel and human emissions."),
                   "tab:tower_skill", "llrrrrrrrr", "Group & Flux & Sites & Months & $r$ pooled & $r$ within & $r$ sites & Bias & Site bias & Neg.", rows, size="scriptsize")
rep("\\begin{longtable}{llrrrrrrr}\n\\supptablecaption{Evaluation at urban eddy-covariance towers (500\\,m).}",
    tw_tab + "NEE was available at 20 towers and ET at 18 (DEHsb and DEStr report no ET). The modelled footprint is a 500-m circle; no footprint model was available for all towers, so footprint weighting could not be tested, and each site is weighted equally in the site-level metrics.\n\n\\begin{longtable}{llrrrrrrr}\n\\supptablecaption{Evaluation at urban eddy-covariance towers (500\\,m).}")

# ---------------- city table (items 9, 10): mapped area, unrounded shares
rc = pd.read_csv(D / "analysis" / "results_city.csv", index_col=0)
cities = gpd.read_file(D / "cities_254.gpkg").set_index("city_id")
tb = cities.join(lev[["tree_area", "tree_pos_NEP_c", "ratio_NEP_c", "NEP_c_gCm2"]]).join(rc[["km2", "ET_c_P"]]).sort_values("GC_POP_TOT_2025", ascending=False)
lines = []
for k, r in tb.iterrows():
    lines.append("%s & %s & %s & %.1f & %.0f & %.0f & %.2f & %.2f & %.2f & %.2f\\\\" % (esc(fix(r.GC_UCN_MAI_2025)), esc(fix(r.GC_CNT_GAD_2025)), r.KG, r.GC_POP_TOT_2025 / 1e6,
                 r.km2, r.NEP_c_gCm2, 100 * r.tree_area, 100 * r.tree_pos_NEP_c, r.ratio_NEP_c, r.ET_c_P))
i0 = s.index("\\begin{footnotesize}\\begin{longtable}{llcrrrrrr}"); i1 = s.index("\\bottomrule\\end{longtable}\\end{footnotesize}", i0)
hd = r"\toprule City & Country & K\"oppen & Pop. & Area & NEP & Trees area & Trees +NEP & Ratio & ET$_c$/$P$\\\midrule"
newcity = ("\\begin{footnotesize}\\begin{longtable}{llcrrrrrrr}\n"
           "\\supptablecaption{The 254 study cities.}{GHS-UCDB R2024A urban centres with at least two million inhabitants in 2025, ordered by population. Pop.: GHS-UCDB 2025 population (millions); Area: mapped 30-m pixel area inside the urban-centre polygon (km$^2$; total 208{,}437\\,km$^2$, compared with 207{,}944\\,km$^2$ summed from the GHS-UCDB attribute, which is computed on the 1-km GHSL grid); NEP: constrained biogenic NEP (g\\,C\\,m$^{-2}$\\,yr$^{-1}$, 2016--2025); trees: tree share of mapped area and of positive NEP (\\%) and their ratio; ET$_c$/$P$ with IMERG precipitation.}\\label{tab:city_list}\\\\\n"
           + hd + "\\endfirsthead\n" + hd + "\\endhead\n" + "\n".join(lines) + "\n")
s = s[:i0] + newcity + s[i1:]
# ---------------- Supplementary Figs. 1-5 (the v6 Extended Data figures; NC has no Extended Data)
figblk = (Path(__file__).parent / "si_v7_figures.tex").read_text(encoding="utf-8")
k = s.index("\\begin{footnotesize}\\begin{longtable}{llcrrrrrrr}")
s = s[:k] + figblk + s[k:]

# ---------------- scan for CJK and write
assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", s), "CJK characters found"
(G / "supplementary_v7.tex").write_text(s, encoding="utf-8", newline="\n")
print("wrote supplementary_v7.tex", len(s))
