"""Build supplementary_v6.tex from the v4 analysis outputs (preamble from supplementary.tex)."""
import numpy as np, pandas as pd, geopandas as gpd

G = r"D:\publications\urban_sust\manuscript_git"
D = r"D:\publications\urban_sust\data\v4"
A = D + r"\analysis"


def esc(s):
    return (str(s).replace("\\", "/").replace("&", "\\&").replace("%", "\\%").replace("_", " ")
            .replace("#", "\\#"))


def fix(s):
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


pre = open(G + r"\supplementary.tex", encoding="utf-8").read().split("\n")
idx = next(i for i, l in enumerate(pre) if l.startswith("% SUPPLEMENTARY NOTES"))
pre = "\n".join(pre[:idx + 2]).replace("% Supplementary Information for Nature Cities manuscript",
                                       "% Supplementary Information, v6 (2026-12-08), from supplementary.tex; rebuilt for the 254-city v4 analysis")
pre = pre.replace("\\begin{document}", "\\externaldocument[MAIN-]{sn-article_v6}\n\\begin{document}") if "xr" in pre else pre
out = [pre, ""]
P = out.append

# ---------------- Note 1 inputs
h = pd.read_csv(D + r"\harmonize_summary_all.csv")
P(r"\suppnote{Inputs, harmonisation and land-cover mapping}\label{note:inputs}")
P(r"""\textbf{City domains.} The study domains are the 254 GHS-UCDB R2024A urban-centre polygons with a 2025 population of at least two million (Supplementary Table~\ref{tab:city_list}). All rasters use a 1/3600$^\circ$ grid aligned with the global 0.05$^\circ$ grid (180 pixels per cell); pixels outside the polygon are not predicted.

\textbf{Greenness.} Monthly EVI2 $=2.5(\rho_{\mathrm{NIR}}-\rho_{\mathrm{red}})/(\rho_{\mathrm{NIR}}+2.4\rho_{\mathrm{red}}+1)$ was computed from HLS L30 and S30 v2.0 surface reflectance after Fmask screening of cloud, cloud shadow, adjacent cloud, snow/ice and water, and the monthly median was taken. The UFLUX models were trained with MODIS MCD43 EVI2, so HLS EVI2 was harmonised to MCD43C4 EVI2 per city: HLS pixels were averaged to 0.05$^\circ$ cells (cells with at least 50\%% valid pixels) and paired with MCD43C4 EVI2 of the same month (quality band 1, not gap-filled), and MCD43C4 $= a + b\,$HLS was fitted by ordinary least squares. Across cities the median correlation was %.2f (interquartile range %.2f--%.2f), the median slope %.2f and the median intercept %.3f; where a city had fewer than 30 pairs or $r<0.5$, the median coefficients of the cities fitted so far were used (%d cities). Months without a clear HLS observation were filled with the pixel's mean EVI2 of the same calendar month over 2016--2025.

\textbf{Land cover and plant functional type.} The annual Dynamic World label is the modal label of the year. For the flux models, labels were translated to the IGBP classes used in training: trees to the MODIS MCD12Q1 forest class of the 0.05$^\circ$ cell (IGBP 1--5 or 8), or else the city's most common forest class, or else by K\"oppen group (tropical evergreen broadleaf, arid woody savanna, temperate deciduous broadleaf, continental mixed, polar evergreen needleleaf); grass and built to grassland (10); flooded vegetation to permanent wetland (11); crops to cropland (12); shrub and scrub to open shrubland (7). Water, bare ground and snow/ice were not predicted, as in UFLUX v3.8, which excludes IGBP 15--17. Built pixels are therefore predicted with the grassland response and their greenness; no urban site was in training.
""" % (h.r.median(), h.r.quantile(.25), h.r.quantile(.75), h.b.median(), h.a.median(),
       int((h.source != "city").sum())))

