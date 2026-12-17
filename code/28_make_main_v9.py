r"""Build manuscript_git/sn-article_v9.tex from sn-article_v8.tex (never overwrites v8) for the third Codex check.
All new numbers are read from the review package (release_v9/source_data, step 27).
Changes: abstract (full-sample vs 40-city PFT result, dry-city selection criteria, model-conditional wording);
dry-city paragraph from the single table v9_dry.csv (Kabul in both sets, joint scenario test); signed vs positive
carbon per water attributed to the constraint; tower radius statement (pooled vs site-mean r); fold-calibrated
constraint with the forest-site bias trade-off; precipitation-product discrepancy specified; fixed 365-day calendar
stated and quantified (step 24); review package in Statistics and availability statements; Figures/v9, SI v9.
"""
import re
from pathlib import Path
import pandas as pd

G = Path(r"D:\publications\urban_sust\manuscript_git")
SRC = Path(r"D:\publications\urban_sust\release_v9\source_data")
A = SRC / "analysis"; V9 = A / "v9"
s = (G / "sn-article_v8.tex").read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    assert old in s, old[:100]
    s = s.replace(old, new, count)


def neg(x, fmt="{:.2f}"): return fmt.format(x).replace("-", "$-$")


WORDS = "zero one two three four five six seven eight nine ten".split()
def w(n, cap=False):
    n = int(n); t_ = WORDS[n] if n <= 10 else str(n)
    return t_.capitalize() if cap else t_


d = pd.read_csv(V9 / "v9_dry.csv", index_col=0); I, E = d[d.elig_imerg], d[d.elig_era5]
er = pd.read_csv(A / "v8" / "dry_city_error.csv").iloc[0]
cw = pd.read_csv(V9 / "v9_carbon_water_class.csv")
g = lambda model, cls, scope, col: cw[(cw.model == model) & (cw.cls == cls) & (cw.scope == scope)][col].iloc[0]
fc = pd.read_csv(A / "v8" / "fold_prior_cv.csv").set_index(["group", "variant"])
av, ac, tv, tc = (fc.loc[k] for k in [("all vegetated", "ml"), ("all vegetated", "c_fold"), ("trees", "ml"), ("trees", "c_fold")])
cal = pd.read_csv(V9 / "calendar_city.csv").pivot(index="city_id", columns="calendar")
rd = lambda v, c: 100 * (cal[v][c] - cal[v]["fixed"]) / cal[v]["fixed"].abs()
mrate = lambda c: ((cal['NEP_c_tot'][c] - cal['NEP_c_tot']['fixed']) * 1e3 / cal['mapped_km2']['fixed']).abs().max()
cwc = pd.read_csv(A / "v7" / "v7_carbon_water_city.csv")
q = pd.concat([cwc.city_P_imerg / cwc.city_P_era5, cwc.city_P_era5 / cwc.city_P_imerg], axis=1).max(axis=1)
ts = pd.read_csv(A / "v8" / "v8_tower_samples.csv")
tq = ts[(ts.group == "vegetated") & (ts["var"] == "NEE") & (ts["sample"] == ">= 6 months")].set_index("radius_m")
def names(S):
    l_ = sorted(S["name"], key=lambda x: x.replace("Ü", "U"))
    return l_[0] if len(l_) == 1 else ", ".join(l_[:-1]) + " and " + l_[-1]
tex = lambda x: x.replace("Ürümqi", "\\\"Ur\\\"umqi")

# ---------------- header, versions
rep("% for all displays (step 22), verified dataset citations. Text built by code/v4/23_make_main_v8.py.",
    "% for all displays (step 22), verified dataset citations. Text built by code/v4/23_make_main_v8.py.\n"
    "% v9 (2026-12-08): third Codex check: one dry-city table (step 26), calendar check (24), worked LE->ET and missing-month\n"
    "% examples (25), fold-calibration and tower wording, local review package (27). Text built by code/v4/28_make_main_v9.py.")
rep("\\externaldocument[SI-]{supplementary_v8}", "\\externaldocument[SI-]{supplementary_v9}")
s = s.replace("Figures/v8/", "Figures/v9/")

