r"""Build manuscript_git/sn-article_v8.tex from sn-article_v7.tex (second Codex check). Numbers come from the
frozen export (data/v4/analysis/v8/source_data: v7_numbers.txt, v8_numbers.txt and v8 tables). Never touches v5-v7."""
import re
from pathlib import Path
import numpy as np, pandas as pd

G = Path(r"D:\publications\urban_sust\manuscript_git")
SRC = Path(r"D:\publications\urban_sust\data\v4\analysis\v8\source_data"); V8 = SRC / "analysis" / "v8"
s = (G / "sn-article_v7.tex").read_text(encoding="utf-8")
dr = pd.read_csv(V8 / "v8_dry.csv", index_col=0); er = pd.read_csv(V8 / "dry_city_error.csv").iloc[0]
fc = pd.read_csv(V8 / "fold_prior_cv.csv").set_index(["group", "variant"]).loc["all vegetated"]
ts = pd.read_csv(V8 / "v8_tower_samples.csv"); den = pd.read_csv(V8 / "v8_denominators.csv", index_col=0)
I9 = dr[dr.elig_imerg]; E19 = dr[dr.elig_era5]
rob = I9[I9.exceed_all_fv_imerg & I9.exceed_all_fv_era5 & (I9.ETc_adj_e_q75 > np.maximum(I9.tree_P_imerg, I9.tree_P_era5))]
notrob = ", ".join(I9.name[~I9.index.isin(rob.index)])
t5 = ts[ts.radius_m == 500].set_index(["group", "var", "sample"])
va, v6 = t5.loc[("vegetated", "NEE", "all site-months")], t5.loc[("vegetated", "NEE", ">= 6 months")]
ea, e6 = t5.loc[("vegetated", "ET", "all site-months")], t5.loc[("vegetated", "ET", ">= 6 months")]
n_era_only = int((E19.elig_era5 & ~E19.elig_imerg).sum())


def rep(old, new, count=1):
    global s
    assert old in s, old[:100]
    s = s.replace(old, new, count)


# ------------------------------------------------------------ header, files
rep("\\externaldocument[SI-]{supplementary_v7}", "\\externaldocument[SI-]{supplementary_v8}")
s = s.replace("Figures/v7/", "Figures/v8/")
rep("\\bibliography{sn-bibliography_v7}% v7 copy of the bibliography (adds chapin2006reconciling, velasco2016does)",
    "\\bibliography{sn-bibliography_v8}% v8: dataset records verified (DataCite/Crossref/provider pages)")
rep("% unit definitions, consistency fixes. SI built by code/v4/18_make_si_v7.py; figures by code/v4/15_figures_v7.py.",
    "% unit definitions, consistency fixes. SI built by code/v4/18_make_si_v7.py; figures by code/v4/15_figures_v7.py.\n"
    "% v8 (2026-12-08): second Codex check: claims aligned with tested quantities (primary scenario, model scenarios),\n"
    "% fold-calibrated constraint (step 19), dry-city sensitivity (step 20), pixel/city audit (step 21), one frozen export\n"
    "% for all displays (step 22), verified dataset citations. Text built by code/v4/23_make_main_v8.py.")
rep("% v6 title: Disproportionate tree carbon uptake and sustainable urban greening beyond green-space area\n\\title[Article Title]{Urban trees supply disproportionate modelled net carbon uptake but evaporate more than rainfall in dry cities}",
    "% v6 title: Disproportionate tree carbon uptake and sustainable urban greening beyond green-space area\n"
    "% v7 title: Urban trees supply disproportionate modelled net carbon uptake but evaporate more than rainfall in dry cities\n"
    "\\title[Article Title]{Modelled carbon uptake and water use of urban trees across 254 cities}")