# ---------------- Note 2 models + constraint
cv = pd.read_csv(D + r"\models\nee_cv_comparison.csv", index_col=0)
le = pd.read_csv(D + r"\models\le_cv_comparison.csv", index_col=0)
P(r"\suppnote{Flux models, cross-validation and the knowledge constraint}\label{note:models}")
P(r"""The NEE and LE models use the UFLUX v3.8 site table (598 sites) and XGBoost settings (500 trees, depth 6, learning rate 0.05, subsampling 0.8). Training used tower-footprint MCD43A4 EVI2; held-out sites were evaluated both with tower EVI2 (`station') and with the gridded MCD43C4 EVI2 that the maps use (`product'). Folds were grouped by site (five-fold GroupKFold). The direct NEE model was preferred over the difference of the GPP and respiration models because it had higher monthly skill; neither reproduced the variance of site-mean NEE (Supplementary Table~\ref{tab:model_cv}).""")
rows = []
for name, d in [("NEE", cv), ("LE", le)]:
    for k, r in d.iterrows():
        rows.append((name, k.replace("diff_v38", "Reco$-$GPP (v3.8)").replace("_", " "), int(r.n), r.R2, r.RMSE, r.MBE,
                     r.R2_anom, r.R2_site_mean))
P(r"\begin{table}[h]\centering\small")
P(r"\supptablecaption{Leave-site-out cross-validation of the monthly flux models.}{NEE in g\,C\,m$^{-2}$\,d$^{-1}$, LE in W\,m$^{-2}$. $R^2_{\mathrm{anom}}$: monthly anomalies from each site's mean seasonal cycle; $R^2_{\mathrm{site}}$: site means. The models used for the maps are NEE M\_HEAT and LE M\_SOIL.}\label{tab:model_cv}")
P(r"\begin{tabular}{llrrrrrr}\toprule Flux & Model $|$ EVI2 & $n$ & $R^2$ & RMSE & Bias & $R^2_{\mathrm{anom}}$ & $R^2_{\mathrm{site}}$\\\midrule")
for r in rows:
    P("%s & %s & %d & %.2f & %.2f & %.2f & %.2f & %.2f\\\\" % r)
P(r"\bottomrule\end{tabular}\end{table}")
pr = pd.read_csv(D + r"\models\nep_gpp_prior.csv", index_col=0)
fc = pd.read_csv(D + r"\models\forc_nep_gpp_ratio.csv").set_index("KG")
P(r"""\textbf{Knowledge constraint.} Each vegetated pixel's 2016--2025 mean NEP was clipped to the interquartile range of NEP/GPP of its modal class times its mean GPP, keeping the model's anomalies (Methods). Tree ranges came from ForC forest plots reporting both NEP and GPP, by K\"oppen group (tropical %d, temperate %d, continental %d plots; the single arid plot was not used, arid cities take the temperate range and the polar city the continental range). Other ranges came from the site-mean NEP/GPP of FLUXNET towers of the corresponding IGBP class with at least 12 months and mean GPP above 0.3\,g\,C\,m$^{-2}$\,d$^{-1}$. In leave-site-out tests, replacing the model's site-mean level by a prior level did not change monthly skill (all sites $R^2$ 0.44 with and without), but the tower NEP/GPP of tropical forests (0.28) exceeded the ForC tropical median (0.10); the unconstrained model is therefore reported as an upper bound.""" % (fc.loc["A", "n_sites"], fc.loc["C", "n_sites"], fc.loc["D", "n_sites"]))
P(r"\begin{table}[h]\centering\small")
P(r"\supptablecaption{NEP/GPP ranges used for the knowledge constraint.}{Quartiles $q_{25}$ and $q_{75}$ bound the constrained level; the median defines the lower-sensitivity estimate.}\label{tab:priors}")
P(r"\begin{tabular}{llrrr}\toprule Class & Source & $q_{25}$ & Median & $q_{75}$\\\midrule")
lab = {"trees_A": ("Trees, tropical (A)", "ForC"), "trees_B": ("Trees, arid (B; temperate range)", "ForC"),
       "trees_C": ("Trees, temperate (C)", "ForC"), "trees_D": ("Trees, continental (D)", "ForC"),
       "trees_E": ("Trees, polar (E; continental range)", "ForC"), "grass": ("Grass", "FLUXNET IGBP 10"),
       "crops": ("Crops", "FLUXNET IGBP 12"), "shrub": ("Shrub and scrub", "FLUXNET IGBP 6, 7"),
       "flooded": ("Flooded vegetation", "FLUXNET IGBP 11")}
for k, r in pr.iterrows():
    P("%s & %s & %.3f & %.3f & %.3f\\\\" % (*lab[k], r.q25, r["median"], r.q75))
P(r"\bottomrule\end{tabular}\end{table}")

