r"""Build manuscript_git/supplementary_v8.tex entirely from the frozen export (step 22, source_data/).

The whole SI chain is re-run on the export: _make_si_v6.py (v6 notes and tables) -> 18_make_si_v7.py (v7 tables)
-> v8 changes below. Intermediate files go to data/v4/analysis/v8/build/ and are compared with the committed
supplementary_v6.tex / supplementary_v7.tex (they must be identical, which shows that the export reproduces them).
Never touches v5/v6/v7 files.
v8 changes (second Codex check): dry-city table regenerated with units, capped/uncapped year counts, both eligibility
sets, greenness thresholds and ET error; signed class table for the four level choices; fold-calibrated constraint
table; denominators and worked pixel/city audit note; tower table by sample and radius; transition-table units;
water-audit wording on the cap; EVI2 labels; ET/P predictor caveat; "land-cover-free" -> "trained without PFT".
"""
import re, difflib
from pathlib import Path
import numpy as np, pandas as pd

CODE = Path(__file__).parent
G = Path(r"D:\publications\urban_sust\manuscript_git")
SRC = Path(r"D:\publications\urban_sust\data\v4\analysis\v8\source_data")
B = SRC.parent / "build"; B.mkdir(exist_ok=True)
A = SRC / "analysis"; V7 = A / "v7"; V8 = A / "v8"


def redirected(script, extra):
    t = (CODE / script).read_text(encoding="utf-8")
    t = t.replace("D:\\publications\\urban_sust\\data\\v4", str(SRC))
    t = t.replace("D:/publications/urban_sust/data/v4", str(SRC).replace("\\", "/"))
    for a, b in extra:
        assert a in t, (script, a[:80]); t = t.replace(a, b)
    return t


