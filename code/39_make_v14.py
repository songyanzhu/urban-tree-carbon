r"""v14 step 39: sn-article_v14.tex and supplementary_v14.tex from v13 (Codex check of 2026-12-13,
D:\handover\codex_check_20261213\urban.md). Bibliography unchanged (sn-bibliography_v13.bib).
Supplementary Fig. 5 redrawn by 38b_framework_figure_v14.py (Figures/v14/ed5_framework.png).
usage: python 39_make_v14.py
"""
import re
from pathlib import Path

MS = Path(r"D:\publications\urban_sust\manuscript_git")
m = (MS / "sn-article_v13.tex").read_text(encoding="utf-8")
s = (MS / "supplementary_v13.tex").read_text(encoding="utf-8")


def rep(t, old, new, count=1):
    n = t.count(old)
    assert n == count, f"{n} x: {old[:100]}"
    return t.replace(old, new)


# ------------------------------------------------------------------ main text
m = rep(m, "\\externaldocument[SI-]{supplementary_v13}", "\\externaldocument[SI-]{supplementary_v14}")
m = rep(m, "Trees' share of positive NEP exceeded their share of ET in 223 of 226 cities. In nine cities with satellite rainfall below 500\\,mm\\,yr$^{-1}$, modelled tree ET exceeded rainfall at tree pixels under both precipitation products.",
        "In 223 of 226 cities with at least 1\\% tree cover, trees' share of positive NEP exceeded their share of capped ET. In nine of these cities with city-mean IMERG rainfall below 500\\,mm\\,yr$^{-1}$, tree ET exceeded tree-pixel rainfall for both products.")
m = rep(m, " A recent global assessment estimated urban CO$_2$ removal from green-space extent and biomass \\cite{rodriguezmendez2024assessing}.", "")
m = rep(m, "the logarithmic axes extend to 0.001\\% so that Riyadh, Kuwait City and Mogadishu are shown",
        "the logarithmic area axis extends to 0.001\\% to show Riyadh, Kuwait City and Mogadishu")
m = rep(m, " Colours denote K\\\"oppen climate groups. Relationships are cross-sectional.}", " Colours denote K\\\"oppen climate groups.}")
m = rep(m, "Trees exceeded their area share most consistently, followed by crops, grass, and shrub and scrub (Fig.~\\ref{fig-tree_contribution}b).",
        "Trees exceeded their area share in every eligible city, followed by grass, crops, and shrub and scrub in order of the fraction of eligible cities above one (Fig.~\\ref{fig-tree_contribution}b).")
m = rep(m, " Harvest removes much of the carbon taken up by crops, and mowing removes carbon where grass clippings are collected \\cite{chapin2006reconciling}.", "")
m = rep(m, "the dotted line 500\\,mm. Labelled: the nine cities with city-mean IMERG precipitation below 500\\,mm and at least 1\\% tree cover",
        "the dotted line marks 500\\,mm\\,yr$^{-1}$. Labels identify the nine cities with city-mean IMERG precipitation below 500\\,mm\\,yr$^{-1}$ and at least 1\\% tree cover")
m = rep(m, "(Supplementary Tables~\\ref{SI-tab:dry} and \\ref{SI-tab:dry_scen}; one table gives all dry-city values)",
        "(Supplementary Tables~\\ref{SI-tab:dry} and \\ref{SI-tab:dry_scen})")
m = rep(m, "The satellite product may underestimate rainfall over the complex terrain of Caracas.",
        "In Caracas, city-wide ET$_c$ was 1.16 times IMERG precipitation (Supplementary Table~\\ref{SI-tab:etp}).")
m = rep(m, "the conversion of built, bare, water or crop land to trees, grass or shrub",
        "the conversion of built surfaces, bare ground, water, flooded vegetation or crops to trees, grass or shrub")