# ------------------------------------------------------------ abstract
a0 = s.index("\\abstract{"); a1 = s.index("}\n\n\\keywords")
abstract = ("Urban greening is usually planned by area rather than by carbon gain or water use. "
            "We modelled monthly 30-m net ecosystem production (NEP) and evapotranspiration (ET) for 2016--2025 in all 254 urban centres with at least two million inhabitants, using flux-tower-trained models with long-term NEP constrained by forest-plot and flux-tower ratios. "
            "In the primary scenario, trees covered a median 8\\% of mapped area but supplied 27\\% of positive NEP, more than their area share in every city (median 3.3-fold); alternative constraints and models without plant functional type gave 2.4--3.7-fold, with the contrast in at least 223 cities. "
            "Trees' share of positive NEP exceeded their share of ET in 223 of 226 cities. "
            "In nine cities with satellite rainfall below 500\\,mm, modelled tree ET exceeded rainfall under both precipitation products, a scenario no dry-city tower can yet test. "
            "Urban towers support seasonal dynamics but not site-level sink strength.")
s = s[:a0] + "\\abstract{" + abstract + s[a1:]
nw = len(re.sub(r"\\[a-z]+|[{}$]", " ", abstract).split())

# ------------------------------------------------------------ introduction
rep("Cities house more than half of the world's population and account for a large share of global carbon emissions \\cite{un2018world, UNEP2024CitiesClimateChange, deng2025global}.",
    "Cities house more than half of the world's population, and urban areas account for about two-thirds of global CO$_2$ and CH$_4$ emissions when emissions are attributed to consumption in cities \\cite{un2018world, lwasa2022urban, UNEP2024CitiesClimateChange}.")
rep("Fluxes come from UFLUX machine-learning models trained on 598 eddy-covariance sites \\cite{zhu2025uflux, pastorello2020fluxnet},",
    "Fluxes come from UFLUX machine-learning models trained on 598 eddy-covariance sites \\cite{zhu2025uflux, pastorello2020fluxnet, pastorello2025shuttle},")
rep("we constrained each vegetated pixel's mean net-to-gross production ratio with independent forest-plot and flux-tower ranges \\cite{andersonteixeira2018forc},",
    "we constrained each vegetated pixel's mean net-to-gross production ratio with ranges from forest plots in the ForC database and from flux towers of the training set \\cite{andersonteixeira2018forc, andersonteixeira2021carbon},")
rep("by repeating the analysis with a common constraint for all vegetation and with flux models trained without land cover.",
    "by repeating the analysis with a common constraint for all vegetation and with flux models trained without the plant functional type (PFT) derived from land cover.")

# ------------------------------------------------------------ results 1
rep("biogenic NEP summed to 20.7\\,Tg\\,C\\,yr$^{-1}$. Alternative choices",
    "biogenic NEP summed to 20.7\\,Tg\\,C\\,yr$^{-1}$ in the primary scenario. Alternative choices")

# ------------------------------------------------------------ results 2 (tree contribution)
rep("\\textbf{a}, Tree share of mapped area versus tree share of positive NEP in all 254 cities. Positive NEP is the area-weighted sum of $\\max(\\mathrm{NEP},0)$ over pixels with a valid mean; source pixels are excluded from it, and signed shares are given in the text and Supplementary Table~\\ref{SI-tab:levels}.",
    "\\textbf{a}, Tree share of mapped area versus tree share of positive NEP in all 254 cities (primary scenario; the logarithmic axes extend to 0.001\\% so that Riyadh, Kuwait City and Mogadishu are shown). Positive NEP is the area-weighted sum of $\\max(\\mathrm{NEP},0)$ over pixels with a valid mean; source pixels are excluded from it, and signed class shares are given in Supplementary Table~\\ref{SI-tab:class_signed}.")
rep("Their share of positive NEP exceeded their share of area in every city (smallest ratio 1.09, Kozhikode),",
    "In the primary scenario their share of positive NEP exceeded their share of area in every city (smallest ratio 1.09, Kozhikode),")
rep("Pooled over all cities, trees occupied 11\\% of the mapped area and supplied 50\\% of signed NEP and 33\\% of positive NEP.",
    "Pooled over all cities, trees occupied 11\\% of the mapped area and supplied 50\\% of signed NEP and 33\\% of positive NEP (38--54\\% of signed NEP across the level choices; Supplementary Table~\\ref{SI-tab:class_signed}). "
    f"Using the area with a valid flux mean instead of mapped area as the denominator gave a median ratio of {den.ratio_valid.median():.2f}, above one in {(den.ratio_valid > 1).sum()} cities.")