def same(a, b):
    x, y = Path(a).read_text(encoding="utf-8"), Path(b).read_text(encoding="utf-8")
    n = sum(1 for l in difflib.unified_diff(x.splitlines(), y.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---"))
    print(f"compare {Path(a).name} with {Path(b).name}: {'identical' if x == y else f'{n} differing lines'}")
    return x == y


# ---------------- 1. v6 and v7 SI regenerated from the export
old_v6num = 'open("<local scratch file>")'
t6 = redirected("_make_si_v6.py", [(old_v6num, f'open(r"{CODE / "_v6_numbers.py"}", encoding="utf-8")'),
                                    ('open(G + r"\\supplementary_v6.tex", "w"', f'open(r"{B / "supplementary_v6.tex"}", "w"')])
exec(compile(t6, "_make_si_v6[export]", "exec"), {"__name__": "__main__"})
same(B / "supplementary_v6.tex", G / "supplementary_v6.tex")
t7 = redirected("18_make_si_v7.py", [('(G / "supplementary_v6.tex").read_text', f'Path(r"{B / "supplementary_v6.tex"}").read_text'),
                                     ('(G / "supplementary_v7.tex").write_text', f'Path(r"{B / "supplementary_v7.tex"}").write_text'),
                                     ('(Path(__file__).parent / "si_v7_figures.tex")', f'Path(r"{CODE / "si_v7_figures.tex"}")')])
exec(compile(t7, "18_make_si_v7[export]", "exec"), {"__name__": "__main__", "__file__": str(CODE / "18_make_si_v7.py")})
same(B / "supplementary_v7.tex", G / "supplementary_v7.tex")
s = (B / "supplementary_v7.tex").read_text(encoding="utf-8")

# =============================================================================== 2. v8 changes
s = s.replace("% Supplementary Information, v7 (2026-12-08), from supplementary_v6.tex; adds the sensitivity and audit analyses (code/v4 steps 14, 16, 17, 18)",
              "% Supplementary Information, v8 (2026-12-08), regenerated from the frozen export data/v4/analysis/v8/source_data by code/v4/18_make_si_v8.py (steps 19-22 added)")
s = s.replace("Figures/v7/", "Figures/v8/")


def rep(old, new, count=1):
    global s
    assert old in s, old[:90]
    s = s.replace(old, new, count)


def tex_table(cap, lab, cols, head, rows, size="small"):
    return ("\\begin{table}[h]\\centering\\" + size + "\n" + f"\\supptablecaption{{{cap[0]}}}{{{cap[1]}}}\\label{{{lab}}}\n"
            + f"\\begin{{tabular}}{{{cols}}}\\toprule {head}\\\\\\midrule\n" + "\n".join(r + "\\\\" for r in rows) + "\n\\bottomrule\\end{tabular}\\end{table}\n")


def n0(x):
    return f"{x:,.0f}".replace(",", "{,}")


def mm(x):
    """minus sign for tables"""
    return x.replace("-", "$-$")


num8 = (V8 / "v8_numbers.txt").read_text(encoding="utf-8")

# ---------------- denominators (Note 1)
den = pd.read_csv(V8 / "v8_denominators.csv", index_col=0)
kc = pd.read_csv(V7 / "v7_class.csv").groupby("city_id")[["km2", "km2_valid"]].sum()
rep("A pixel whose modal 2016--2025 class is water or bare ground therefore has a mean flux only from the years in which it carried another label (Supplementary Table~\\ref{tab:mask}); this is why bare ground and water appear with small flux shares in the main figures. All class means and shares use the area with a valid mean.",
    "A pixel whose modal 2016--2025 class is water or bare ground therefore has a mean flux only from the years in which it carried another annual label (Supplementary Table~\\ref{tab:mask}); the small flux shares of bare ground and water in the main figures are fluxes from those years. "
    "\\textbf{Denominators.} Flux totals sum NEP (or ET) times pixel area over pixels with a valid 2016--2025 mean; pixels without a valid mean contribute nothing. Class means divide the class total by the class area with a valid mean. Area shares $S_k$ use mapped area, and flux shares divide by the city total of the same flux. City NEP rates divide the city total by the mapped area, so pixels without a valid mean count as zero flux; "
    f"with the valid area as denominator the median city rate is {den.city_rate_valid.median():.0f} instead of {den.city_rate_mapped.median():.0f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ (valid area is a median {100 * (kc.km2_valid / kc.km2).median():.1f}\\% of mapped area). "
    f"With valid-area shares in the denominator, the median tree contribution ratio is {den.ratio_valid.median():.2f} instead of {den.ratio_mapped.median():.2f} and is above one in {(den.ratio_valid > 1).sum()} instead of {(den.ratio_mapped > 1).sum()} of 254 cities. A worked pixel-year and city are given in Supplementary Note~\\ref{{note:audit}}.")

# ---------------- fold-calibrated constraint (Note 2)
fc = pd.read_csv(V8 / "fold_prior_cv.csv").set_index(["group", "variant"])
VN = {"ml": "None (model)", "c_fold": "Class IQR, fold-calibrated", "c_full": "Class IQR, all sites (as in the maps)",
      "com_fold": "Common range, fold-calibrated", "med_fold": "Class median, fold-calibrated"}
rows = []
for g in ["all vegetated", "trees", "grass", "crops", "shrub", "flooded"]:
    for v in ["ml", "c_fold", "c_full", "com_fold", "med_fold"]:
        if g != "all vegetated" and v == "c_full":
            continue
        r = fc.loc[(g, v)]
        rows.append(mm(f"{g.capitalize() if v == 'ml' else ''} & {VN[v]} & {int(r.n_sites) if v == 'ml' else ''} & {r.bias:.0f} & {r.MAE:.0f} & {r.RMSE:.0f} & {r.R2:.2f} & {r.r:.2f}"))
fold_tab = tex_table(("Long-term NEP level at held-out FLUXNET sites.",
                      "Five-fold leave-site-out cross-validation (folds as in Supplementary Table~\\ref{tab:model_cv}, gridded EVI2 at held-out sites). Site means of annual NEP (g\\,C\\,m$^{-2}$\\,yr$^{-1}$) over months with observations, sites with at least 12 months. Fold-calibrated: the FLUXNET class ranges and the common range were recomputed from the training sites of each fold; tree ranges come from ForC and are the same in every fold. Bias: mean of model minus observation. IGBP classes 1--5 and 8 were treated as trees, 9--10 as grass, 12 as crops, 6--7 as shrub and 11 as flooded vegetation."),
                     "tab:fold_prior", "llrrrrrr", "Sites & Level & $n$ & Bias & MAE & RMSE & $R^2$ & $r$", rows, size="scriptsize")
fa = fc.loc["all vegetated"]
rep("In leave-site-out tests, replacing the model's site-mean level by a prior level did not change monthly skill (all sites $R^2$ 0.44 with and without), but the tower NEP/GPP of tropical forests (0.28) exceeded the ForC tropical median (0.10); the unconstrained model is therefore reported as a separate scenario.",
    "The tree ranges come from ForC forest plots and the other ranges from FLUXNET towers of the training set; the FLUXNET ranges are therefore not independent of the training data. "
    f"To test whether the constraint improves the long-term level it was designed to correct, the FLUXNET class ranges were recomputed inside each cross-validation fold from the training sites only and applied to the held-out sites (step 19; Supplementary Table~\\ref{{tab:fold_prior}}). Over {int(fa.loc['ml'].n_sites)} held-out vegetated sites the fold-calibrated constraint reduced the site-mean RMSE from {fa.loc['ml'].RMSE:.0f} to {fa.loc['c_fold'].RMSE:.0f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ and the MAE from {fa.loc['ml'].MAE:.0f} to {fa.loc['c_fold'].MAE:.0f}, and raised the site-mean $R^2$ from {fa.loc['ml'].R2:.2f} to {fa.loc['c_fold'].R2:.2f}; ranges computed from all sites gave almost the same result (RMSE {fa.loc['c_full'].RMSE:.0f}, $R^2$ {fa.loc['c_full'].R2:.2f}), so reusing the training sites did not inflate it. The constraint therefore improves the long-term level modestly, but most of the variance among site means remains unexplained. "
    "Monthly skill was unchanged by the constraint, and the tower NEP/GPP of tropical forests (0.28) exceeded the ForC tropical median (0.10); the unconstrained model is therefore reported as a separate scenario.")
rep("\\suppnote{Land cover, priors and the tree result}", fold_tab + "\\suppnote{Land cover, priors and the tree result}")

# ---------------- PFT wording and signed class table (Note 3)
rep("In leave-site-out cross-validation the land-cover-free models explained", "In leave-site-out cross-validation the models trained without PFT explained")
rep("they are independent of the urban towers used for evaluation but not of the training sites.",
    "they are independent of the urban towers used for evaluation but not of the training sites. Removing the PFT leaves EVI2, the annual Dynamic World mask and the modal-class attribution in place, and the primary comparison keeps the class ranges; the experiment therefore shows that the tree contrast persists without the PFT as a predictor, not which input causes it.")
rep("\\supptablecaption{Models with and without land cover as a predictor (40-city subset).}", "\\supptablecaption{Models with and without the plant functional type (PFT) as a predictor (40-city subset).}")
rep("\\supptablecaption{Transition-associated NEP changes with and without land cover in the models (40-city subset).}", "\\supptablecaption{Transition-associated NEP changes in models with and without the PFT (40-city subset).}")
rep("Level & Ratio LC & Ratio no-LC & $>1$ LC & $>1$ no-LC & Total LC & Total no-LC & Sources LC & Sources no-LC",
    "Level & Ratio PFT & Ratio no PFT & $>1$ PFT & $>1$ no PFT & Total PFT & Total no PFT & Sources PFT & Sources no PFT")
rep("Pathway & Cities & Adjusted LC & Neg. LC (\\%) & Adjusted no-LC & Neg. no-LC (\\%)", "Pathway & Cities & Adjusted PFT & Neg. PFT (\\%) & Adjusted no PFT & Neg. no PFT (\\%)")
cs = pd.read_csv(V8 / "v8_class_signed.csv", index_col=0)
LV = [("NEP_ml", "None"), ("NEP_com", "Common"), ("NEP_c", "Class IQR (main)"), ("NEP_med", "Class median")]
rows = []
for cls, r in cs.iterrows():
    rows.append(mm(f"{cls.capitalize()} & {n0(r.mapped_km2)} & {n0(r.valid_km2)} & {r['mapped_share_%']:.1f} & " + " & ".join(
        f"{r[f'{v}_signed_share_%']:.1f} & {r[f'{v}_pos_share_%']:.1f}" for v, _ in LV)))
rows.append("Total (Tg\\,C\\,yr$^{-1}$) & & & & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{cs[f'{v}_TgC'].sum():.1f}}}" for v, _ in LV))
sign_tab = tex_table(("Signed and positive NEP by land-cover class for the four level choices.",
                      "Pooled over the 254 cities; classes by modal 2016--2025 label. Mapped and valid area in km$^2$ (valid: pixels with a 2016--2025 mean); Area: share of mapped area (\\%). Signed: class share of total signed NEP, $\\sum_{i\\in k}\\mathrm{NEP}_iA_i/\\sum_i\\mathrm{NEP}_iA_i$; +NEP: class share of positive NEP, $\\sum_{i\\in k}\\max(\\mathrm{NEP}_i,0)A_i/\\sum_i\\max(\\mathrm{NEP}_i,0)A_i$ (\\%). Sums run over pixels with a valid mean. Built pixels are unconstrained, so their NEP is the same in all four versions; bare-ground and water fluxes come from the years in which those pixels carried another annual label."),
                     "tab:class_signed", "lrrr" + "rr" * 4,
                     "Class & Mapped & Valid & Area & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{l}}}" for _, l in LV) + "\\\\ & & & & " + " & ".join(["Signed & +NEP"] * 4),
                     rows, size="scriptsize")