# ---------------- Note 3 water
rc = pd.read_csv(A + r"\results_city.csv").set_index("city_id")
P(r"\suppnote{Water-supply constraint and ET/P}\label{note:water}")
P(r"""The LE model predicts 300--450\,mm\,yr$^{-1}$ over desert built and bare surfaces, beyond its driest training site (annual precipitation $\approx$160\,mm). ET was therefore limited to precipitation on the non-vegetated fraction of each pixel (Methods), using annual GPM IMERG V07 precipitation, because ERA5-Land precipitation is strongly low on some tropical coasts (for example 462 versus 1{,}186\,mm\,yr$^{-1}$ in Salvador). The constraint changes ET only where ET exceeds precipitation; the city median ET/P was 0.61 with and without it. Supplementary Table~\ref{tab:etp} lists the cities with ET/P above one.""")
e = rc[rc.ET_c_P > 1].sort_values("ET_c_P", ascending=False)
P(r"\begin{table}[h]\centering\footnotesize")
P(r"\supptablecaption{Cities with evapotranspiration exceeding precipitation.}{2016--2025 means; $P$ from IMERG V07; ET model estimate (upper bound) and water-supply-constrained ET$_c$. $^\dagger$Precipitation below the driest training tower.}\label{tab:etp}")
P(r"\begin{tabular}{lcrrrr}\toprule City & K\"oppen & $P$ (mm) & ET (mm) & ET$_c$ (mm) & ET$_c$/$P$\\\midrule")
for k, r in e.iterrows():
    P("%s%s & %s & %.0f & %.0f & %.0f & %.2f\\\\" % (esc(k.rsplit("_", 0)[0]).replace(" ", " "), "$^\\dagger$" if r.outside_training_P else "", r.KG, r.P_imerg, r.ET_mm, r.ET_c_mm, r.ET_c_P))
P(r"\bottomrule\end{tabular}\end{table}")

# ---------------- Note 4 transitions
P(r"\suppnote{Land-cover transition pathways}\label{note:transitions}")
P(r"""Transitions compare the modal Dynamic World class of 2016--2020 ($T_0$) and 2021--2025 ($T_1$). Pathways: \emph{urbanisation}, any class to built; \emph{greening}, built, bare, water, flooded vegetation or crops to trees, grass or shrub; \emph{clearing}, trees, grass, shrub, crops or flooded vegetation to bare ground; \emph{agricultural expansion}, trees, grass or shrub to crops; \emph{inundation}, any transition to or from water or flooded vegetation not covered above; \emph{other}, the remaining transitions (mainly among vegetation classes and built to crops). The adjusted difference subtracts the mean NEP change of unchanged pixels of the same initial class in the same city; transitions with fewer than 50 pixels in a city were not used. Because the constraint shifts only each pixel's mean level, NEP changes are the same for the constrained, unconstrained and median-ratio estimates.""")
exec(open("<local scratch file>").read().split("# transitions with explicit pathway definitions")[1].split("print(\"\\n== pathways")[0], ns := {"pd": pd, "np": np, "A": A + "\\"}); tc, summ = ns["tc"], ns["summ"]
tab = tc.groupby("path").apply(summ, include_groups=False)
P(r"\begin{table}[h]\centering\small")
P(r"\supptablecaption{NEP changes by transition pathway.}{Area of transition over all cities; adjusted difference in g\,C\,m$^{-2}$\,yr$^{-1}$ (area-weighted mean and median over cities); share of cities with a positive city-mean adjusted difference.}\label{tab:pathways}")
P(r"\begin{tabular}{lrrrrr}\toprule Pathway & Area (km$^2$) & Cities & Adjusted (mean) & Adjusted (city median) & Cities $>0$ (\%)\\\midrule")
for k, r in tab.sort_values("km2", ascending=False).iterrows():
    P("%s & %.0f & %d & %.0f & %.0f & %.0f\\\\" % (k.replace("->", "$\\rightarrow$").capitalize(), r.km2, r.n_city, r.adj_mean, r.adj_city_median, 100 * r.share_pos))
P(r"\bottomrule\end{tabular}\end{table}")

