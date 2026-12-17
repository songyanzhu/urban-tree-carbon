r"""Build manuscript_git/supplementary_v9.tex from the review package (step 27, release_v9/source_data).

1. The whole v8 SI chain (_make_si_v6 -> 18_make_si_v7 -> 18_make_si_v8) is re-run on the package; the result must be
   identical to the committed supplementary_v8.tex.
2. v9 changes (third Codex check):
   - dry cities: one table source (v9_dry.csv, step 26) for the text, Supplementary Table 10 (membership, city and
     tree-pixel rainfall of both products, main-threshold results) and the new scenario table (both cap products x six
     greenness thresholds, error-reduced lowest scenario); corrected set description (Kabul is in both sets)
   - fold calibration: what the maps, the PFT experiment and the held-out constraint test each used; tree-site bias
     trade-off and why it is kept
   - carbon per water: signed vs positive under the unconstrained model, offset by negative pixels
   - worked examples: fixed 365-day calendar stated and quantified (step 24), actual-calendar values for the 2020
     example, a worked LE -> ET example and a pixel-year with a missing month (step 25)
   - tower tables: flux variant labelled (constrained vs unconstrained), radius statement split into pooled and
     site-mean correlation
   - Supplementary Fig. 2c / Fig. 5 captions (without PFT; rainfall for the cap vs model drivers)
"""
import re, difflib, calendar
from pathlib import Path
import numpy as np, pandas as pd

CODE = Path(__file__).parent
G = Path(r"D:\publications\urban_sust\manuscript_git")
PKG = Path(r"D:\publications\urban_sust\release_v9")
SRC = PKG / "source_data"
B = PKG.parent / "build_v9" / "si_chain"; B.mkdir(parents=True, exist_ok=True)
A = SRC / "analysis"; V9 = A / "v9"

# ---------------- 1. v8 SI regenerated from the package
t = (CODE / "18_make_si_v8.py").read_text(encoding="utf-8")
for a, b in [('SRC = Path(r"D:\\publications\\urban_sust\\data\\v4\\analysis\\v8\\source_data")', f'SRC = Path(r"{SRC}")'),
             ('B = SRC.parent / "build"; B.mkdir(exist_ok=True)', f'B = Path(r"{B}"); B.mkdir(exist_ok=True)'),
             ('(G / "supplementary_v8.tex").write_text', f'Path(r"{B / "supplementary_v8.tex"}").write_text'),
             ('(G / "supplementary_v8.tex").read_text', f'Path(r"{B / "supplementary_v8.tex"}").read_text')]:
    assert a in t, a[:80]; t = t.replace(a, b)
exec(compile(t, "18_make_si_v8[package]", "exec"), {"__name__": "__main__", "__file__": str(CODE / "18_make_si_v8.py")})
s = (B / "supplementary_v8.tex").read_text(encoding="utf-8")
assert s == (G / "supplementary_v8.tex").read_text(encoding="utf-8"), "package does not reproduce supplementary_v8.tex"
print("package reproduces supplementary_v8.tex: identical")


def rep(old, new, count=1):
    global s
    assert s.count(old) >= 1, old[:100]
    s = s.replace(old, new, count)


def f0(x): return f"{x:,.0f}".replace(",", "{,}")
def neg(x, fmt="{:.2f}"): return fmt.format(x).replace("-", "$-$")


s = s.replace("% Supplementary Information, v8 (2026-12-08), regenerated from the frozen export data/v4/analysis/v8/source_data by code/v4/18_make_si_v8.py (steps 19-22 added)",
              "% Supplementary Information, v9 (2026-12-08), regenerated from the review package release_v9/source_data by code/v4/18_make_si_v9.py (steps 24-27 added)")
s = s.replace("Figures/v8/", "Figures/v9/")