rep("The result did not depend on the class-specific constraint. Without any constraint",
    "The direction of the result was robust to the constraint and to the land-cover input, but its size and universality were not. Without any constraint")
rep("Nor did it depend on land cover as a model input: in 40 cities re-predicted with GPP, NEE and LE models trained without land cover, the median tree contribution ratio was 2.7",
    "In 40 cities re-predicted with GPP, NEE and LE models trained without the PFT, the median tree contribution ratio was 2.7")
rep("compared with 3.4 for the same cities with the land-cover-dependent models,", "compared with 3.4 for the same cities with the main models,")
rep("The land-cover-free NEE model had lower skill in cross-validation (35\\% versus 44\\% of monthly variance), so it is a test of the class contrast, not an alternative estimate.",
    "The NEE model without the PFT had lower skill in cross-validation (35\\% versus 44\\% of monthly variance), so it is a test of the class contrast, not an alternative estimate; because it keeps greenness, the annual land-cover mask and the attribution of pixels to classes, it shows that the contrast persists without the PFT, not which input produces it.")

# ------------------------------------------------------------ carbon-water
rep("\\caption{\\textbf{Trees supply a larger share of positive NEP than of evapotranspiration, but in dry cities their evapotranspiration exceeds precipitation.}",
    "\\caption{\\textbf{Trees supply a larger share of positive NEP than of evapotranspiration, and in dry cities their modelled evapotranspiration exceeds estimated rainfall.}")
rep("the dashed line marks ET equal to precipitation and the dotted line 500\\,mm, and the nine cities below 500\\,mm are labelled.",
    "the dashed line marks ET equal to precipitation and the dotted line 500\\,mm, and the nine cities below 500\\,mm are labelled; vertical bars span tree ET$_c$ over six pairs of greenness thresholds of the cap, with the lower end further reduced by the 75th-percentile ET overestimate at dry FLUXNET sites (Supplementary Table~\\ref{SI-tab:dry}).")
rep("This was not produced by the cap on non-vegetated ET: with unconstrained ET",
    "This was not produced by the cap on non-vegetated ET, which, where it acts, raises the tree share of ET and so lowers rather than raises this ratio: with unconstrained ET")
i0 = s.index("In the driest cities, however, tree evapotranspiration exceeded local rainfall.")
i1 = s.index("Over all 226 cities, mean tree ET$_c$ exceeded")
s = s[:i0] + (
    "In the driest cities, modelled tree evapotranspiration exceeded estimated rainfall. "
    "In all nine cities with IMERG precipitation below 500\\,mm and at least 1\\% tree cover (Alexandria, Denver, Kabul, Karachi, Multan, Rabat, Tehran, Tel Aviv and \\\"Ur\\\"umqi), mean ET$_c$ of tree pixels exceeded the precipitation at those pixels, "
    f"by a median factor of {(I9.ETc_main / I9.tree_P_imerg).median():.1f} with IMERG and {(I9['tree_ETc_era5_0.10_0.50'] / I9.tree_P_era5).median():.1f} with ERA5-Land precipitation (cap recomputed with ERA5-Land), in at least {int(I9.years_ETc_gt_P_imerg.min())} of the ten years in every city and for all six tested pairs of greenness thresholds of the cap (Fig.~\\ref{{fig-carbon_water}}c; Supplementary Table~\\ref{{SI-tab:dry}}). "
    f"The LE model overestimated annual ET at dry FLUXNET sites by a median of {100 * er.e_q50:.0f}\\% (75th percentile {100 * er.e_q75:.0f}\\%); after removing the 75th-percentile overestimate, tree ET$_c$ still exceeded the wetter of the two precipitation estimates in {len(rob)} of the nine cities (not in {notrob}). "
    f"Selecting dry cities with ERA5-Land instead ({len(E19)} cities, {n_era_only} of them not selected by IMERG, whereas Kabul and Denver exceed 500\\,mm in ERA5-Land), tree ET$_c$ exceeded rainfall in {(E19['tree_ETc_era5_0.10_0.50'] > E19.tree_P_era5).sum()} with ERA5-Land and {(E19.ETc_main > E19.tree_P_imerg).sum()} with IMERG precipitation. "
    "No eddy-covariance tower measures tree evapotranspiration in a dry city, so these exceedances are model scenarios. ") + s[i1:]