# ---------------- Note 5 socio
s = pd.read_csv(A + r"\results_socio_city.csv", index_col=0)
P(r"\suppnote{Population and night-time lights}\label{note:socio}")
rat = s.pop_2025 / s.ghsl_pop_2025
P(r"""VIIRS annual composites V2.1 (2016--2021) and V2.2 (2022--2025) were used with the `average' band, as previously; `average\_masked' and the cloud-free coverage (minimum %.0f days, median %.0f days per city-year) were kept for quality control. The median 2022/2021 city ratio (1.01) was similar to neighbouring year pairs (1.05--1.06), indicating no version step. WorldPop R2024B constrained population was summed inside each urban centre at 100\,m; cross-border centres summed all overlapping country rasters. The WorldPop/GHS-UCDB population ratio for 2025 had a median of %.2f (interquartile range %.2f--%.2f) but was low in dense Indian cities (for example Mumbai %.2f); per-capita NEP computed with GHS-UCDB population was rank-correlated with the WorldPop version at 0.99. The coupling null permutes the order of the nine annual NTL differences identically for all pixels of a city (500 permutations).""" % (
    pd.read_csv(A + r"\city_year_ntl.csv").cf_cvg_mean.min(), pd.read_csv(A + r"\city_year_ntl.csv").cf_cvg_mean.median(),
    rat.median(), rat.quantile(.25), rat.quantile(.75), rat["Mumbai_India"]))

# ---------------- Note 6 drivers
w = pd.read_csv(A + r"\driver_within_city.csv"); ac = pd.read_csv(A + r"\driver_across_city.csv")
P(r"\suppnote{Predictor importance}\label{note:drivers}")
P(r"""Within-city models used up to 20{,}000 random 30-m pixels per city with valid NEP. Theoretical light-use efficiency and intrinsic water-use efficiency were computed with the P-model for C$_3$ vegetation from monthly temperature, VPD and surface pressure (from elevation) at 415\,ppm CO$_2$, averaged over months with mean temperature above 0\,$^\circ$C. Supplementary Table~\ref{tab:drivers} gives mean normalised importances.""")
G9 = ["EVI", "T", "Patm", "P", "VPD", "Rn", "LC", "LUE|LUE_th", "WUE|IWUE_th"]
names = {"EVI": "EVI2", "T": "Air temperature", "Patm": "Surface pressure", "P": "Precipitation", "VPD": "VPD",
         "Rn": "Net radiation", "LC": "Land cover", "LUE|LUE_th": "LUE (apparent $|$ theoretical)",
         "WUE|IWUE_th": "WUE (apparent $|$ IWUE theoretical)"}
P(r"\begin{table}[h]\centering\footnotesize")
P(r"\supptablecaption{Mean normalised predictor importance in within-city models of NEP.}{Ridge: absolute standardised coefficients; XGB: permutation importance; mean over 254 cities. `Top' is the number of cities in which the predictor ranked first in XGBoost.}\label{tab:drivers}")
P(r"\begin{tabular}{lrrrrrr}\toprule & \multicolumn{3}{c}{Apparent (GPP-dependent)} & \multicolumn{3}{c}{GPP-free}\\ Predictor & Ridge & XGB & Top & Ridge & XGB & Top\\\midrule")
for g in G9:
    v = []
    for st in ["apparent", "theoretical"]:
        q = w[(w.target == "NEP_c") & (w.set == st)]
        top = (q[[f"xgb_{x}" for x in G9]].idxmax(axis=1) == f"xgb_{g}").sum()
        v += [q[f"ridge_{g}"].mean(), q[f"xgb_{g}"].mean(), top]
    P("%s & %.2f & %.2f & %d & %.2f & %.2f & %d\\\\" % (names[g], *v))
q1 = w[(w.target == "NEP_c") & (w.set == "apparent")]; q2 = w[(w.target == "NEP_c") & (w.set == "theoretical")]
P(r"\midrule Median XGB test $R^2$ & & %.2f & & & %.2f & \\" % (q1.r2_xgb.median(), q2.r2_xgb.median()))
P(r"\bottomrule\end{tabular}\end{table}")
an = ac[ac.target == "NEP_c"].sort_values("xgb_imp", ascending=False)
P(r"Across cities, the XGBoost model of city NEP had a cross-validated $R^2$ of %.2f (ridge %.2f); importances: %s. For log ET/P the cross-validated $R^2$ was %.2f, with precipitation dominant (%.2f)." % (
    an.r2_xgb_cv.iloc[0], an.r2_ridge.iloc[0],
    ", ".join("%s %.2f" % (f.replace("_th", " (theoretical)").replace("Patm", "surface pressure").replace("lucc", "transition share"), x) for f, x in zip(an.feature, an.xgb_imp)),
    ac[ac.target == "Rw"].r2_xgb_cv.iloc[0], ac[(ac.target == "Rw") & (ac.feature == "P")].xgb_imp.iloc[0]))