# ---------------- 2a. fold calibration
fc = pd.read_csv(A / "v8" / "fold_prior_cv.csv").set_index(["group", "variant"])
av, ac = fc.loc[("all vegetated", "ml")], fc.loc[("all vegetated", "c_fold")]
tv, tc = fc.loc[("trees", "ml")], fc.loc[("trees", "c_fold")]
lev = pd.read_csv(A / "v7" / "v7_city_levels.csv") if (A / "v7" / "v7_city_levels.csv").exists() else None
rep("and raised the site-mean $R^2$ from 0.04 to 0.13; ranges computed from all sites gave almost the same result (RMSE 243, $R^2$ 0.14), so reusing the training sites did not inflate it.",
    f"and raised the site-mean $R^2$ from {av.R2:.2f} to {ac.R2:.2f}, while the mean bias moved from ${av.bias:.0f}$ to ${ac.bias:.0f}$; "
    "ranges computed from all sites gave almost the same result (RMSE 243, $R^2$ 0.14), so reusing the training sites did not inflate it. "
    "The bounds were applied to the GPP predicted for each held-out site by the GPP model of the same fold, as in the maps. "
    f"At the {int(tv.n_sites)} forest sites, whose ForC ranges are the same in every fold, the constraint reduced the RMSE from {tv.RMSE:.0f} to {tc.RMSE:.0f} "
    f"and raised $R^2$ from ${tv.R2:.2f}$ to {tc.R2:.2f}, but made the mean bias more negative (${tv.bias:.0f}$ to ${tc.bias:.0f}$\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$). "
    "We kept the ForC ranges for trees because they come from forest plots outside the flux-model training data; the trade-off is a smaller error "
    "for a larger underestimate of forest NEP, which lowers the tree contribution relative to the unconstrained scenario (median ratio 3.28 versus 3.66; "
    "Supplementary Table~\\ref{tab:levels}).")
rep("The FLUXNET class ranges were computed from all training towers and were not refitted within cross-validation folds; they are independent of the urban towers used for evaluation but not of the training sites.",
    "Three uses of the ranges should be distinguished. The city maps, including the 40 cities re-predicted without PFT, use FLUXNET class ranges "
    "computed once from all training towers. The monthly cross-validation scores of the models with and without PFT given here are of the "
    "unconstrained models, so no range enters them. In the held-out test of the constraint (Supplementary Note~\\ref{note:models}, Supplementary "
    "Table~\\ref{tab:fold_prior}) the FLUXNET ranges were recomputed inside each fold from its training sites. The ranges are independent of the "
    "urban towers used for evaluation but not of the training sites.")

# ---------------- 2b. carbon per water, signed vs positive
cw = pd.read_csv(V9 / "v9_carbon_water_class.csv")
g = lambda model, cls, scope, col: cw[(cw.model == model) & (cw.cls == cls) & (cw.scope == scope)][col].iloc[0]
veg = ["grass", "crops", "shrub", "flooded"]
mx_off = max(g("NEP_ml", c, "pooled", "neg_offset_pct") for c in veg if ((cw.cls == c) & (cw.model == "NEP_ml")).any())
rep("-0.35 (uncapped, tree-pixel IMERG) and -0.36 (uncapped, tree-pixel ERA5-Land).",
    "-0.35 (uncapped, tree-pixel IMERG) and -0.36 (uncapped, tree-pixel ERA5-Land).\n\n"
    "\\textbf{Signed and positive carbon per unit water.} In the primary scenario the decadal mean NEP of every vegetated pixel lies between "
    "two positive multiples of its GPP, so vegetated pixels cannot be net sources and their signed and positive NEP per unit ET$_c$ are identical "
    "by construction. Without the constraint, pixels with negative mean NEP offset "
    f"{g('NEP_ml', 'trees', 'pooled', 'neg_offset_pct'):.1f}\\% of the positive NEP of trees and at most {mx_off:.1f}\\% for the other vegetation classes (pooled over cities), "
    f"and the city-median signed NEP per kg of ET$_c$ was {g('NEP_ml', 'trees', 'city median', 'signed_gC_per_kg'):.2f}\\,g\\,C for trees, "
    f"{g('NEP_ml', 'grass', 'city median', 'signed_gC_per_kg'):.2f} for grass, {g('NEP_ml', 'crops', 'city median', 'signed_gC_per_kg'):.2f} for crops and "
    f"{g('NEP_ml', 'built', 'city median', 'signed_gC_per_kg'):.2f} for built surfaces (primary scenario {g('NEP_c', 'trees', 'city median', 'signed_gC_per_kg'):.2f}, "
    f"{g('NEP_c', 'grass', 'city median', 'signed_gC_per_kg'):.2f}, {g('NEP_c', 'crops', 'city median', 'signed_gC_per_kg'):.2f} and "
    f"{g('NEP_c', 'built', 'city median', 'signed_gC_per_kg'):.2f}). Built pixels, which are not constrained, are often sources: negative pixels offset "
    f"{g('NEP_c', 'built', 'pooled', 'neg_offset_pct'):.0f}\\% of their positive NEP.")