m = rep(m, "Part of the difference arises because the model response changes with the label: with the models trained without the PFT (40 cities), conversion of vegetation to built surfaces was still associated with lower NEP in 39 of 40 cities, but the difference was smaller ($-65$ versus $-152\\,\\mathrm{g\\,C\\,m^{-2}\\,yr^{-1}}$; Supplementary Table~\\ref{SI-tab:noLC_transitions}).",
        "In the 40-city sensitivity analysis, the vegetation-to-built difference was $-65\\,\\mathrm{g\\,C\\,m^{-2}\\,yr^{-1}}$ with models trained without PFT and $-152\\,\\mathrm{g\\,C\\,m^{-2}\\,yr^{-1}}$ with the primary models, and it was negative in 39 of 40 cities without PFT (Supplementary Table~\\ref{SI-tab:noLC_transitions}).")
m = rep(m, "in 245 (median $-0.68$), largely because vegetation fraction declined with population density in every city (median $\\rho=-0.73$).",
        "in 245 (median $-0.68$). Vegetation fraction was negatively correlated with population density in every city (median $\\rho=-0.73$).")
m = rep(m, "Within cities, EVI2 ranked first in 244 of 254 per-city models, and land cover ranked second overall.",
        "In the within-city XGBoost models with GPP-free efficiency predictors, EVI2 ranked first in 244 of 254 cities, and land cover had the second-highest mean permutation importance.")
m = rep(m, "Among cities, net radiation, EVI2, precipitation and built-up share explained most of the variance in modelled city NEP.",
        "In the cross-city XGBoost model, the five highest-ranked predictors were net radiation, EVI2, surface pressure, built-up share and precipitation.")
m = rep(m, " Observed NEE at urban-fabric towers includes fossil-fuel and human CO$_2$ emissions, which the biogenic model does not represent. Site metrics", " Site metrics")
m = rep(m, "For the six vegetated towers with at least six months, site-mean ET had $r=0.97$ and a bias of $-0.02\\,\\mathrm{mm\\,d^{-1}}$.",
        "For the six vegetated towers with at least six months, the correlation across site means was $r=0.97$ and the pooled site-month bias $-0.02\\,\\mathrm{mm\\,d^{-1}}$.")
m = rep(m, "Such a water balance would require water beyond contemporaneous rainfall \\cite{winbourne2020tree}, supplied by irrigation, lateral inflows or depletion of stored water \\cite{mcdonald2014water}.",
        "This water balance requires irrigation, lateral inflows or depletion of stored water to supply the difference \\cite{winbourne2020tree}.")
m = rep(m, "Modelled NEE showed an uptake bias at all seven vegetated urban towers with at least six months of data and at eight of nine when the two shorter records were included.",
        "The uptake bias at vegetated urban towers limits confidence in the magnitude of long-term NEP.")
m = rep(m, "No urban site was in the training set, so built pixels are an extrapolation, flagged throughout.", "The training set contained no urban sites.")
m = rep(m, "The LE model has no training site drier than about 160\\,mm of annual precipitation and predicted 300--450\\,mm\\,yr$^{-1}$ over desert built and bare surfaces. We therefore limited the non-vegetated fraction of each pixel to the available rain, allowing the vegetated fraction to exceed it (irrigation):",
        "The driest LE training site received about 160\\,mm of annual precipitation. We capped the ET contribution from the non-vegetated fraction of each predicted pixel at that fraction times annual precipitation:")
m = rep(m, "Sums run over pixels with a valid mean, so pixels without one contribute nothing; $S_k$ uses mapped area, and city NEP rates divide the city total by the mapped area (rates and ratios with valid-area denominators are given in Supplementary Note~\\ref{SI-note:inputs}).",
        "Flux sums include pixels with a valid mean; both sums in $S_k$ include all mapped pixels, and city NEP rates divide the city total by the full mapped area (Supplementary Note~\\ref{SI-note:inputs} gives rates and ratios based on valid area).")
m = rep(m, "Cross-city summaries included cities in which the class covered at least 1\\% of the mapped area (steps 10, 12, 17); the median contribution ratio has a 95\\% interval from 2{,}000 bootstrap resamples of cities.",
        "The headline tree contribution ratio includes all 254 cities; the class comparisons of Fig.~\\ref{fig-tree_contribution}b and the 226-city tree carbon--water comparison include cities in which the class covered at least 1\\% of the mapped area (steps 10, 12, 17). The headline median contribution ratio has a 95\\% interval from 2{,}000 bootstrap resamples of cities.")