# ------------------------------------------------------------ transitions
rep("Part of the difference arises because the model response changes with the label: with the land-cover-free models (40 cities),",
    "Part of the difference arises because the model response changes with the label: with the models trained without the PFT (40 cities),")

# ------------------------------------------------------------ towers
rep("\\caption{\\textbf{Evaluation of the 30-m maps at urban and peri-urban eddy-covariance towers.} Monthly observed versus modelled (constrained) NEE (\\textbf{a}; 20 towers) and ET (\\textbf{b}; 18 towers) within 500\\,m of towers not used in training, separated into vegetated (turfgrass and cropland) and urban-fabric towers. \\textbf{c}, Site-mean bias (model minus observation) for NEE at vegetated towers and ET at all towers with at least six months; numbers give the months.",
    "\\caption{\\textbf{Evaluation of the 30-m maps at urban and peri-urban eddy-covariance towers.} Monthly observed versus modelled constrained NEE (\\textbf{a}; 20 towers) and uncapped ET (\\textbf{b}; 18 towers) within 500\\,m of towers not used in training, separated into vegetated (turfgrass and cropland) and urban-fabric towers; all available site-months are plotted, and the legends give the sites, months and correlation of each sample. \\textbf{c}, Site-mean bias (model minus observation) for NEE at vegetated towers and ET at all towers; numbers give the months, and hatched bars mark sites with fewer than six months, which are excluded from the site-level statistics in the text.")
i0 = s.index("The 30-m maps were evaluated at 20 urban and peri-urban eddy-covariance towers")
i1 = s.index("\\section*{Discussion}")
s = s[:i0] + (
    "The 30-m maps were evaluated at 20 urban and peri-urban eddy-covariance towers (9 vegetated, 11 in urban fabric; ET at 18 of them) in Indianapolis, Paris, Zurich, Munich, Berlin, M\\\"unster and Michigan, none of which was used in training (Fig.~\\ref{fig-towers}). "
    f"At vegetated towers (turfgrass and cropland), monthly constrained NEE within 500\\,m of the tower correlated with observations ($r={va.r_pooled:.2f}$ over all {int(va.n_months)} site-months of the nine towers; $r={v6.r_pooled:.2f}$ pooled and {v6.r_within:.2f} within sites for the seven towers with at least six months, {int(v6.n_months)} months). "
    f"At all seven of these towers the model was too strong a sink (median site bias $-0.38$, range $-3.14$ to $-0.05\\,\\mathrm{{g\\,C\\,m^{{-2}}\\,d^{{-1}}}}$), and their site means were not reproduced ($r={v6.r_site_means:.2f}$; Supplementary Table~\\ref{{SI-tab:tower_skill}}); of the two towers with fewer months, the model was too strong a sink at US-IND (4 months) but too weak at US-INB (5 months; $+1.04\\,\\mathrm{{g\\,C\\,m^{{-2}}\\,d^{{-1}}}}$). "
    f"ET matched closely at vegetated towers ($r={ea.r_pooled:.2f}$ and bias ${ea.bias_pooled:+.2f}\\,\\mathrm{{mm\\,d^{{-1}}}}$ over all {int(ea.n_months)} site-months; site-mean $r={e6.r_site_means:.2f}$ and bias ${e6.bias_pooled:+.2f}$ for the six towers with at least six months). ".replace("$+-", "$-").replace("$-0", "$-0") +
    "At towers in dense urban fabric, ET was reproduced with $r=0.75$ (0.87 within sites) and a bias of $+0.25\\,\\mathrm{mm\\,d^{-1}}$, whereas observed NEE ($7.4\\,\\mathrm{g\\,C\\,m^{-2}\\,d^{-1}}$) was dominated by fossil-fuel and human CO$_2$ emissions that the biogenic model does not represent. Statistics at 250 and 1{,}000\\,m were within 0.03 in correlation of those at 500\\,m (Supplementary Table~\\ref{SI-tab:tower_samples}). "
    "The towers therefore support the seasonal dynamics of NEE and the magnitude of ET, but not the long-term sink strength at individual sites; three towers have more than 60\\% mapped tree cover within 500\\,m (US-INA and US-INB, and FR-Vin, which is grouped as urban fabric), and none is in a dry climate. "
    f"In leave-site-out cross-validation at FLUXNET sites, the direct NEE model explained 44\\% of monthly variance but almost none of the variance among site means, which motivated the constraint on the long-term level; with class ranges recomputed inside each fold, the constraint reduced the error of held-out site-mean NEP from {fc.loc['ml'].RMSE:.0f} to {fc.loc['c_fold'].RMSE:.0f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ (root-mean-square) and raised the explained variance of site means from {100 * fc.loc['ml'].R2:.0f}\\% to {100 * fc.loc['c_fold'].R2:.0f}\\% (Supplementary Table~\\ref{{SI-tab:fold_prior}}). The evapotranspiration model explained 78\\% of monthly and 65\\% of site-mean variance.\n\n") + s[i1:]