mt = re.search(r"tree share of signed NEP_c, cities with positive total \((\d+)\): median ([\d.]+)%, IQR ([\d.]+)-([\d.]+)", num8)
anchor = "\\begin{table}[h]\\centering\\footnotesize\n\\supptablecaption{Models with and without the plant functional type"
rep(anchor, sign_tab + f"Pooled over all cities, trees supplied {cs.loc['trees', 'NEP_c_signed_share_%']:.0f}\\% of signed and {cs.loc['trees', 'NEP_c_pos_share_%']:.0f}\\% of positive NEP in the main version, and between {cs.loc['trees', 'NEP_med_signed_share_%']:.0f}\\% and {cs.loc['trees', 'NEP_ml_signed_share_%']:.0f}\\% of signed NEP across the four level choices (Supplementary Table~\\ref{{tab:class_signed}}). In the {mt.group(1)} cities with a positive signed total, the tree share of signed NEP had a median of {float(mt.group(2)):.0f}\\% (interquartile range {float(mt.group(3)):.0f}--{float(mt.group(4)):.0f}\\%); in the other cities a signed share is not defined.\n" + anchor)
rep("\\supptablecaption{Sensitivity of the main results to the long-term NEP level.}{All 254 cities; classes by modal 2016--2025 label. Ratio: tree share of positive NEP divided by tree share of mapped area (city median and number of cities above one).",
    "\\supptablecaption{Sensitivity of the main results to the long-term NEP level.}{All 254 cities; classes by modal 2016--2025 label. Ratio: tree share of positive NEP divided by tree share of mapped area (city median and number of cities above one); 254/254 holds only for the class-IQR and common-range versions. Signed class shares are in Supplementary Table~\\ref{tab:class_signed}.")