# ---------------- abstract
rep("In the primary scenario, trees covered a median 8\\% of mapped area but supplied 27\\% of positive NEP, more than their area share in every city (median 3.3-fold); alternative constraints and models without plant functional type gave 2.4--3.7-fold, with the contrast in at least 223 cities. Trees' share of positive NEP exceeded their share of ET in 223 of 226 cities. In nine cities with satellite rainfall below 500\\,mm, modelled tree ET exceeded rainfall under both precipitation products, a scenario no dry-city tower can yet test.",
    "In the primary scenario, trees covered a median 8\\% of mapped area but supplied 27\\% of positive NEP, more than their area share in every city (median 3.3-fold); the four tested long-term levels gave 2.4--3.7-fold (at least 223 cities), and models without plant functional type gave 2.7-fold rather than 3.4-fold in 40 cities. Trees' share of positive NEP exceeded their share of ET in 223 of 226 cities. In nine cities with city-mean satellite rainfall below 500\\,mm and at least 1\\% tree cover, modelled tree ET exceeded rainfall under both precipitation products, an untested model scenario.")

for a, b in [("Urban greening is usually planned by area rather than by carbon gain or water use.", "Urban greening is usually planned by area, not by carbon gain or water use."),
             ("We modelled monthly 30-m net ecosystem production", "We modelled 30-m net ecosystem production"),
             ("using flux-tower-trained models with long-term NEP constrained by forest-plot and flux-tower ratios.", "using flux-tower-trained models with a constrained long-term NEP level."),
             ("and models without plant functional type gave 2.7-fold rather than 3.4-fold in 40 cities.", "and removing plant functional type gave 2.7- versus 3.4-fold in 40 cities.")]:
    rep(a, b)

# ---------------- results: totals conditional on the models
rep("biogenic NEP summed to 20.7\\,Tg\\,C\\,yr$^{-1}$ in the primary scenario.",
    "biogenic NEP summed to 20.7\\,Tg\\,C\\,yr$^{-1}$ in the primary scenario of the tested models.")

# ---------------- carbon per water
rep("for vegetation classes the positive and signed values are almost identical because their pixels are rarely sources.",
    "for vegetation classes the positive and signed values are identical by construction, because the constraint keeps the decadal mean NEP of "
    "every vegetated pixel positive. Without the constraint, pixels with negative mean NEP offset "
    f"{g('NEP_ml', 'trees', 'pooled', 'neg_offset_pct'):.1f}\\% of the positive NEP of trees, and trees gained a median of "
    f"{g('NEP_ml', 'trees', 'city median', 'signed_gC_per_kg'):.2f}\\,g\\,C of signed NEP per kg of water (Supplementary Note~\\ref{{SI-note:water}}).")

# ---------------- dry cities
i0 = s.index("In the driest cities, modelled tree evapotranspiration exceeded estimated rainfall.")
i1 = s.index("No eddy-covariance tower measures tree evapotranspiration in a dry city, so these exceedances are model scenarios.")
i1 += len("No eddy-covariance tower measures tree evapotranspiration in a dry city, so these exceedances are model scenarios.")
den = d.loc[d.elig_imerg & ~d.elig_era5].iloc[0]
new = (
    "In the driest cities, modelled tree evapotranspiration exceeded estimated rainfall. "
    f"{w(len(I), True)} cities had city-mean IMERG precipitation below 500\\,mm\\,yr$^{{-1}}$ and at least 1\\% tree cover ({tex(names(I))}). "
    "In all nine, mean ET$_c$ of tree pixels exceeded the precipitation at those pixels, by a median factor of "
    f"{I.factor_imerg.median():.1f} with IMERG and {I.factor_era5.median():.1f} with ERA5-Land precipitation (cap recomputed with ERA5-Land), in at least "
    f"{w(I.years_ETc_gt_P_imerg.min())} of the ten years, and for all six tested pairs of greenness thresholds of the cap with either product "
    "(Fig.~\\ref{fig-carbon_water}c; Supplementary Tables~\\ref{SI-tab:dry} and \\ref{SI-tab:dry_scen}). "
    f"The LE model overestimated annual ET at {int(er.n_sites)} dry, non-urban FLUXNET sites by a median of {100 * er.e_q50:.0f}\\% (75th percentile {100 * er.e_q75:.0f}\\%). "
    "As a scenario test rather than an error bound, we divided tree ET$_c$ by one plus this 75th-percentile overestimate: tree ET$_c$ at the main "
    f"thresholds still exceeded the wetter of the two precipitation estimates in {w(I.robust_main_e_q75.sum())} of the nine cities (not in {tex(names(I[~I.robust_main_e_q75]))}), "
    f"and the lowest of the twelve product and threshold scenarios did so in {w(I.robust_e_q75.sum())} ({tex(names(I[I.robust_e_q75]))}). "
    f"Selecting dry cities by ERA5-Land city-mean precipitation instead gave {len(E)} cities: {w(len(E[E.elig_imerg]))} of the nine (all but {den['name']}, "
    f"{den.city_P_era5:.0f}\\,mm in ERA5-Land) and {len(E[~E.elig_imerg])} others; at the main thresholds tree ET$_c$ exceeded rainfall in "
    f"{int((E['ETc_era5_0.10_0.50'] > E.tree_P_era5).sum())} of them with ERA5-Land and {int((E['ETc_imerg_0.10_0.50'] > E.tree_P_imerg).sum())} with IMERG precipitation. "
    "No eddy-covariance tower measures tree evapotranspiration in a dry city, so these exceedances are model scenarios that depend on the tested "
    "ET model and precipitation products.")
