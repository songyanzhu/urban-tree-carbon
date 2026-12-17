r"""v15 step 42: sn-article_v15.tex and supplementary_v15.tex from v14 (loop round 1, CEE readiness).

Estimand named as modelled positive biogenic NEP with the scenario range; independent evaluation at five tree-dominated
towers in and near Tokyo, Beijing, Osaka and Seoul (steps 40, 41); the limited city-level validation stated once in the
Discussion. Title unchanged (the user's decision). Bibliography unchanged (sn-bibliography_v13.bib).
"""
import re
from pathlib import Path

MS = Path(r"D:\publications\urban_sust\manuscript_git")
A = Path(r"D:\publications\urban_sust\data\v4\analysis\v15")
m = (MS / "sn-article_v14.tex").read_text(encoding="utf-8")
s = (MS / "supplementary_v14.tex").read_text(encoding="utf-8")


def rep(t, old, new, count=1):
    n = t.count(old)
    assert n == count, f"{n} x: {old[:110]}"
    return t.replace(old, new)


# ------------------------------------------------------------------ main
m = rep(m, "\\externaldocument[SI-]{supplementary_v14}", "\\externaldocument[SI-]{supplementary_v15}")
m = rep(m, "In the primary scenario, trees covered a median 8\\% of mapped area and supplied a median 27\\% of positive NEP. Their uptake share exceeded their area share in every city, by a median factor of 3.3. Across four tested long-term levels, median ratios ranged from 2.4 to 3.7, and models trained without plant functional type gave 2.7 in 40 cities.",
        "Trees covered a median 8\\% of mapped area and supplied a median 27\\% of modelled positive biogenic NEP (17--32\\% across four long-term levels). Their uptake share exceeded their area share in every city, by a median factor of 3.3 (2.4--3.7 across levels). At five tree-dominated towers in or near cities and withheld from training, models reproduced monthly GPP and ET but not site-mean NEP.")
m = rep(m, "and evaluated the maps against urban eddy-covariance towers.",
        "and evaluated the maps against urban eddy-covariance towers and against five tree-dominated towers in or near study cities that were withheld from training.")
m = rep(m, "\\subsection*{Trees supply a disproportionate share of net uptake}", "\\subsection*{Trees supply a disproportionate share of modelled net uptake}")
m = rep(m, "\\caption{\\textbf{Trees contribute disproportionately to positive NEP.}", "\\caption{\\textbf{Trees contribute disproportionately to modelled positive NEP.}")
m = rep(m, "Trees were mapped in all 254 cities and covered a median of 8.0\\% of mapped area, but supplied a median of 27.0\\% of positive NEP (Fig.~\\ref{fig-tree_contribution}a).",
        "Trees were mapped in all 254 cities and covered a median of 8.0\\% of mapped area, but supplied a median of 27.0\\% of modelled positive biogenic NEP (Fig.~\\ref{fig-tree_contribution}a); across the four long-term levels the median share was 16.7--31.7\\% (Supplementary Table~\\ref{SI-tab:levels}).")
tree_par = (
    "These towers are turfgrass, cropland or urban sites, so we repeated the evaluation at the five FLUXNET forest towers with data in 2016--2025 inside or within 10\\,km of a study urban centre: JP-Fmt (Tama Hills, Tokyo) and CN-BeO (Olympic Forest Park, Beijing) inside urban centres, and JP-Yms (7.8\\,km from Osaka) and KR-Kw1 and KR-Kw2 (2.6--2.8\\,km from Seoul) outside them (Supplementary Fig.~\\ref{SI-fig-tree_towers} and Supplementary Table~\\ref{SI-tab:tree_towers}). "
    "JP-Fmt and JP-Yms were not in the training set, and the GPP, NEE and LE models were refitted without CN-BeO, KR-Kw1 and KR-Kw2. "
    "Trees covered 48--100\\% of the 500-m circles. Across 315 site-months, monthly GPP correlated with observations at $r=0.85$ (site means within $-32\\%$ to $+20\\%$), ET at $r=0.90$ with a bias of $-0.03\\,\\mathrm{mm\\,d^{-1}}$, and constrained NEE at $r=0.53$ (0.56 within sites). "
    "Site-mean NEP was not reproduced: the correlation across the five sites was $-0.19$, modelled NEP exceeded observed NEP by 97 to $455\\,\\mathrm{g\\,C\\,m^{-2}\\,yr^{-1}}$ at CN-BeO, JP-Yms and KR-Kw2 (the last an observed net source of $190\\,\\mathrm{g\\,C\\,m^{-2}\\,yr^{-1}}$) and was lower by 147 and 74 at JP-Fmt and KR-Kw1. "
    "Mean NEP over the five towers was 141 observed and $232\\,\\mathrm{g\\,C\\,m^{-2}\\,yr^{-1}}$ modelled.\n\n")