# ---------------- water audit and dry-city table (Note 4)
rep("2016--2025 means; $P$ from IMERG V07; ET model estimate (unconstrained scenario) and water-supply-constrained ET$_c$.",
    "2016--2025 means over the mapped city area, mm\\,yr$^{-1}$; $P$ from IMERG V07 (October--December 2025 filled with the 2016--2024 monthly mean); ET: uncapped model; ET$_c$: water-supply-constrained.")
rep("City & K\\\"oppen & $P$ (mm) & ET (mm) & ET$_c$ (mm) & ET$_c$/$P$", "City & K\\\"oppen & $P$ & ET & ET$_c$ & ET$_c$/$P$")
cw = pd.read_csv(V7 / "v7_carbon_water_city.csv", index_col=0); cws = cw[cw.tree_area >= 0.01]
up = int((cws.tshare_ET_c > cws.tshare_ET + 1e-9).sum()); dn = int((cws.tshare_ET_c < cws.tshare_ET - 1e-9).sum())
rr = re.findall(r"tree \+NEP share / (ET_c|ET \(uncapped\)) share: >1 in (\d+)/(\d+), median ([\d.]+); rho with (\w+) (-?[\d.]+)", (V7 / "v7_numbers.txt").read_text(encoding="utf-8"))
RH = {(a, b): float(c) for a, _, _, _, b, c in rr}
N1 = {a: int(n) for a, n, _, _, _, _ in rr}
dr = pd.read_csv(V8 / "v8_dry.csv", index_col=0); er = pd.read_csv(V8 / "dry_city_error.csv").iloc[0]
I9 = dr[dr.elig_imerg]
robust = I9[I9.exceed_all_fv_imerg & I9.exceed_all_fv_era5 & (I9.ETc_adj_e_q75 > np.maximum(I9.tree_P_imerg, I9.tree_P_era5))]
E19 = dr[dr.elig_era5]
dP = (I9.tree_P_imerg_2016_2024 - I9.tree_P_imerg).abs().median()
a0 = s.index("\\textbf{Audit of the carbon--water result.}")
a1 = s.index("\\begin{table}[h]\\centering\\footnotesize\n\\supptablecaption{Tree evapotranspiration and precipitation in the driest cities.}")
s = s[:a0] + (
    "\\textbf{Audit of the carbon--water result.} The cap removes ET mainly from the non-vegetated fraction of pixels whose ET exceeds rainfall, while tree-pixel ET is almost unchanged; where it acts it therefore raises the tree share of total ET and lowers, rather than raises, the ratio of the tree share of positive NEP to the tree share of ET. "
    f"Over the 226 cities with at least 1\\% tree cover the median tree share of ET was {100 * cws.tshare_ET_c.median():.1f}\\% with the cap and {100 * cws.tshare_ET.median():.1f}\\% without it (higher with the cap in {up} cities and lower in {dn}, where tree pixels of intermediate greenness are themselves capped), and the median ratio was {cws.cw_capped.median():.2f} in both cases. "
    f"The ratio exceeded one in {N1['ET_c']} cities with capped and {N1['ET (uncapped)']} with uncapped ET. Varying one choice at a time, its Spearman correlation with precipitation was {RH[('ET_c', 'P_imerg')]:.2f} (capped ET, city-mean IMERG), {RH[('ET_c', 'tree_P_imerg')]:.2f} (capped, tree-pixel IMERG), {RH[('ET_c', 'tree_P_era5')]:.2f} (capped, tree-pixel ERA5-Land), {RH[('ET (uncapped)', 'P_imerg')]:.2f} (uncapped, city-mean IMERG), {RH[('ET (uncapped)', 'tree_P_imerg')]:.2f} (uncapped, tree-pixel IMERG) and {RH[('ET (uncapped)', 'tree_P_era5')]:.2f} (uncapped, tree-pixel ERA5-Land).\n\n"
    f"\\textbf{{Dry cities.}} Dry cities were selected by city-mean precipitation below 500\\,mm\\,yr$^{{-1}}$ and at least 1\\% tree cover, separately with IMERG ({len(I9)} cities) and ERA5-Land ({len(E19)} cities; Kabul and Denver are above 500\\,mm in ERA5-Land, and {len(E19) - (E19.elig_imerg).sum()} cities are below it only in ERA5-Land). For each city, tree-pixel ET$_c$ was recomputed with the cap rainfall from either product and with six pairs of greenness thresholds for $f_v$ (soil and full-canopy EVI2 of 0.05/0.40, 0.10/0.40, 0.10/0.50 (main), 0.10/0.60, 0.15/0.60 and 0.20/0.70; step 20). "
    f"The estimation error of ET was taken from the held-out annual site means of the LE model at the {int(er.n_sites)} FLUXNET sites with precipitation below 600\\,mm\\,yr$^{{-1}}$: the model overestimated ET by a median of {100 * er.e_q50:.0f}\\% (mean {100 * er['mean']:.0f}\\%; 75th percentile {100 * er.e_q75:.0f}\\%, 90th {100 * er.e_q90:.0f}\\%), and ET$_c$ was divided by $1+e$ at these percentiles. "
    f"In the IMERG-selected set, tree ET$_c$ exceeded tree-pixel rainfall in all {len(I9)} cities with either product and all six threshold pairs, and in at least {int(I9.years_ETc_gt_P_imerg.min())} of 10 years with capped and with uncapped ET; after removing the 75th-percentile overestimate it still exceeded the wetter of the two products in {len(robust)} cities (not in {', '.join(I9.name[~I9.index.isin(robust.index)])}), and after removing the 90th-percentile overestimate it exceeded IMERG rainfall in {(I9.ETc_adj_e_q90 > I9.tree_P_imerg).sum()}. "
    f"In the ERA5-Land-selected set, the exceedance held in {(E19['tree_ETc_era5_0.10_0.50'] > E19.tree_P_era5).sum()} of {len(E19)} cities with ERA5-Land and {(E19.ETc_main > E19.tree_P_imerg).sum()} with IMERG rainfall, and for all thresholds and both products in {(E19.exceed_all_fv_imerg & E19.exceed_all_fv_era5).sum()} (Supplementary Table~\\ref{{tab:dry}}). "
    f"Using IMERG for 2016--2024 only, without the three climatology-filled months of 2025, changed tree-pixel rainfall by a median of {dP:.0f}\\,mm. "
    "No eddy-covariance tower measures tree ET in a dry city, so these exceedances are model scenarios conditional on the LE model, the precipitation products and the land-cover labels. "
    "In Luxor and Cairo, city-domain precipitation is 5 and 36\\,mm\\,yr$^{-1}$, so ET/P values of 112 and 11 express an irrigated Nile valley water budget that the satellite and reanalysis precipitation cannot close; they are listed as water-budget discrepancies, not as estimates of irrigation, and both cities lie outside the precipitation range of the training towers.\n") + s[a1:]