m = rep(m, "For towers with at least six months we report pooled correlation, correlation of anomalies from each site's mean (seasonal and interannual skill), correlation of site means and site-level bias, so that each site is weighted equally (step 17); no footprint model was available for all towers, and the 500-m circle approximates the footprint.",
        "For towers with at least six months we report pooled site-month correlation, correlation after subtracting each site's mean, correlation across site means and site-level bias (step 17); the site-mean correlation and site-level bias give each site equal weight. The 500-m circle approximates the flux footprint.")
m = rep(m, "All fluxes are biogenic.", "The modelled carbon fluxes represent biogenic exchange.")
m = rep(m, "All input data are publicly available: GHS-UCDB R2024A from the Joint Research Centre;",
        "The two M\\\"unster tower records were supplied by the operators and have no public release. All other input data are publicly available: GHS-UCDB R2024A from the Joint Research Centre;")

ab = re.search(r"\\abstract\{(.*?)\}\n", m, re.S).group(1)
words = len(re.sub(r"\$[^$]*\$|\\[a-z]+|[{}]", " ", ab.replace("\\,", "")).split())
print("abstract words:", words); assert words <= 150

# ------------------------------------------------------------------ supplement
s = rep(s, "in the other cities a signed share is not defined.", "this summary includes only cities with a positive total.")
s = rep(s, "The LE model predicts 300--450\\,mm\\,yr$^{-1}$ over desert built and bare surfaces, beyond its driest training site (annual precipitation $\\approx$160\\,mm). ET was therefore limited to precipitation on the non-vegetated fraction of each pixel (Methods),",
        "The driest LE training site received about 160\\,mm of annual precipitation. ET was limited to precipitation on the non-vegetated fraction of each predicted pixel (Methods),")
s = rep(s, "Sana a Yemen", "Sana'a Yemen")
s = rep(s, "Min/1.20: lowest of the twelve values divided by 1 plus the 75th-percentile ET overestimate at 71 dry FLUXNET sites.",
        "Adj.\\ min.: lowest of the twelve scenarios divided by $1+e_{75}$, where $e_{75}=0.20$ is the 75th-percentile relative ET overestimate at 71 dry FLUXNET sites.")
s = rep(s, "& Min/1.20 & Main & Joint\\\\", "& Adj.\\ min. & Main & Joint\\\\")
s = rep(s, "Joint: Min/1.20 exceeds it.", "Joint: Adj.\\ min. exceeds it.")
assert "Min/1.20" not in s, [x.start() for x in re.finditer("Min/1.20", s)]
s = rep(s, "The tree-share coefficient was close to zero after adjustment for K\\\"oppen group, region and precipitation, and adding tree share left leave-one-region-out prediction performance unchanged (Supplementary Table~\\ref{tab:composition}).",
        "After adjustment for K\\\"oppen group, region and precipitation, the fitted contrast was 5\\,g\\,C\\,m$^{-2}$\\,yr$^{-1}$, and adding tree share reduced the leave-one-region-out $R^2$ from 0.55 to 0.53 (Supplementary Table~\\ref{tab:composition}).")
s = rep(s, "on non-vegetated surfaces, and the maps are evaluated", "on the non-vegetated fraction of each predicted pixel, and the maps are evaluated")
s = rep(s, "Figures/v12/ed5_framework.png", "Figures/v14/ed5_framework.png", count=3)
# Supplementary Fig. 4 (socioeconomic) before Supplementary Fig. 3 (drivers): main text cites it first
blk = re.compile(r"\\begin\{figure\}\[p\]\n(?:(?!\\end\{figure\}).)*?\\label\{(fig-[a-z_]+)\}\n\\end\{figure\}\n", re.S)
figs = {x.group(1): x for x in blk.finditer(s)}
d, e = figs["fig-drivers"], figs["fig-socioeconomic"]
sep = s[d.end():e.start()]
assert d.end() < e.start() and sep.strip() == "", "figures not adjacent"
s = s[:d.start()] + e.group(0) + sep + d.group(0) + s[e.end():]

for t in (m, s):
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", t), "CJK"
(MS / "sn-article_v14.tex").write_text(m, encoding="utf-8")
(MS / "supplementary_v14.tex").write_text(s, encoding="utf-8")
print("wrote sn-article_v14.tex, supplementary_v14.tex")
