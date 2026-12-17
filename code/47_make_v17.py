r"""v17 step 47: sn-article_v17.tex and supplementary_v17.tex from v16 (loop round 2 report loop_urban_r2.md).

Tree carbon-water comparison reported for the primary scenario with whole-city denominators, plus its sensitivity to
the NEP scenario and to vegetation-only denominators (step 45, analysis/v17/cw_sensitivity.csv; new Supplementary
Table); package step 46 (release_v17) with runnable figure/table scripts; code steps 01-47.
Title unchanged (the user's decision). Bibliography unchanged (sn-bibliography_v13.bib).
"""
import re
from pathlib import Path
import pandas as pd

MS = Path(r"D:\publications\urban_sust\manuscript_git")
A = Path(r"D:\publications\urban_sust\data\v4\analysis\v17")
m = (MS / "sn-article_v16.tex").read_text(encoding="utf-8")
s = (MS / "supplementary_v16.tex").read_text(encoding="utf-8")


def rep(t, old, new, count=1):
    n = t.count(old)
    assert n == count, f"{n} x: {old[:110]}"
    return t.replace(old, new)


T = pd.read_csv(A / "cw_sensitivity.csv").set_index(["scenario", "denominator"])
g = lambda sc, d, k: T.loc[(sc, d), k]
P, MED = "Class-specific IQR (main)", "Class-specific median"
assert (g(P, "whole city", "ratio_gt_1"), g(P, "vegetation", "ratio_gt_1"), g(MED, "vegetation", "ratio_gt_1")) == (223, 197, 67)
assert (g("No constraint", "whole city", "ratio_gt_1"), g("Common vegetation range", "whole city", "ratio_gt_1"),
        g(MED, "whole city", "ratio_gt_1"), g("No constraint", "vegetation", "ratio_gt_1"),
        g("Common vegetation range", "vegetation", "ratio_gt_1")) == (226, 226, 173, 206, 210)
assert f"{g(P, 'vegetation', 'median_ratio'):.2f}" == "1.07" and f"{g(MED, 'vegetation', 'median_ratio'):.2f}" == "0.94"

m = rep(m, "\\externaldocument[SI-]{supplementary_v16}", "\\externaldocument[SI-]{supplementary_v17}")
ab0 = re.search(r"\\abstract\{(.*?)\}\n", m, re.S).group(1)
AB = (r"Urban greening targets usually specify vegetated area. We modelled net ecosystem production (NEP) and evapotranspiration (ET) at 30\,m for 2016--2025 in 254 urban centres with at least two million inhabitants, using flux-tower-trained models and a constrained long-term NEP level. "
      r"Trees covered a median 8\% of mapped area and supplied a median 27\% of modelled positive biogenic NEP (17--32\% across four long-term levels). "
      r"In the primary scenario their uptake share exceeded their area share in every city, by a median factor of 3.3 (2.4--3.7 across levels). "
      r"At five tree-dominated towers withheld from training, monthly GPP and ET covaried with observations; site-mean NEP did not. "
      r"Trees' share of positive NEP exceeded their share of capped ET in 223 of 226 cities, mainly owing to built surfaces, and relative to other vegetation in 197. "
      r"In nine cities with IMERG rainfall below 500\,mm\,yr$^{-1}$, modelled tree ET exceeded tree-pixel rainfall under both rainfall products.")
m = rep(m, ab0, AB)
m = rep(m, "(median ratio 2.4) and had the highest ratio of any class in 172.",
        "(median ratio 2.4) and had the highest ratio of any class in 172. This count uses whole-city denominators in the primary scenario; it was 226 with no constraint or a common range and 173 with class median ratios. Built surfaces account for 68\\% of pooled modelled ET and are predicted with the grassland response of the models, so we also compared trees with the other vegetation classes alone. Trees' share of positive NEP within vegetation exceeded their share of vegetation ET in 197 of the 226 cities (median ratio 1.07), in 206 and 210 with no constraint and a common range, and in 67 with class median ratios (median 0.94; Supplementary Table~\\ref{SI-tab:cw_sens}).")
m = rep(m, "Trees supplied a larger share of positive NEP than of evapotranspiration in almost every city with substantial tree cover. The ratio was negatively correlated",
        "In the primary scenario, trees supplied a larger share of positive NEP than of evapotranspiration in almost every city with substantial tree cover. Relative to other vegetation alone their advantage was small (median ratio 1.07, above one in 197 of 226 cities) and reversed in most cities with class median ratios (67 of 226), so the city-wide carbon--water contrast is mainly between vegetation and built surfaces. The whole-city ratio was negatively correlated")
m = rep(m, "a SHA-256 manifest (step 43);", "a SHA-256 manifest (step 46);")
m = rep(m, "The analysis code (pipeline steps 01--44), included in the review package,", "The analysis code (pipeline steps 01--47), included in the review package,")

ab = re.search(r"\\abstract\{(.*?)\}\n", m, re.S).group(1)
words = len(re.sub(r"\$[^$]*\$|\\[a-z]+|[{}]", " ", ab.replace("\\,", "")).split())
print("abstract words:", words)
assert words <= 150, words

rows = []
for sc in ["No constraint", "Common vegetation range", P, MED]:
    w, v = T.loc[(sc, "whole city")], T.loc[(sc, "vegetation")]
    rows.append(f"{sc} & {int(w.ratio_gt_1)} & {w.median_ratio:.2f} & {int(v.ratio_gt_1)} & {v.median_ratio:.2f}\\\\")
tab = ("\n\\begin{table}[h]\\centering\\footnotesize\n"
       "\\supptablecaption{Tree carbon--water comparison by NEP scenario and denominator.}{226 cities with at least 1\\% tree cover. Ratio: tree share of positive NEP divided by tree share of capped ET (ET$_c$). Whole city: shares of all mapped classes (as in the main text). Vegetation: shares of trees, grass, crops, shrub and flooded vegetation only. $>1$: cities with a ratio above one; median over cities (step 45).}\\label{tab:cw_sens}\n"
       "\\begin{tabular}{lrrrr}\\toprule & \\multicolumn{2}{c}{Whole city} & \\multicolumn{2}{c}{Vegetation}\\\\\n"
       "Level constraint & $>1$ & Median & $>1$ & Median\\\\\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\\end{table}\n")
s = rep(s, "It exceeded one in 223 cities with capped ET and 224 with uncapped ET.",
        "It exceeded one in 223 cities with capped ET and 224 with uncapped ET. Built surfaces account for 68\\% of pooled ET$_c$; with vegetation-only denominators the median ratio was 1.07 and exceeded one in 197 cities in the primary scenario, and 0.94 (67 cities) with class median ratios (Supplementary Table~\\ref{tab:cw_sens}).")
i = s.index("\\textbf{Signed and positive carbon per unit water.}")
s = s[:i] + tab.lstrip("\n") + "\n" + s[i:]
s = rep(s, "a SHA-256 manifest; step 43)", "a SHA-256 manifest; step 46)")

for t in (m, s):
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", t), "CJK"
(MS / "sn-article_v17.tex").write_text(m, encoding="utf-8")
(MS / "supplementary_v17.tex").write_text(s, encoding="utf-8")
print("wrote v17")