i0 = s.index("\\begin{table}[h]\\centering\\footnotesize\n\\supptablecaption{Tree evapotranspiration and precipitation in the driest cities.}")
i1 = s.index("\\end{table}", i0) + len("\\end{table}")
rows = []
for cid, r in dr.sort_values(["elig_imerg", "tree_P_imerg"], ascending=[False, True]).iterrows():
    st = "I, E" if r.elig_imerg and r.elig_era5 else ("I" if r.elig_imerg else "E")
    rows.append(f"{r['name']} & {st} & {100 * r.tree_area:.1f} & {r.tree_P_imerg:.0f} & {r.tree_P_era5:.0f} & {r.tree_ET:.0f} & {r.ETc_main:.0f} & {r.ETc_imerg_min:.0f}--{r.ETc_imerg_max:.0f} & {r['tree_ETc_era5_0.10_0.50']:.0f} & {r.ETc_adj_e_q75:.0f} & {r.ETc_main / r.tree_P_imerg:.2f} & {r['tree_ETc_era5_0.10_0.50'] / r.tree_P_era5:.2f} & {int(r.years_ETc_gt_P_imerg)}/{int(r.years_ET_gt_P_imerg)} & {int(r.years_ETc_gt_P_era5)}/{int(r.years_ET_gt_P_era5)}")