# ------------------------------------------------------------ discussion
rep("Trees supplied more positive NEP than their area share in every city, a 3.3-fold median contribution that held across regions and climates. Two features of the analysis could have produced this by construction, and neither did.",
    "In the primary scenario trees supplied more positive NEP than their area share in every city, a 3.3-fold median contribution that held across regions and climates. Two features of the analysis could have produced this by construction; removing either changed its size but not its direction.")
rep("The flux models use land cover, translated into a plant functional type; yet models retrained without it retained most of the contrast",
    "The flux models use land cover, translated into a PFT; models retrained without the PFT retained most of the contrast")
rep("The contrast therefore arises mainly from the greenness, and hence the modelled GPP, of tree pixels. Its absolute level, however, rests on models that have little skill for long-term site balances and that were too strong a sink at the vegetated urban towers, so the share of uptake is more robust than its magnitude.",
    "These tests show that the contrast is not created by the PFT input or by class-specific ranges alone; they do not isolate which of the remaining inputs, such as greenness, the annual land-cover mask or the attribution of pixels to classes, produces it. Its absolute level rests on models that have little skill for long-term site balances, even after the constraint, and that were too strong a sink at seven of the nine vegetated urban towers, so the share of uptake is more robust than its magnitude, and the pooled sink of 20.7\\,Tg\\,C\\,yr$^{-1}$ is a model scenario.")
rep("In those cities, however, tree-pixel evapotranspiration exceeded local precipitation, so the carbon return of urban trees depends on water beyond contemporaneous rainfall \\cite{winbourne2020tree}, such as irrigation, lateral inflows or stored water \\cite{mcdonald2014water}.",
    "In nine IMERG-selected dry cities, modelled tree-pixel evapotranspiration exceeded estimated rainfall under both precipitation products and all tested cap thresholds. If confirmed by observations, this would mean that the carbon return of urban trees there depends on water beyond contemporaneous rainfall \\cite{winbourne2020tree}, such as irrigation, lateral inflows or stored water \\cite{mcdonald2014water}; as no dry-city tower is available, it remains a model scenario.")
rep("The result therefore identifies where the carbon benefit of trees has a water cost;", "The result therefore identifies where the carbon benefit of trees may have a water cost;")
rep("with land-cover-free models the difference fell to less than half but kept its sign in 39 of 40 cities, while agricultural expansion reversed sign, so only the direction of the vegetation-to-built and greening differences is robust to the model input.",
    "without the PFT the difference fell to less than half but kept its sign in 39 of 40 cities, while agricultural expansion reversed sign, so only the direction of the vegetation-to-built and greening differences is robust to the model input.")