s = s[:i0] + new + s[i1:]
rep("\\textbf{c}, Mean ET$_c$ of tree pixels against precipitation at tree pixels (filled, GPM IMERG V07; open, ERA5-Land, for cities below 500\\,mm); the dashed line marks ET equal to precipitation and the dotted line 500\\,mm, and the nine cities below 500\\,mm are labelled; vertical bars span tree ET$_c$ over six pairs of greenness thresholds of the cap, with the lower end further reduced by the 75th-percentile ET overestimate at dry FLUXNET sites (Supplementary Table~\\ref{SI-tab:dry}).",
    "\\textbf{c}, Mean ET$_c$ of tree pixels against precipitation at tree pixels (filled, GPM IMERG V07; open, ERA5-Land, for the labelled cities); the dashed line marks ET equal to precipitation and the dotted line 500\\,mm. Labelled: the nine cities with city-mean IMERG precipitation below 500\\,mm and at least 1\\% tree cover; vertical bars span tree ET$_c$ over both cap products and six pairs of greenness thresholds, with the lower end further divided by one plus the 75th-percentile ET overestimate at dry FLUXNET sites (Supplementary Tables~\\ref{SI-tab:dry} and \\ref{SI-tab:dry_scen}; one table gives all dry-city values).")

# ---------------- discussion of the dry result
rep("In nine IMERG-selected dry cities, modelled tree-pixel evapotranspiration exceeded estimated rainfall under both precipitation products and all tested cap thresholds.",
    "In nine IMERG-selected dry cities, modelled tree-pixel evapotranspiration exceeded estimated rainfall under both precipitation products and all "
    f"tested cap thresholds; when the ET overestimate at dry FLUXNET sites was also allowed for, it did so in {w(I.robust_e_q75.sum())} to "
    f"{w(I.robust_main_e_q75.sum())} of them.")

# ---------------- towers and fold-calibrated constraint
rep("Statistics at 250 and 1{,}000\\,m were within 0.03 in correlation of those at 500\\,m (Supplementary Table~\\ref{SI-tab:tower_samples}).",
    "Pooled correlations at 250 and 1{,}000\\,m were within 0.03 of those at 500\\,m, whereas correlations of site means varied more (constrained "
    f"NEE at the seven vegetated towers: {neg(tq.loc[250, 'r_site_means'])}, {neg(tq.loc[500, 'r_site_means'])} and {neg(tq.loc[1000, 'r_site_means'])}; "
    "Supplementary Table~\\ref{SI-tab:tower_samples}).")
rep("the constraint reduced the error of held-out site-mean NEP from 256 to 243\\,g\\,C\\,m$^{-2}$\\,yr$^{-1}$ (root-mean-square) and raised the explained variance of site means from 4\\% to 13\\% (Supplementary Table~\\ref{SI-tab:fold_prior}).",
    f"the constraint reduced the error of held-out site-mean NEP from {av.RMSE:.0f} to {ac.RMSE:.0f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ (root-mean-square) and raised the "
    f"explained variance of site means from {100 * av.R2:.0f}\\% to {100 * ac.R2:.0f}\\%, but moved the mean bias from ${av.bias:.0f}$ to ${ac.bias:.0f}$; at forest sites "
    f"it reduced the error from {tv.RMSE:.0f} to {tc.RMSE:.0f} but made the bias more negative (${tv.bias:.0f}$ to ${tc.bias:.0f}$), which lowers rather than "
    "raises the tree contribution relative to the unconstrained scenario (Supplementary Table~\\ref{SI-tab:fold_prior}).")
rep("In these tests the constraint left monthly skill unchanged and reduced the site-mean RMSE from 256 to 243\\,g\\,C\\,m$^{-2}$\\,yr$^{-1}$ over 515 held-out vegetated sites; ranges from all sites gave 243.",
    "The bounds were applied to the GPP predicted for each held-out site by the GPP model of the same fold, as in the maps, and the ForC tree ranges "
    f"were the same in every fold. In these tests the constraint left monthly skill unchanged and reduced the site-mean RMSE from {av.RMSE:.0f} to "
    f"{ac.RMSE:.0f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ over {int(av.n_sites)} held-out vegetated sites (ranges from all sites gave 243), while the mean bias "
    f"moved from ${av.bias:.0f}$ to ${ac.bias:.0f}$ overall and from ${tv.bias:.0f}$ to ${tc.bias:.0f}$ at {int(tv.n_sites)} forest sites. We kept the "
    "ForC ranges for trees because they are independent of the flux-model training data, and report the unconstrained model, which has the "
    "smaller forest bias and a larger tree contribution, as a scenario.")