fq = f"{1 + er.e_q75:.2f}"
dry_tab = tex_table(("Tree evapotranspiration and precipitation in dry cities.",
                     "Cities with at least 1\\% tree cover and city-mean precipitation below 500\\,mm\\,yr$^{-1}$ in IMERG (set I) or ERA5-Land (set E). Values are 2016--2025 means over tree pixels (modal class trees) in mm\\,yr$^{-1}$, except Trees (\\% of mapped area). $P$: area-weighted precipitation of the tree pixels' 0.05$^\\circ$ cells (IMERG V07, October--December 2025 filled with the 2016--2024 monthly mean; ERA5-Land). ET: uncapped model. ET$_c$: capped with IMERG rainfall and the main thresholds (0.10/0.50); Range: ET$_c$ over the six greenness-threshold pairs; ET$_c^{E}$: capped with ERA5-Land rainfall; ET$_c$/" + fq + ": ET$_c$ reduced by the 75th-percentile overestimate at dry FLUXNET sites. Ratio I: ET$_c$/$P_{\\mathrm{IMERG}}$; Ratio E: ET$_c^{E}$/$P_{\\mathrm{ERA5}}$. Years: years of 2016--2025 in which tree-pixel ET exceeded tree-pixel $P$, capped/uncapped ET, with IMERG (I) or ERA5-Land (E) rainfall."),
                    "tab:dry", "llrrrrrrrrrrrr",
                    "City & Set & Trees & $P_{\\mathrm{IMERG}}$ & $P_{\\mathrm{ERA5}}$ & ET & ET$_c$ & Range & ET$_c^{E}$ & ET$_c$/" + fq + " & Ratio I & Ratio E & Years I & Years E",
                    rows, size="scriptsize")
s = s[:i0] + dry_tab + s[i1:]

# ---------------- transitions table units (Note 5)
rep("\\supptablecaption{NEP changes by transition pathway.}{Mapped: area of the transition; Valid: area with valid NEP in both periods, used for all values.",
    "\\supptablecaption{NEP changes by transition pathway.}{Mapped: area of the transition (km$^2$); Valid: area with valid NEP in both periods (km$^2$), used for all values.")
rep("Strict: label fixed in all ten years except for the single change between 2020 and 2021 (area, adjusted change and 2016--2020 pre-trend).}",
    "Strict: label fixed in all ten years except for the single change between 2020 and 2021 (area in km$^2$, adjusted change in g\\,C\\,m$^{-2}$\\,yr$^{-1}$ and 2016--2020 pre-trend in g\\,C\\,m$^{-2}$\\,yr$^{-2}$).}")
rep("The cross-city association between tree-dominated green space and higher NEP is therefore explained by climate and is not reported as a finding;",
    "The cross-city association between tree-dominated green space and higher NEP therefore cannot be separated from climate and regional differences among cities and is not reported as a finding;")

# ---------------- drivers (Note 7)
rep("importances: Rn 0.44, EVI 0.24,", "importances: Rn 0.44, EVI2 0.24,")
rep("For log ET/P the cross-validated $R^2$ was 0.71, with precipitation dominant (0.88).",
    "For log ET/P the cross-validated $R^2$ was 0.71, with precipitation dominant (0.88); because precipitation is both in the target and among the predictors, this importance is largely definitional and is not interpreted.")
rep(" Importances describe the prediction models, largely recover their inputs and do not identify causal controls. EVI denotes EVI2.}",
    " Importances describe the prediction models, largely recover their inputs and do not identify causal controls.}")

# ---------------- towers (Note 8)
ts = pd.read_csv(V8 / "v8_tower_samples.csv")
rows = []
for _, r in ts.iterrows():
    if r.group == "urban" and r["sample"] == ">= 6 months":
        continue
    smp = "all" if r["sample"] == "all site-months" else "$\\geq$6 months"
    if r.group == "urban":
        smp = "all ($\\geq$6)"
    rows.append(mm(f"{r.radius_m} & {r.group} & {r['var']} & ") + smp + mm(f" & {r.n_sites} & {r.n_months} & {r.r_pooled:.2f} & {r.r_within:.2f} & {r.r_site_means:.2f} & {r.bias_pooled:.2f} & {r.rmse_pooled:.2f} & {r.mae_site_means:.2f}"))
tow_tab = tex_table(("Tower statistics by sample and averaging radius.",
                     "Modelled fluxes averaged within 250, 500 and 1{,}000\\,m of each tower. NEE: constrained model (g\\,C\\,m$^{-2}$\\,d$^{-1}$); ET: uncapped model (mm\\,d$^{-1}$). Sample: all available site-months (as plotted in Fig.~5a,b of the main text) or sites with at least six months (as in Supplementary Table~\\ref{tab:tower_skill}); all urban sites have at least six months. $r$ within: after removing each site's mean; $r$ sites: correlation of site means. Bias and RMSE pooled over site-months; MAE of site means. Urban NEE observations include fossil-fuel and human emissions."),
                    "tab:tower_samples", "rllcrrrrrrrr", "Radius & Group & Flux & Sample & Sites & Months & $r$ pooled & $r$ within & $r$ sites & Bias & RMSE & MAE sites",
                    rows, size="scriptsize")