m = rep(m, "Pooled correlations at 250 and 1{,}000\\,m were within 0.03 of those at 500\\,m.",
        "Pooled correlations at 250 and 1{,}000\\,m were within 0.03 of those at 500\\,m.")  # anchor check
# new paragraph after the urban-tower paragraph (which ends with the evapotranspiration model CV sentence)
m = rep(m, "The evapotranspiration model explained 78\\% of monthly and 65\\% of site-mean variance.\n",
        "The evapotranspiration model explained 78\\% of monthly and 65\\% of site-mean variance.\n\n" + tree_par.rstrip("\n") + "\n")
m = rep(m, "Trees accounted for a disproportionate share of positive NEP within cities across regions and climates.",
        "Trees accounted for a disproportionate share of modelled positive NEP within cities across regions and climates.")
m = rep(m, "The uptake bias at vegetated urban towers limits confidence in the magnitude of long-term NEP.",
        "Modelled NEE was biased towards uptake at the seven vegetated urban towers, and at five tree-dominated towers site-mean NEP errors ranged from $-147$ to $+455\\,\\mathrm{g\\,C\\,m^{-2}\\,yr^{-1}}$ with no correlation across sites, although monthly GPP and ET agreed closely. No observation integrates NEP over a city or a land-cover class, so the class shares of positive NEP rest on the flux models and the constraint ranges and have not been tested against city-scale measurements.")
m = rep(m, "and the 500-m circle approximates the footprint.",
        "and the 500-m circle approximates the footprint.") if "and the 500-m circle approximates the footprint." in m else m
meth = ("Tree-dominated towers were the FLUXNET Shuttle forest sites inside, or within 10\\,km of, a study urban-centre polygon with flux data in 2016--2025 (JP-Fmt, JP-Yms, CN-BeO, KR-Kw1, KR-Kw2; wetland, mangrove and cropland sites near cities were not used) \\cite{pastorello2025shuttle}. "
        "The GPP, NEE and LE models were refitted with the settings of the main models after removing the 132 site-months of CN-BeO, KR-Kw1 and KR-Kw2; JP-Fmt and JP-Yms were not in the training table (JP-Fmt lacks night-time partitioning and JP-Yms daytime partitioning, which the training quality rules require). "
        "The 30-m pipeline was run on 2-km boxes around the five towers, and observed monthly NEE, GPP and ET were computed from the daily Shuttle files with the training quality rules (NEE joint uncertainty below 3\\,g\\,C\\,m$^{-2}$\\,d$^{-1}$, LE quality at least 0.8, at least 20 days per month; LE without energy-balance correction at JP-Fmt; steps 40 and 41).")
m = rep(m, "The 500-m circle approximates the flux footprint.",
        "The 500-m circle approximates the flux footprint. " + meth)

ab = re.search(r"\\abstract\{(.*?)\}\n", m, re.S).group(1)
words = len(re.sub(r"\$[^$]*\$|\\[a-z]+|[{}]", " ", ab.replace("\\,", "")).split())
print("abstract words:", words); assert words <= 150, words