# ---------------- 2c. dry cities: one table source
d = pd.read_csv(V9 / "v9_dry.csv", index_col=0)
er = pd.read_csv(A / "v8" / "dry_city_error.csv").iloc[0]
I, E = d[d.elig_imerg], d[d.elig_era5]
TH = ["0.05_0.40", "0.10_0.40", "0.10_0.50", "0.10_0.60", "0.15_0.60", "0.20_0.70"]
k75 = 1 + er.e_q75
names = lambda S: ", ".join(S["name"])
cnt = lambda S, c: int(S[c].sum())
i0 = s.index("\\textbf{Dry cities.}")
i1 = s.index("\\end{landscape}", s.index("\\label{tab:dry}")) + len("\\end{landscape}")
par = (
    "\\textbf{Dry cities.} One table (v9\\_dry.csv, step 26) defines the dry-city sets and gives every value used in the text, "
    "Supplementary Tables~\\ref{tab:dry} and \\ref{tab:dry_scen} and Fig.~3c of the main text. A city belongs to a set if its city-mean "
    "precipitation (area-weighted over the mapped urban centre) is below 500\\,mm\\,yr$^{-1}$ in that product and trees cover at least 1\\% of its "
    f"mapped area: {len(I)} cities with IMERG (set I) and {len(E)} with ERA5-Land (set E). Set E contains {len(E[E.elig_imerg])} of the {len(I)} cities of set I "
    f"(all except {names(d[d.elig_imerg & ~d.elig_era5])}, {d.loc[d.elig_imerg & ~d.elig_era5, 'city_P_era5'].iloc[0]:.0f}\\,mm in ERA5-Land) and {len(E[~E.elig_imerg])} others. "
    "Membership uses city means, whereas the exceedance compares tree-pixel ET with the precipitation at the tree pixels' 0.05$^\\circ$ cells; the "
    "two can differ, for example in Kabul (city mean 308\\,mm in IMERG and 484\\,mm in ERA5-Land, tree pixels 316 and 596\\,mm). "
    "For each city, tree-pixel ET$_c$ was recomputed with the cap rainfall from either product and six pairs of greenness thresholds for $f_v$ "
    "(soil and full-canopy EVI2 of 0.05/0.40, 0.10/0.40, 0.10/0.50 (main), 0.10/0.60, 0.15/0.60 and 0.20/0.70), giving twelve scenarios (step 20; "
    "Supplementary Table~\\ref{tab:dry_scen}); in each scenario, ET$_c$ capped with one product is compared with the rainfall of the same product. "
    "The estimation error of ET was taken from the held-out annual site means of the LE model at the 71 FLUXNET sites with precipitation below "
    f"600\\,mm\\,yr$^{{-1}}$: the model overestimated ET by a median of {100 * er.e_q50:.0f}\\% (mean {100 * er['mean']:.0f}\\%; 75th percentile {100 * er.e_q75:.0f}\\%, 90th {100 * er.e_q90:.0f}\\%), "
    "and ET$_c$ was divided by $1+e$ at these percentiles. These sites are not urban and the percentiles do not give calibrated coverage for "
    "urban tree pixels, so these are scenario tests of the model, not error bounds.\n\n"
    f"In set I, tree ET$_c$ exceeded tree-pixel rainfall in all {len(I)} cities in all twelve scenarios and, with IMERG, in at least "
    f"{int(I.years_ETc_gt_P_imerg.min())} of 10 years. After dividing the main-threshold ET$_c$ of the lower of the two cap products by $1+e$, it still exceeded the "
    f"wetter of the two products in {cnt(I, 'robust_main_e_q50')}, {cnt(I, 'robust_main_e_q75')} and {cnt(I, 'robust_main_e_q90')} cities at the 50th, 75th and 90th percentiles "
    f"(at the 75th not in {names(I[~I.robust_main_e_q75])}). Applying the same reduction to the lowest of the twelve scenarios, a joint test of "
    f"threshold, product and ET error, left {cnt(I, 'robust_e_q50')}, {cnt(I, 'robust_e_q75')} and {cnt(I, 'robust_e_q90')} cities (at the 75th percentile "
    f"{names(I[I.robust_e_q75])}). In set E, tree ET$_c$ at the main thresholds exceeded rainfall in "
    f"{int((E['ETc_era5_0.10_0.50'] > E.tree_P_era5).sum())} of {len(E)} cities with ERA5-Land and {int((E['ETc_imerg_0.10_0.50'] > E.tree_P_imerg).sum())} with IMERG, "
    f"in all twelve scenarios in {cnt(E, 'exceed_both_all_th')}, and in the joint test at the 75th percentile in {cnt(E, 'robust_e_q75')}. "
    "Using IMERG for 2016--2024 only, without the three climatology-filled months of 2025, changed tree-pixel rainfall by a median of 9\\,mm. "
    "No eddy-covariance tower measures tree ET in a dry city, so these exceedances are model scenarios conditional on the LE model, the precipitation "
    "products and the land-cover labels. In Luxor and Cairo, city-domain precipitation is 5 and 36\\,mm\\,yr$^{-1}$, so ET/P values of 112 and 11 "
    "express an irrigated Nile valley water budget that the precipitation cannot close; they are listed as water-budget discrepancies, not as "
    "estimates of irrigation, and both cities lie outside the precipitation range of the training towers.\n")