v5 = ts[(ts.radius_m == 500) & (ts.group == "vegetated") & (ts["var"] == "NEE")].set_index("sample")
rep("Supplementary Table~\\ref{tab:towers} lists the metrics within 500\\,m; metrics at 250 and 1{,}000\\,m were similar.",
    "Supplementary Table~\\ref{tab:towers} lists the metrics within 500\\,m, and Supplementary Table~\\ref{tab:tower_samples} the pooled statistics for each radius and sample. Modelled ET at the towers is uncapped. "
    f"With all available site-months, constrained NEE at the nine vegetated towers correlated with observations at $r={v5.loc['all site-months'].r_pooled:.2f}$ ({int(v5.loc['all site-months'].n_months)} months), and at $r={v5.loc['>= 6 months'].r_pooled:.2f}$ for the seven towers with at least six months ({int(v5.loc['>= 6 months'].n_months)} months). The model was too strong a sink at all seven of these towers; of the two towers with fewer months, US-IND (4 months) was also biased towards uptake, whereas at US-INB (5 months, 75\\% mapped tree cover within 500\\,m) the model was too weak a sink (+1.04\\,g\\,C\\,m$^{{-2}}$\\,d$^{{-1}}$). Tower grouping follows the surface type at the tower, not the mapped surroundings: FR-Vin is grouped as urban fabric although 62\\% of its 500-m circle is mapped as trees.\n" + tow_tab)

# ---------------- captions of the Supplementary Figures
rep("in 40 cities predicted with the land-cover-dependent models and with models retrained without land cover.",
    "in 40 cities predicted with the main models and with models retrained without the plant functional type (PFT).")
rep("the long-term NEP level is constrained by independent net-to-gross production ratios and ET by precipitation on non-vegetated surfaces,",
    "the long-term NEP level is constrained by net-to-gross production ratios from ForC forest plots and FLUXNET towers and ET by precipitation on non-vegetated surfaces,")

# ---------------- audit note (new Supplementary Note)
au = (V8 / "audit.txt").read_text(encoding="utf-8")
mon = re.findall(r"^\s+(\d+)\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)$", au, flags=re.M)
m1 = re.search(r"pixel \((\d+), (\d+)\) lat ([\d.-]+) lon ([\d.-]+)", au)
m2 = re.search(r"annual (\d+): GPP ([\d.]+) \(implementation ([\d.]+)\), NEP_ml = -NEE ([\d.]+) \(implementation ([\d.]+)\)", au)
m3 = re.search(r"\((\d+) valid years\): mean GPP ([\d.]+), mean NEP_ml ([\d.]+), range \[([\d.]+), ([\d.]+)\] -> NEP_c ([\d.]+)", au)
m4 = re.search(r"summary raster: NEP_ml_all (\d+), NEP_c_all (\d+), GPP_all (\d+)", au)
m5 = re.search(r"mapped area \(pixels with a 2016-2025 mode label\): ([\d.]+) km2", au)
m6 = re.search(r"NEP_c_all: valid area ([\d.]+) km2; total ([\d.]+) Tg C yr-1; rate on mapped area ([\d.]+), on valid area ([\d.]+)", au)
m7 = re.search(r"results_city.csv: [\d.]+ km2, NEP_c ([\d.]+) Tg C yr-1, ([\d.]+)", au)
m8 = re.search(r"trees: mapped ([\d.]+) km2 \(([\d.]+)% of mapped; ([\d.]+)% of valid\), positive NEP_c ([\d.]+) Gg C of ([\d.]+) \(([\d.]+)%\) -> ratio ([\d.]+) \(mapped-area denominator\), ([\d.]+)", au)
mrows = [mm(f"{m} & {d} & {float(g):.3f} & {float(n):.3f}") for m, d, g, n in mon]
pix_tab = tex_table(("Worked pixel-year.", f"Madrid, tree pixel at {float(m1.group(3)):.5f}$^\\circ$N, {abs(float(m1.group(4))):.5f}$^\\circ$W, {m2.group(1)}: monthly mean daily GPP and NEE (g\\,C\\,m$^{{-2}}$\\,d$^{{-1}}$) as stored in the 30-m flux GeoTIFF (integers $\\times10^{{-3}}$)."),
                    "tab:audit_pixel", "rrrr", "Month & Days & GPP & NEE", mrows, size="scriptsize")