# ------------------------------------------------------------------ supplement
tab = (A / "tree_tower_table.tex").read_text(encoding="utf-8")
si_tab = ("\n\\begin{landscape}\n\\begin{table}[h]\\centering\\setlength{\\tabcolsep}{3.5pt}\\footnotesize\n"
          "\\supptablecaption{Evaluation at tree-dominated towers in and near study cities (500\\,m).}{FLUXNET Shuttle forest towers inside or within 10\\,km of a study urban centre; all five are outside the training data of the models used here (CN-BeO, KR-Kw1 and KR-Kw2 removed and the models refitted). Distance: inside the urban-centre polygon or distance to it. Trees: tree share of the 500-m circle (Dynamic World). NEP: mean over matched months, g\\,C\\,m$^{-2}$\\,yr$^{-1}$ (model: constrained); $r$: monthly NEE correlation. GPP: mean g\\,C\\,m$^{-2}$\\,d$^{-1}$ (observed: night-time partitioning, daytime at JP-Fmt). ET: mm\\,yr$^{-1}$ over matched months (model uncapped).}\\label{tab:tree_towers}\n"
          "\\begin{tabular}{llllrrrrrrrrrrr}\\toprule\n"
          "& & & & & & \\multicolumn{3}{c}{NEP} & \\multicolumn{3}{c}{GPP} & \\multicolumn{3}{c}{ET}\\\\\n"
          "Site & City & IGBP & Distance & Trees (\\%) & Months & Obs. & Model & $r$ & Obs. & Model & $r$ & Obs. & Model & $r$\\\\\\midrule\n"
          + tab + "\n\\bottomrule\\end{tabular}\\end{table}\n\\end{landscape}\n"
          "At the five tree-dominated towers (Supplementary Table~\\ref{tab:tree_towers} and Supplementary Fig.~\\ref{fig-tree_towers}), the pooled monthly correlation was 0.85 for GPP, 0.90 for ET and 0.53 for constrained NEE (0.60 and 0.47 at 250 and 1{,}000\\,m); the correlation of site-mean NEE was $-0.19$ at 500\\,m ($0.29$ at 250\\,m and $-0.09$ at 1{,}000\\,m). The constraint changed modelled NEP at these towers by at most 20\\,g\\,C\\,m$^{-2}$\\,yr$^{-1}$.\n")
s = rep(s, "POOLED all & all & ET & 475 & 1.36 & 1.55 & 0.18 & 0.83 & \\\\\n\\bottomrule\\end{longtable}}\n",
        "POOLED all & all & ET & 475 & 1.36 & 1.55 & 0.18 & 0.83 & \\\\\n\\bottomrule\\end{longtable}}\n" + si_tab)
fig = ("\\begin{figure}[p]\n\\centering\n"
       "\\IfFileExists{Figures/v15/si_tree_towers.png}{\\includegraphics[width=\\textwidth]{Figures/v15/si_tree_towers.png}}{\\fbox{Figure file missing: \\texttt{\\detokenize{Figures/v15/si_tree_towers.png}}}}\n"
       "\\suppfigcaption{Evaluation at tree-dominated towers in and near study cities.}{Monthly observed and modelled (constrained) NEE within 500\\,m of five FLUXNET forest towers outside the training data (\\textbf{a}--\\textbf{e}), with observed versus modelled monthly GPP and ET; dashed lines mark the 1:1 line. Site statistics are in Supplementary Table~\\ref{tab:tree_towers}.}\\label{fig-tree_towers}\n"
       "\\end{figure}\n\n")
i = s.index("\\begin{figure}[p]\n\\centering\n\\IfFileExists{Figures/v14/ed5_framework.png}")
s = s[:i] + fig + s[i:]

for t in (m, s):
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", t), "CJK"
(MS / "sn-article_v15.tex").write_text(m, encoding="utf-8")
(MS / "supplementary_v15.tex").write_text(s, encoding="utf-8")
print("wrote v15")