# ---------------- limitations
rep("which we addressed with ratio constraints that improved held-out site means only modestly;",
    "which we addressed with ratio constraints that improved held-out site means only modestly and made the forest-site bias more negative;")
rep("and on precipitation products that differ by up to a factor of two in some cities,",
    f"and on precipitation products whose city means differ by more than a factor of two in {int((q > 2).sum())} of the 254 cities "
    f"(up to {q.max():.1f}-fold in {cwc.city_id[q.idxmax()].split('_')[0]}),")

# ---------------- methods: calendar, dry definition, statistics, availability
rep("a pixel-year required at least nine valid months, so for 9--11 valid months the missing months take the day-weighted mean of the valid ones.",
    "a pixel-year required at least nine valid months, so for 9--11 valid months the missing months take the day-weighted mean of the valid ones. "
    "The $d_m$ are those of a common (non-leap) year in every year, so annual values are per 365-day year; with the actual month lengths "
    f"city NEP changed by at most {mrate('actual'):.2f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ and no reported value changed, whereas calendar-year totals "
    f"including the leap days would raise the pooled NEP by {100 * (cal['NEP_c_tot']['total'].sum() / cal['NEP_c_tot']['fixed'].sum() - 1):.2f}\\% "
    "(step 24; Supplementary Note~\\ref{SI-note:audit}).")
rep("A worked pixel-year and city, recomputed independently, are given in Supplementary Note~\\ref{SI-note:audit} (step 21).",
    "Worked examples of a pixel-year, of LE to ET, of a pixel-year with a missing month and of a city, recomputed independently, are given in "
    "Supplementary Note~\\ref{SI-note:audit} (steps 21 and 25).")
rep("and was divided by $1+e$, where $e$ is the 50th, 75th or 90th percentile of the relative error of held-out annual site-mean ET at the FLUXNET sites with less than 600\\,mm of annual precipitation (step 20).",
    "and was divided by $1+e$, where $e$ is the 50th, 75th or 90th percentile of the relative error of held-out annual site-mean ET at the FLUXNET sites with less than 600\\,mm of annual precipitation (step 20). "
    "Set membership uses the city means, and the exceedance compares tree-pixel ET$_c$ with the precipitation of the same product at the tree pixels; "
    "all values come from one table (step 26).")
rep("All figures, tables and numbers were regenerated from one frozen export of the analysis tables with a checksum manifest (step 22);",
    "All figures, tables and numbers were regenerated from one review package containing the code, the frozen analysis tables and a SHA-256 manifest (step 27);")
rep("Source data for all figures and tables are provided with this paper. The monthly 30-m flux grids and the frozen analysis export used for this version will be deposited at Zenodo before publication.",
    "Source data for all figures and tables are provided with this paper. The frozen analysis tables, their SHA-256 manifest and the Source Data "
    "form a review package that will be made available to the editors and reviewers; the package and the monthly 30-m flux grids will be deposited "
    "at Zenodo before publication.")
rep("The analysis code (pipeline steps 01--23) will be released on GitHub and archived on Zenodo before publication.",
    "The analysis code (pipeline steps 01--28), included in the review package, will be released on GitHub and archived on Zenodo before publication.")

# bibliography v9 = v8 with the brace-unbalanced booktitle of chen2016xgboost fixed (bibtex warning)
bib = (G / "sn-bibliography_v8.bib").read_text(encoding="utf-8")
assert "Proceedings of the 22nd {ACM SIGKDD} International" in bib
(G / "sn-bibliography_v9.bib").write_text(bib.replace("Proceedings of the 22nd {ACM SIGKDD} International", "Proceedings of the 22nd {ACM} {SIGKDD} International"), encoding="utf-8", newline="\n")
rep("\\bibliography{sn-bibliography_v8}", "\\bibliography{sn-bibliography_v9}")

assert "land-cover-free" not in "\n".join(l for l in s.splitlines() if not l.lstrip().startswith("%"))
assert not re.search(r"[\u3000-\u9fff]", s)
(G / "sn-article_v9.tex").write_text(s, encoding="utf-8", newline="\n")
a = re.search(r"\\abstract\{(.*?)\}\n", s, re.S).group(1)
print("wrote sn-article_v9.tex; abstract words", len(a.split()))