audit = ("\\suppnote{Worked pixel-year and city}\\label{note:audit}\n"
         f"To check the aggregation end to end, one pixel-year and one city were recomputed with an independent implementation (plain loops over the stored monthly values; step 21). For the Madrid tree pixel of Supplementary Table~\\ref{{tab:audit_pixel}}, all twelve months of {m2.group(1)} are valid, so the annual flux $F=365\\sum_m d_m\\bar f_m/\\sum_m d_m$ is {float(m2.group(2)):.1f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ for GPP and {float(m2.group(4)):.1f} for NEP ($=-$NEE), identical to the production code ({float(m2.group(3)):.1f} and {float(m2.group(5)):.1f}). "
         f"Over 2016--2025 ({m3.group(1)} valid years) the pixel's mean GPP was {float(m3.group(2)):.0f} and its mean model NEP {float(m3.group(3)):.0f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$; with the tree range of the arid group (the temperate ForC range, 0.061--0.221) the allowed level was {float(m3.group(4)):.0f}--{float(m3.group(5)):.0f}, so the constrained mean is {float(m3.group(6)):.0f}, matching the archived summary raster ({m4.group(2)}; unconstrained {m4.group(1)}, GPP {m4.group(3)}). "
         f"For Madrid as a whole, the mapped area is {float(m5.group(1)):.2f}\\,km$^2$ and the area with a valid mean {float(m6.group(1)):.2f}\\,km$^2$; summing the archived constrained NEP times pixel area gives {float(m6.group(2)):.5f}\\,Tg\\,C\\,yr$^{{-1}}$, identical to the class and city tables ({float(m7.group(1)):.5f}), that is {float(m6.group(3)):.1f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ on mapped area (as reported) or {float(m6.group(4)):.1f} on valid area. "
         f"Trees cover {float(m8.group(1)):.2f}\\,km$^2$ ({float(m8.group(2)):.2f}\\% of mapped and {float(m8.group(3)):.2f}\\% of valid area) and supply {float(m8.group(6)):.1f}\\% of positive NEP, a contribution ratio of {float(m8.group(7)):.2f} with the mapped-area denominator used in the paper and {float(m8.group(8)):.2f} with the valid-area denominator. "
         "All figures, tables and numbers of this version were regenerated from one frozen export of the analysis tables, with a checksum manifest (step 22); the Source Data file contains the values behind each display.\n" + pix_tab)
rep("\\clearpage\\suppnote{Urban tower evaluation}", audit + "\\clearpage\\suppnote{Urban tower evaluation}")

# ---------------- city table caption
rep("trees: tree share of mapped area and of positive NEP (\\%) and their ratio; ET$_c$/$P$ with IMERG precipitation.}",
    "trees: tree share of mapped area and of positive NEP (\\%) and their ratio; ET$_c$/$P$ with IMERG precipitation. Values are rounded; unrounded values and the other city-level fields are in the Source Data file.}")

assert "land-cover-free" not in s, [l[:80] for l in s.splitlines() if "land-cover-free" in l]
assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", s), "CJK characters found"
(G / "supplementary_v8.tex").write_text(s, encoding="utf-8", newline="\n")
print("wrote supplementary_v8.tex", len(s))

# ---------------- layout: shrink over-wide tables (Iridis compile showed overfull tables at 39.5-mm margins)
s = (G / "supplementary_v8.tex").read_text(encoding="utf-8")


def _narrow(m):
    """sn-jnl tables need the tabular directly inside: narrow the column gaps, and put tables with >= 10 columns
    on a landscape page (pdflscape)"""
    blk = m.group(0)
    cols = len(re.sub(r"[^lrcp]", "", re.search(r"\\begin\{tabular\}\{([^}]*)\}", blk).group(1)))
    blk = blk.replace("\\centering", "\\centering\\setlength{\\tabcolsep}{%.1fpt}" % (3 if cols >= 8 else 4.5), 1)
    return ("\\begin{landscape}\n" + blk + "\n\\end{landscape}") if cols >= 10 else blk


s = re.sub(r"\\begin\{table\}\[h\]\\centering.*?\\end\{table\}", _narrow, s, flags=re.S)
_lv_old = r"Level constraint & Total (Tg\,C\,yr$^{-1}$) & City median (g\,C\,m$^{-2}$\,yr$^{-1}$) & Net sources & Tree ratio & Ratio $>1$ & Tree share of +NEP (\%)"
assert _lv_old in s
s = s.replace(_lv_old, r"Level constraint & Total & City median & Sources & Ratio & Ratio $>1$ & Trees +NEP (\%)")
_lv_cap = "Ratio: tree share of positive NEP divided by tree share of mapped area"
assert _lv_cap in s
s = s.replace(_lv_cap, r"Total: Tg\,C\,yr$^{-1}$; city median: g\,C\,m$^{-2}$\,yr$^{-1}$; Sources: cities with negative NEP. " + _lv_cap, 1)
k = s.index("\\begin{longtable}{llrrrrrrr}")
s = s[:k] + "{\\scriptsize\\setlength{\\tabcolsep}{3pt}\n" + s[k:]
k2 = s.index("\\end{longtable}", k) + len("\\end{longtable}")
s = s[:k2] + "}" + s[k2:]
k = s.index("\\begin{footnotesize}\\begin{longtable}{llcrrrrrrr}")
k2 = s.index("\\end{longtable}\\end{footnotesize}", k) + len("\\end{longtable}\\end{footnotesize}")
s = s[:k] + "\\begin{landscape}\n" + s[k:k2] + "\n\\end{landscape}" + s[k2:]
(G / "supplementary_v8.tex").write_text(s, encoding="utf-8", newline="\n")
print("layout fixed; landscape tables:", s.count("\\begin{landscape}"))