rep("which we addressed with ratio constraints; the alternative level choices gave totals of 15--24\\,Tg\\,C\\,yr$^{-1}$, a scenario range rather than a statistical interval. The FLUXNET-derived ranges for grass, crops, shrub and flooded vegetation come from the training sites and are independent only of the urban towers. At vegetated urban towers the model remained too strong a sink at every site,",
    "which we addressed with ratio constraints that improved held-out site means only modestly; the alternative level choices gave totals of 15--24\\,Tg\\,C\\,yr$^{-1}$, a scenario range rather than a statistical interval. The FLUXNET-derived ranges for grass, crops, shrub and flooded vegetation come from the training sites and are independent only of the urban towers, although recomputing them within cross-validation folds gave almost the same held-out skill. At the seven vegetated urban towers with at least six months the model remained too strong a sink,")
rep("Fourth, the ET/P comparison cannot partition irrigation, lateral inflows and storage change, and in eight hyper-arid cities both ET and precipitation are uncertain.",
    "Fourth, the ET/P comparison cannot partition irrigation, lateral inflows and storage change; the dry-city exceedances depend on an ET model with no dry urban validation and on precipitation products that differ by up to a factor of two in some cities, and in eight hyper-arid cities both ET and precipitation are uncertain.")

# ------------------------------------------------------------ methods
rep("Urban-centre areas range from 135 to 6{,}624\\,km$^2$ (median 520\\,km$^2$; total 208{,}437\\,km$^2$).",
    "Urban-centre areas range from 135 to 6{,}624\\,km$^2$ (median 520\\,km$^2$; total 208{,}437\\,km$^2$ of mapped 30-m pixels) \\cite{melchiorri2024ucdb}.")
rep("from Harmonized Landsat and Sentinel-2 surface reflectance (HLS L30 and S30) \\cite{claverie2018hls},",
    "from Harmonized Landsat and Sentinel-2 surface reflectance (HLS L30 and S30 v2.0) \\cite{claverie2018hls, neigh2021hlsl30, neigh2021hlss30},")
rep("we therefore harmonised HLS EVI2 to MCD43C4 EVI2 for each city", "we therefore harmonised HLS EVI2 to MCD43C4 (Collection 6.1) EVI2 \\cite{schaaf2021mcd43c4} for each city")
rep("Meteorological and soil drivers were those of UFLUX v3.8 \\cite{zhu2025uflux}: ERA5-Land monthly air and soil temperature, vapour pressure deficit, radiation and precipitation \\cite{munoz2021era5}, GLEAM soil moisture and evaporative stress, K\\\"oppen climate class, elevation and soil texture, all on the 0.05$^\\circ$ grid (step 04).",
    "Meteorological and soil drivers were those of UFLUX v3.8 \\cite{zhu2025uflux}: monthly means of ERA5-Land daily air and soil temperature, vapour pressure deficit, radiation and precipitation \\cite{munoz2021era5, c3s2019era5land_hourly}, GLEAM v4.3a soil moisture and evaporative stress \\cite{miralles2025gleam4}, the K\\\"oppen--Geiger climate class \\cite{beck2018koppen}, elevation and soil texture, sampled from their native grids (0.1$^\\circ$ for ERA5-Land and GLEAM) to the 0.05$^\\circ$ cells (step 04).")
rep("(598 FLUXNET-type sites, 34{,}765 site-months for NEE and 23{,}488 for LE; steps 06, 07, 07b) \\cite{pastorello2020fluxnet},",
    "(598 eddy-covariance sites from the AmeriFlux, ICOS and TERN networks, distributed through the FLUXNET Shuttle and processed with ONEFlux; 34{,}765 site-months for NEE and 23{,}488 for LE; steps 06, 07, 07b) \\cite{pastorello2020fluxnet, pastorello2025shuttle, chu2023ameriflux},")