# ---------------- towers table
tm = pd.read_csv(A + r"\tower_metrics.csv"); tm = tm[tm.radius == 500]
P(r"\clearpage\suppnote{Urban tower evaluation}\label{note:towers}")
P(r"""Monthly observed means were derived from half-hourly data (QC flag $\le1$ where given, $|$NEE$|<50\,\mu$mol\,m$^{-2}$\,s$^{-1}$, LE between $-100$ and 800\,W\,m$^{-2}$) as the mean of the mean diurnal cycle; M\"unster towers provided daily gap-filled sums (month used with at least 20 days). Supplementary Table~\ref{tab:towers} lists the metrics within 500\,m; metrics at 250 and 1{,}000\,m were similar.""")
P(r"\begin{longtable}{llrrrrrrr}")
P(r"\supptablecaption{Evaluation at urban eddy-covariance towers (500\,m).}{Group: vegetated (turfgrass, cropland) or urban fabric. NEE and NEE$_c$ (unconstrained and constrained model) in g\,C\,m$^{-2}$\,d$^{-1}$, ET in mm\,d$^{-1}$; tree and built fractions of the 500-m circle.}\label{tab:towers}\\")
P(r"\toprule Site & Group & Var. & $n$ & Obs. & Model & Bias & $r$ & Trees/built\\\midrule\endfirsthead")
P(r"\toprule Site & Group & Var. & $n$ & Obs. & Model & Bias & $r$ & Trees/built\\\midrule\endhead")
for _, r in tm.iterrows():
    if r["var"] not in ("NEE", "NEE_c", "ET") or not np.isfinite(r.obs_mean):
        continue
    tb = "" if r.site.startswith("POOLED") else "%.2f/%.2f" % (r.frac_trees, r.frac_built)
    P("%s & %s & %s & %d & %.2f & %.2f & %.2f & %.2f & %s\\\\" % (esc(r.site), r.group, r["var"].replace("_c", "$_c$"), r.n, r.obs_mean, r.mod_mean, r.bias, r.r, tb))
P(r"\bottomrule\end{longtable}")

# ---------------- city list
cities = gpd.read_file(D + r"\cities_254.gpkg").set_index("city_id")
P(r"\clearpage")
P(r"\begin{footnotesize}\begin{longtable}{llcrrrrrr}")
P(r"\supptablecaption{The 254 study cities.}{GHS-UCDB R2024A urban centres with at least two million inhabitants in 2025, ordered by population. Pop.: GHS-UCDB 2025 population (millions); area of the urban centre; NEP: constrained biogenic NEP (g\,C\,m$^{-2}$\,yr$^{-1}$, 2016--2025); trees: tree share of mapped area and of positive NEP (\%); ET$_c$/$P$ with IMERG precipitation.}\label{tab:city_list}\\")
hd = r"\toprule City & Country & K\"oppen & Pop. & Area (km$^2$) & NEP & Trees area & Trees +NEP & ET$_c$/$P$\\\midrule"
P(hd + r"\endfirsthead"); P(hd + r"\endhead")
tb = cities.join(rc[["NEP_c_gCm2", "tree_area_%", "tree_NEP_c_%", "ET_c_P"]]).sort_values("GC_POP_TOT_2025", ascending=False)
for k, r in tb.iterrows():
    P("%s & %s & %s & %.1f & %.0f & %.0f & %.1f & %.1f & %.2f\\\\" % (
        esc(fix(r.GC_UCN_MAI_2025)), esc(fix(r.GC_CNT_GAD_2025)), r.KG, r.GC_POP_TOT_2025 / 1e6, r.GC_UCA_KM2_2025,
        r.NEP_c_gCm2, r["tree_area_%"], r["tree_NEP_c_%"], r.ET_c_P))
P(r"\bottomrule\end{longtable}\end{footnotesize}")
P(r"\end{document}")
open(G + r"\supplementary_v6.tex", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("written", sum(len(x) for x in out))