rows = []
for n, r in d.iterrows():
    rows.append(f"{r['name']} & {r.set} & {r.tree_pct:.1f} & {r.city_P_imerg:.0f} & {r.city_P_era5:.0f} & {r.tree_P_imerg:.0f} & {r.tree_P_era5:.0f} & "
                f"{r.tree_ET:.0f} & {r['ETc_imerg_0.10_0.50']:.0f} & {r['ETc_era5_0.10_0.50']:.0f} & {r.factor_imerg:.2f} & {r.factor_era5:.2f} & "
                f"{int(r.years_ETc_gt_P_imerg)}/{int(r.years_P_imerg)} & {int(r.years_ETc_gt_P_era5)}/{int(r.years_P_era5)}\\\\")
tab1 = ("\\begin{landscape}\n\\begin{table}[h]\\centering\\setlength{\\tabcolsep}{3.0pt}\\scriptsize\n"
        "\\supptablecaption{Dry cities: set membership, precipitation and tree evapotranspiration.}{All 20 cities with at least 1\\% tree cover and "
        "city-mean precipitation below 500\\,mm\\,yr$^{-1}$ in IMERG (set I) or ERA5-Land (set E); 2016--2025 means in mm\\,yr$^{-1}$ except Trees "
        "(\\% of mapped area). City $P$: area-weighted mean over the mapped urban centre (defines the sets). Tree $P$: area-weighted precipitation of the "
        "tree pixels' 0.05$^\\circ$ cells (IMERG V07, October--December 2025 filled with the 2016--2024 monthly mean; ERA5-Land). ET: uncapped model. "
        "ET$_c^{I}$, ET$_c^{E}$: capped with IMERG or ERA5-Land rainfall at the main thresholds (0.10/0.50). Factor: ET$_c^{I}$/tree $P_{\\mathrm{IMERG}}$ "
        "and ET$_c^{E}$/tree $P_{\\mathrm{ERA5}}$. Years: years in which tree ET$_c$ exceeded tree $P$ / years with a value, with IMERG (I) or ERA5-Land (E). "
        "All twelve threshold and product scenarios are in Supplementary Table~\\ref{tab:dry_scen}; all values are in the Source Data.}\\label{tab:dry}\n"
        "\\begin{tabular}{llrrrrrrrrrrrr}\\toprule & & & \\multicolumn{2}{c}{City $P$} & \\multicolumn{2}{c}{Tree $P$} & & & & \\multicolumn{2}{c}{Factor} & \\multicolumn{2}{c}{Years}\\\\\n"
        "City & Set & Trees & IMERG & ERA5 & IMERG & ERA5 & ET & ET$_c^{I}$ & ET$_c^{E}$ & I & E & I & E\\\\\\midrule\n"
        + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\\end{table}\n\\end{landscape}\n")
rows = []
for n, r in d.iterrows():
    v = [r[f"ETc_imerg_{t_}"] for t_ in TH] + [r[f"ETc_era5_{t_}"] for t_ in TH]
    cells = []
    for j, x in enumerate(v):
        p_ = r.tree_P_imerg if j < 6 else r.tree_P_era5
        cells.append(f"{x:.0f}" if x > p_ else f"\\textit{{{x:.0f}}}")
    rows.append(f"{r['name']} & {r.set} & {r.tree_P_imerg:.0f} & {r.tree_P_era5:.0f} & " + " & ".join(cells) +
                f" & {r.ETc_min_adj_e_q75:.0f} & {'yes' if r.robust_main_e_q75 else 'no'} & {'yes' if r.robust_e_q75 else 'no'}\\\\")
thl = " & ".join(f"T{j + 1}" for j in range(len(TH)))
thdef = ", ".join(f"T{j + 1} {t_.replace(chr(95), chr(47))}" for j, t_ in enumerate(TH))
tab2 = ("\\begin{landscape}\n\\begin{table}[h]\\centering\\setlength{\\tabcolsep}{2.5pt}\\scriptsize\n"
        "\\supptablecaption{Dry cities: tree ET$_c$ in twelve scenarios.}{Tree-pixel ET$_c$ (2016--2025 mean, mm\\,yr$^{-1}$) capped with IMERG or "
        "ERA5-Land rainfall for six pairs of soil/full-canopy EVI2 thresholds of $f_v$ (" + thdef + "; main T3); italic: not above the tree-pixel rainfall "
        f"of the same product. Min/{k75:.2f}: lowest of the twelve values divided by 1 plus the 75th-percentile ET overestimate at 71 dry FLUXNET sites. "
        "Main: main-threshold ET$_c$ of the lower of the two cap products divided by the same factor exceeds the wetter product's tree-pixel rainfall; "
        "Joint: Min/1.20 exceeds it. Scenario tests of the model, not error bounds.}\\label{tab:dry_scen}\n"
        "\\begin{tabular}{llrr" + "r" * 12 + "rcc}\\toprule & & \\multicolumn{2}{c}{Tree $P$} & \\multicolumn{6}{c}{ET$_c$, IMERG cap} & "
        "\\multicolumn{6}{c}{ET$_c$, ERA5-Land cap} & & \\multicolumn{2}{c}{Exceeds wetter $P$}\\\\\n"
        f"City & Set & IMERG & ERA5 & {thl} & {thl} & Min/{k75:.2f} & Main & Joint\\\\\\midrule\n"
        + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\\end{table}\n\\end{landscape}\n")
old_dry = s[i0:i1]
assert "Using IMERG for 2016--2024 only" in old_dry
m9 = re.search(r"Using IMERG for 2016--2024 only, without the three climatology-filled months of 2025, changed tree-pixel rainfall by a median of (\d+)\\,mm", old_dry)
assert m9, "IMERG 2016-2024 sentence"
par = par.replace("by a median of 9\\,mm", f"by a median of {m9.group(1)}\\,mm")
s = s[:i0] + par + tab1 + tab2 + s[i1:]

# ---------------- 2d. worked examples and calendar
cal = pd.read_csv(V9 / "calendar_city.csv").pivot(index="city_id", columns="calendar")
def rd(v, c): return 100 * (cal[v][c] - cal[v]["fixed"]) / cal[v]["fixed"].abs()
def pooled(v, c): return 100 * (cal[v][c].sum() / cal[v]["fixed"].sum() - 1)
def rate(c): return (cal['NEP_c_tot'][c] - cal['NEP_c_tot']['fixed']) * 1e3 / cal['mapped_km2']['fixed']
au = (V9 / "audit_v9.txt").read_text(encoding="utf-8")
num = lambda pat: re.search(pat, au).group(1)
gpp_a, gpp_t = num(r"GPP: fixed calendar \(implemented\) [\d.]+; actual 2020 month lengths x 365 ([\d.]+)"), num(r"GPP: .*actual x 366 \(calendar-year total\) ([\d.]+)")
nep_a, nep_t = num(r"NEP = -NEE: fixed calendar \(implemented\) [\d.]+; actual 2020 month lengths x 365 ([\d.]+)"), num(r"NEP = -NEE: .*actual x 366 \(calendar-year total\) ([\d.]+)")
et_l = re.findall(r"^\s+(\d+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)$", au, re.M)
assert len(et_l) == 12
et_line = re.search(r"annual ET ([\d.]+) mm yr-1 \(implementation ([\d.]+)\); IMERG rainfall of 0.05 deg cell \((\d+), (\d+)\) ([\d.]+) mm; EVI2max ([\d.]+) -> fv ([\d.]+); ET_c = .* = ([\d.]+) mm yr-1", au)
et_mean = re.search(r"2016-2025 mean ET ([\d.]+), ET_c ([\d.]+) mm yr-1; summary raster ET_all (\d+), ET_c_all (\d+)", au)
mm_hdr = re.search(r"-- pixel \((\d+), (\d+)\), (\d+): 9-11 valid months", au)
mm_rows = re.findall(r"^\s+(\d+)\s+(\d+)\s+(missing|[\d.-]+)\s+(missing|[\d.-]+)$", au[au.index("9-11 valid months"):], re.M)[:12]
mm_line = re.search(r"valid months (\d+) covering (\d+) days; annual GPP ([\d.]+) \(implementation ([\d.]+)\), NEP ([\d.-]+)", au)
mm_years = re.search(r"annual GPP by year: (.*); 2016-2025 mean over (\d+) years ([\d.]+)", au)
lt9 = "-- pixel" in au[au.index("9-11 valid months") + 20:]
rep("is 2173.0\\,g\\,C\\,m$^{-2}$\\,yr$^{-1}$ for GPP and 737.4 for NEP ($=-$NEE), identical to the production code (2173.0 and 737.4).",
    "is 2173.0\\,g\\,C\\,m$^{-2}$\\,yr$^{-1}$ for GPP and 737.4 for NEP ($=-$NEE), identical to the production code (2173.0 and 737.4). "
    "The pipeline uses a fixed common-year calendar: $d_m$ are the month lengths of a non-leap year in every year, so February has 28 days also in "
    "2016, 2020 and 2024, and annual values are expressed per 365-day year. With the actual 2020 month lengths (February 29 days) the same pixel-year "
    f"gives {float(gpp_a):.1f} and {float(nep_a):.1f} per 365-day year, or {float(gpp_t):.1f} and {float(nep_t):.1f} as calendar-year totals over 366 days. "
    "Recomputing all 254 cities with the actual calendar (step 24) changed the city NEP rate by at most "
    f"{rate('actual').abs().max():.2f}\,g\,C\,m$^{{-2}}$\,yr$^{{-1}}$ per 365-day year and {rate('total').abs().max():.2f} as calendar-year totals "
    f"(medians {neg(rate('actual').median(), '{:+.3f}')} and {neg(rate('total').median(), '{:+.3f}')}); "
    f"pooled NEP was {cal['NEP_c_tot']['fixed'].sum() / 1e3:.3f}, {cal['NEP_c_tot']['actual'].sum() / 1e3:.3f} and {cal['NEP_c_tot']['total'].sum() / 1e3:.3f}\,Tg\,C\,yr$^{{-1}}$ "
    f"(fixed, actual per 365-day year, calendar-year totals) and pooled ET changed by {neg(pooled('ET_tot', 'actual'), '{:+.3f}')}\% and {neg(pooled('ET_tot', 'total'), '{:+.3f}')}\%. "
    f"The median tree contribution ratio was {cal['ratio']['fixed'].median():.3f}, {cal['ratio']['actual'].median():.3f} and {cal['ratio']['total'].median():.3f}, and the numbers of cities "
    f"with a ratio above one ({int((cal['ratio']['fixed'] > 1).sum())}) and of net-source cities ({int((cal['NEP_c_tot']['fixed'] < 0).sum())}) did not change. "
    "With actual month lengths per 365-day year no value reported in the paper changes at the precision given; as calendar-year totals, which "
    "include the extra day of the three leap years, the pooled NEP would round to 20.8 instead of 20.7\,Tg\,C\,yr$^{-1}$.")
et_rows = "\n".join(f"{m_} & {d_} & {float(e_):.3f} & {float(l_):.1f} & {int(v_) / 1e4:.3f}\\\\" for m_, d_, e_, l_, v_ in et_l)
mm_tab = "\n".join(f"{m_} & {d_} & {g_ if g_ == 'missing' else f'{float(g_):.3f}'} & {n_ if n_ == 'missing' else neg(float(n_), '{:.3f}')}\\\\"
                   for m_, d_, g_, n_ in mm_rows)
add = (
    "\n\\textbf{LE to ET.} The LE model gives monthly mean LE (W\\,m$^{-2}$); the ET GeoTIFF stores ET $=$ LE$\\times86{,}400/(2.45\\times10^{6})$ in "
    "mm\\,d$^{-1}$ (integers $\\times10^{-3}$), annualised like the carbon fluxes. For the same pixel-year (Supplementary Table~\\ref{tab:audit_et}) "
    f"the annual ET is {float(et_line.group(1)):.1f}\\,mm\\,yr$^{{-1}}$ (production code {float(et_line.group(2)):.1f}). The IMERG rainfall of its 0.05$^\\circ$ cell was "
    f"{float(et_line.group(5)):.0f}\\,mm in 2020 and its annual maximum EVI2 {float(et_line.group(6)):.3f}, so $f_v={float(et_line.group(7)):.2f}$ and the cap does not act "
    f"(ET$_c$ = {float(et_line.group(8)):.1f}); over 2016--2025 the pixel's mean ET and ET$_c$ were {float(et_mean.group(1)):.1f} and {float(et_mean.group(2)):.1f}, matching the "
    f"archived summary raster ({et_mean.group(3)} and {et_mean.group(4)}).\n\n"
    f"\\textbf{{Missing months.}} A pixel-year needs at least nine valid months. For a Madrid tree pixel in {mm_hdr.group(3)} with January missing "
    f"(Supplementary Table~\\ref{{tab:audit_missing}}), the {mm_line.group(1)} valid months cover {mm_line.group(2)} days, and the annual GPP is "
    f"$365\\times$ their day-weighted mean, {float(mm_line.group(3)):.1f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ (production code {float(mm_line.group(4)):.1f}; NEP {float(mm_line.group(5)):.1f}); "
    "the missing month thus takes the mean of the valid months, which overestimates annual GPP when, as here, the missing month is a low-flux "
    f"winter month. The pixel's 2016--2025 mean is over all {mm_years.group(2)} years ({float(mm_years.group(3)):.1f}). "
    + ("" if lt9 else "No tree pixel-year in Madrid had fewer than nine valid months; such pixel-years get no annual value and are left out of the pixel's mean. ")
    + "\n\\begin{table}[h]\\centering\\setlength{\\tabcolsep}{4.5pt}\\scriptsize\n"
    "\\supptablecaption{Worked LE to ET example.}{Same Madrid tree pixel, 2020: monthly mean daily ET as stored (mm\\,d$^{-1}$), the equivalent LE "
    "(W\\,m$^{-2}$) and monthly EVI2.}\\label{tab:audit_et}\n"
    "\\begin{tabular}{rrrrr}\\toprule Month & Days & ET & LE & EVI2\\\\\\midrule\n" + et_rows + "\n\\bottomrule\\end{tabular}\\end{table}\n"
    "\\begin{table}[h]\\centering\\setlength{\\tabcolsep}{4.5pt}\\scriptsize\n"
    f"\\supptablecaption{{Worked pixel-year with a missing month.}}{{Madrid tree pixel ({mm_hdr.group(1)}, {mm_hdr.group(2)}) of the 30-m grid, {mm_hdr.group(3)}: "
    "monthly mean daily GPP and NEE (g\\,C\\,m$^{-2}$\\,d$^{-1}$).}\\label{tab:audit_missing}\n"
    "\\begin{tabular}{rrrr}\\toprule Month & Days & GPP & NEE\\\\\\midrule\n" + mm_tab + "\n\\bottomrule\\end{tabular}\\end{table}\n")
rep("All figures, tables and numbers of this version were regenerated from one frozen export of the analysis tables, with a checksum manifest (step 22); the Source Data file contains the values behind each display.",
    "All figures, tables and numbers of this version were regenerated from one review package (code, frozen analysis tables and a SHA-256 manifest; "
    "step 27); the Source Data file contains the values behind each display.")
k = s.index("\\clearpage\\suppnote{Urban tower evaluation}")
s = s[:k] + add + s[k:]
rep("\\supptablecaption{Worked pixel-year.}{Madrid, tree pixel at 40.45625$^\\circ$N, 3.59792$^\\circ$W, 2020: monthly mean daily GPP and NEE (g\\,C\\,m$^{-2}$\\,d$^{-1}$) as stored in the 30-m flux GeoTIFF (integers $\\times10^{-3}$).}",
    "\\supptablecaption{Worked pixel-year.}{Madrid, tree pixel at 40.45625$^\\circ$N, 3.59792$^\\circ$W, 2020: monthly mean daily GPP and NEE (g\\,C\\,m$^{-2}$\\,d$^{-1}$) as stored in the 30-m flux GeoTIFF (integers $\\times10^{-3}$). Days: fixed common-year calendar used by the pipeline (February 29 days in the actual 2020 calendar).}")

# ---------------- 2e. towers: flux variant labels and radius statement
rep("vegetated & NEE & 7 & 102 & 0.59 & 0.64 & -0.21 & -0.70 & -0.43 [-3.15, -0.06] & 7\\\\",
    "vegetated & NEE (unc.) & 7 & 102 & 0.59 & 0.64 & $-$0.21 & $-$0.70 & $-$0.43 [$-$3.15, $-$0.06] & 7\\\\")
rep("vegetated & NEE$_c$ & 7 & 102 & 0.60 & 0.64 & -0.19 & -0.66 & -0.38 [-3.14, -0.05] & 7\\\\",
    "vegetated & NEE$_c$ (constr.) & 7 & 102 & 0.60 & 0.64 & $-$0.19 & $-$0.66 & $-$0.38 [$-$3.14, $-$0.05] & 7\\\\")
rep("vegetated & ET & 6 & 94 & 0.92 & 0.93 & 0.97 & -0.02 & 0.03 [-0.42, 0.12] & 2\\\\",
    "vegetated & ET (uncapped) & 6 & 94 & 0.92 & 0.93 & 0.97 & $-$0.02 & 0.03 [$-$0.42, 0.12] & 2\\\\")
rep("urban & ET & 10 & 372 & 0.75 & 0.87 & 0.37 & 0.25 & 0.37 [-0.19, 1.05] & 2\\\\",
    "urban & ET (uncapped) & 10 & 372 & 0.75 & 0.87 & 0.37 & 0.25 & 0.37 [$-$0.19, 1.05] & 2\\\\")
rep("urban & NEE & 11 & 383 & 0.36 & 0.40 & 0.55 & -7.08 & -6.12 [-16.89, 0.53] & 10\\\\",
    "urban & NEE (unc.) & 11 & 383 & 0.36 & 0.40 & 0.55 & $-$7.08 & $-$6.12 [$-$16.89, 0.53] & 10\\\\")
i = s.index("\\label{tab:tower_skill}")
j = s.rindex("\\supptablecaption{", 0, i)
cap = s[j:i]
assert cap.endswith("}")
s = s[:j] + cap[:-1] + " NEE (unc.): unconstrained model; NEE$_c$ (constr.): constrained model; the urban NEE row is the unconstrained model, the constrained values (500\\,m: $r=0.35$, bias $-$7.06) are in Supplementary Table~\\ref{tab:tower_samples}.}" + s[i:]
ts = pd.read_csv(A / "v8" / "v8_tower_samples.csv")
q = ts[(ts.group == "vegetated") & (ts["var"] == "NEE") & (ts["sample"] == ">= 6 months")].set_index("radius_m")
rep("Modelled ET at the towers is uncapped.",
    "Modelled ET at the towers is uncapped. Pooled correlations at 250 and 1{,}000\\,m were within 0.03 of those at 500\\,m, whereas correlations of site "
    f"means varied more (constrained NEE at the seven vegetated towers with at least six months: {neg(q.loc[250, 'r_site_means'])}, "
    f"{neg(q.loc[500, 'r_site_means'])} and {neg(q.loc[1000, 'r_site_means'])} at 250, 500 and 1{{,}}000\\,m).")

# ---------------- 2f. figure captions
assert "land-cover-free" not in s
rep("Monthly 30-m HLS greenness and Dynamic World land cover, 0.05$^\\circ$ meteorology and UFLUX models",
    "Monthly 30-m HLS greenness and Dynamic World land cover, ERA5-Land and GLEAM drivers on the 0.05$^\\circ$ grid and UFLUX models")
rep("ET by precipitation on non-vegetated surfaces","ET by IMERG V07 precipitation (0.1$^\\circ$, assigned to the 0.05$^\\circ$ cells) on non-vegetated surfaces")

assert not re.search(r"[\u3000-\u9fff]", s)
(G / "supplementary_v9.tex").write_text(s, encoding="utf-8", newline="\n")
print("wrote supplementary_v9.tex", len(s))