rep("(trees: the MODIS forest type of the 0.05$^\\circ$ cell,", "(trees: the MODIS MCD12Q1 forest type of the 0.05$^\\circ$ cell \\cite{friedl2022mcd12q1},")
rep("Supplementary Table~\\ref{SI-tab:mask} gives, for each modal class, the mapped area, the area with a valid mean and the share of predicted pixel-years, and all class means and shares below use the area with a valid mean.",
    "Supplementary Table~\\ref{SI-tab:mask} gives, for each modal class, the mapped area, the area with a valid mean and the share of predicted pixel-years. A worked pixel-year and city, recomputed independently, are given in Supplementary Note~\\ref{SI-note:audit} (step 21).")
rep("For trees they came from forest plots with both NEP and GPP in the ForC database \\cite{andersonteixeira2018forc},",
    "For trees they came from forest plots with both NEP and GPP in the ForC database \\cite{andersonteixeira2018forc, andersonteixeira2021carbon},")
rep("The FLUXNET-derived ranges were computed once from all training sites and were not refitted within cross-validation folds.",
    "The FLUXNET-derived ranges were computed once from all training sites for the maps. To evaluate the constraint on the long-term level it was designed to correct, we recomputed these ranges inside each cross-validation fold from the training sites only, applied them to the held-out sites and compared site-mean NEP bias, MAE, RMSE and $R^2$ with and without the constraint (step 19; Supplementary Table~\\ref{SI-tab:fold_prior}).")
rep("In leave-site-out tests the constraint left monthly skill unchanged.",
    f"In these tests the constraint left monthly skill unchanged and reduced the site-mean RMSE from {fc.loc['ml'].RMSE:.0f} to {fc.loc['c_fold'].RMSE:.0f}\\,g\\,C\\,m$^{{-2}}$\\,yr$^{{-1}}$ over {int(fc.loc['ml'].n_sites)} held-out vegetated sites; ranges from all sites gave {fc.loc['c_full'].RMSE:.0f}.")
rep("\\subsection*{Land-cover-free models}\\label{methods_nolc}", "\\subsection*{Models trained without the plant functional type}\\label{methods_nolc}")
rep("The carbon--water ratios were recomputed with unconstrained ET, and tree-pixel ET was compared with the precipitation of the 0.05$^\\circ$ cells of the tree pixels (area-weighted) from both IMERG and ERA5-Land, for the decadal mean and for each year (step 16).",
    "The carbon--water ratios were recomputed with unconstrained ET, and tree-pixel ET was compared with the precipitation of the 0.05$^\\circ$ cells of the tree pixels (area-weighted) from both IMERG and ERA5-Land, for the decadal mean and for each year (step 16). "
    "For the dry cities, defined by city-mean precipitation below 500\\,mm\\,yr$^{-1}$ in IMERG or in ERA5-Land and at least 1\\% tree cover, tree ET$_c$ was recomputed with the cap rainfall from either product and with six pairs of soil and full-canopy EVI2 thresholds (0.05/0.40 to 0.20/0.70), and was divided by $1+e$, where $e$ is the 50th, 75th or 90th percentile of the relative error of held-out annual site-mean ET at the FLUXNET sites with less than 600\\,mm of annual precipitation (step 20).")
rep("Sums run over pixels with a valid mean, and $S_k$ uses mapped area.",
    "Sums run over pixels with a valid mean, so pixels without one contribute nothing; $S_k$ uses mapped area, and city NEP rates divide the city total by the mapped area (rates and ratios with valid-area denominators are given in Supplementary Note~\\ref{SI-note:inputs}).")
rep("the INFLUX Indianapolis network (turfgrass, cropland and mixed urban towers), ICOS Cities towers in Paris, Munich and Zurich, Berlin (DE-BeR), two Michigan towers (US-MWS, US-MWU) and two M\\\"unster towers (steps 11a, 11b).",
    "the INFLUX Indianapolis network (turfgrass, cropland and mixed urban towers) \\cite{horne2025influx_turf, horne2025influx_urban, horne2025influx_ag}, ICOS Cities towers in Paris, Munich and Zurich \\cite{stagakis2025paris, stagakis2025munich, stagakis2025zurich}, Berlin (DE-BeR) \\cite{holtmann2025ber}, two Michigan towers (US-MWS, US-MWU) \\cite{chen2021usmws, chen2021usmwu} and two M\\\"unster towers (steps 11a, 11b). At DE-BeR the CO$_2$ flux without a storage term was used, because the release provides no NEE.")
rep("(V2.1 for 2016--2021, V2.2 for 2022--2025; average radiance) \\cite{elvidge2021viirs}", "(V2.1 for 2016--2021, V2.2 for 2022--2025; average radiance) \\cite{elvidge2021viirs, eog_vnl_v21v22}")
rep("Correlations are Spearman's rank correlations unless stated otherwise, and $P$ values are two-sided. Medians and interquartile ranges are across cities; intervals for city medians come from 2{,}000 bootstrap resamples of cities. The alternative NEP levels are scenarios and are not combined into a statistical interval. All fluxes are biogenic. City-level values behind all figures, unrounded, are given in Supplementary Table~\\ref{SI-tab:city_list} and in the data deposit.",
    "Correlations are Spearman's rank correlations unless stated otherwise, and $P$ values are two-sided. Medians and interquartile ranges are across cities; intervals for city medians come from 2{,}000 bootstrap resamples of cities. The alternative NEP levels are scenarios and are not combined into a statistical interval. All fluxes are biogenic. All figures, tables and numbers were regenerated from one frozen export of the analysis tables with a checksum manifest (step 22); rounded city values are listed in Supplementary Table~\\ref{SI-tab:city_list}, and the values behind each figure and table are in the Source Data file.")
d0 = s.index("\\subsection*{Data availability}"); d1 = s.index("\\subsection*{Acknowledgements}")
s = s[:d0] + (
    "\\subsection*{Data availability}\n"
    "Source data for all figures and tables are provided with this paper. The monthly 30-m flux grids and the frozen analysis export used for this version will be deposited at Zenodo before publication. All input data are publicly available: GHS-UCDB R2024A from the Joint Research Centre; Harmonized Landsat and Sentinel-2 surface reflectance, Dynamic World land cover, MODIS MCD43C4, GPM IMERG V07 and VIIRS annual night-time lights via Google Earth Engine; ERA5-Land from the Copernicus Climate Data Store; GLEAM v4.3a; FLUXNET Shuttle and urban eddy-covariance data from their providers (Methods); ForC; and WorldPop population grids.\n\n"
    "\\subsection*{Code availability}\n"
    "The analysis code (pipeline steps 01--23) will be released on GitHub and archived on Zenodo before publication.\n\n") + s[d1:]
rep("We thank the principal investigators and teams of the FLUXNET, AmeriFlux and ICOS sites used for training, and the providers of the urban eddy-covariance data: the INFLUX Indianapolis flux network, the ICOS Cities (PAUL) project for the Paris, Munich and Zurich towers, the Berlin DE-BeR tower, the Michigan US-MWS and US-MWU towers and the M\\\"unster urban towers.\n% v7 TODO: confirm the required acknowledgement wording and dataset DOIs with each tower provider before submission.",
    "We thank the principal investigators and teams of the AmeriFlux, ICOS and TERN sites used for training, distributed through the FLUXNET Shuttle, and the providers of the urban eddy-covariance data: the INFLUX Indianapolis flux network, the ICOS Cities (PAUL) project for the Paris, Munich and Zurich towers, the Berlin DE-BeR tower, the Michigan US-MWS and US-MWU towers and the M\\\"unster urban towers. Funding for the AmeriFlux data service was provided by the U.S. Department of Energy Office of Science.")

rep("The analysis was repeated with the land-cover-free models, in which the change of label does not change the model response.",
    "The analysis was repeated with the models trained without the PFT, in which the change of label does not change the PFT input.")
body = [l for l in s.splitlines() if not l.startswith("%")]
assert not any("and-cover-free" in l for l in body), [l[:80] for l in body if "and-cover-free" in l]
assert "TODO" not in s, [l[:80] for l in s.splitlines() if "TODO" in l]
assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", s), "CJK characters found"
(G / "sn-article_v8.tex").write_text(s, encoding="utf-8", newline="\n")
print("wrote sn-article_v8.tex; abstract words ~", nw)
