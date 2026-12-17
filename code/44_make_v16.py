r"""v16 step 44: sn-article_v16.tex and supplementary_v16.tex from v15 (loop round 1 report loop_urban_r1.md).

Primary-scenario scope in the abstract; tower GPP/ET described as monthly covariation with site-level magnitude errors;
NEP averaging period and Pearson r stated; water-source inference conditional; review package step 43 (release_v16).
Title unchanged (the user's decision). Bibliography unchanged (sn-bibliography_v13.bib).
"""
import re
from pathlib import Path

MS = Path(r"D:\publications\urban_sust\manuscript_git")
m = (MS / "sn-article_v15.tex").read_text(encoding="utf-8")
s = (MS / "supplementary_v15.tex").read_text(encoding="utf-8")


def rep(t, old, new, count=1):
    n = t.count(old)
    assert n == count, f"{n} x: {old[:110]}"
    return t.replace(old, new)


m = rep(m, "\\externaldocument[SI-]{supplementary_v15}", "\\externaldocument[SI-]{supplementary_v16}")
# 1 abstract: primary-scenario scope; 2 covariation wording; 3 modelled exceedance
m = rep(m, "Their uptake share exceeded their area share in every city, by a median factor of 3.3 (2.4--3.7 across levels). At five tree-dominated towers in or near cities and withheld from training, models reproduced monthly GPP and ET but not site-mean NEP.",
        "In the primary scenario their uptake share exceeded their area share in every city, by a median factor of 3.3 (2.4--3.7 across levels). At five tree-dominated towers withheld from training, modelled monthly GPP and ET covaried with observations, but site-mean NEP did not.")
m = rep(m, "for 2016--2025 in the 254 urban centres with at least two million inhabitants, using flux-tower-trained models",
        "for 2016--2025 in 254 urban centres with at least two million inhabitants, using flux-tower-trained models")
m = rep(m, "In nine of these cities with city-mean IMERG rainfall below 500\\,mm\\,yr$^{-1}$, tree ET exceeded tree-pixel rainfall for both products.}",
        "In nine of these cities with city-mean IMERG rainfall below 500\\,mm\\,yr$^{-1}$, modelled tree ET exceeded tree-pixel rainfall for both products.}")
m = rep(m, "Urban greening targets usually specify how much area to vegetate.", "Urban greening targets usually specify vegetated area.")
# 2 results paragraph on the tree towers
m = rep(m, "Across 315 site-months, monthly GPP correlated with observations at $r=0.85$ (site means within $-32\\%$ to $+20\\%$), ET at $r=0.90$ with a bias of $-0.03\\,\\mathrm{mm\\,d^{-1}}$, and constrained NEE at $r=0.53$ (0.56 within sites). Site-mean NEP was not reproduced: the correlation across the five sites was $-0.19$, modelled NEP",
        "Across 315 site-months, modelled monthly GPP and ET covaried with observations (Pearson $r=0.85$ and 0.90; pooled ET bias $-0.03\\,\\mathrm{mm\\,d^{-1}}$), and constrained NEE correlated at $r=0.53$ (0.56 within sites). Site-mean magnitudes differed: at JP-Fmt, modelled GPP was 32\\% and ET 30\\% below observations, and at the other four towers modelled GPP was within $-19\\%$ to $+20\\%$ and ET within $-1\\%$ to $+19\\%$ of observations. Site-mean NEP, the mean over matched months expressed per year, was not reproduced: the correlation across the five sites was $-0.19$ (Spearman's $\\rho=-0.30$), modelled NEP")
m = rep(m, "although monthly GPP and ET agreed closely.", "although modelled monthly GPP and ET covaried with observations.")
# 3 discussion water balance
m = rep(m, "In nine IMERG-selected dry cities, modelled tree-pixel ET exceeded estimated rainfall with both precipitation products and all tested cap thresholds. Exceedances persisted in five to eight cities after adjustment for the ET overestimate from dry FLUXNET sites. This water balance requires irrigation, lateral inflows or depletion of stored water to supply the difference \\cite{winbourne2020tree}.",
        "In nine IMERG-selected dry cities, modelled tree-pixel ET exceeded estimated rainfall with both precipitation products and all tested cap thresholds. The modelled exceedance persisted in eight cities at the main thresholds and in five under the joint test after adjustment for the ET overestimate at dry FLUXNET sites. If the modelled ET and rainfall are accurate, irrigation, lateral inflows or depletion of stored water must supply the difference \\cite{winbourne2020tree}.")
# 4 methods: Pearson, constraint independence; package step 43; code steps
m = rep(m, "LE without energy-balance correction at JP-Fmt; steps 40 and 41).",
        "LE without energy-balance correction at JP-Fmt; steps 40 and 41). The NEP/GPP ranges of the constraint do not use these towers: the tree ranges come from ForC and the other class ranges from FLUXNET grassland, cropland, shrubland and wetland sites. Tower correlations are Pearson's $r$.")
m = rep(m, "hash-identified input snapshots and a SHA-256 manifest (step 35);", "hash-identified input snapshots and a SHA-256 manifest (step 43);")
m = rep(m, "The analysis code (pipeline steps 01--37), included in the review package,", "The analysis code (pipeline steps 01--44), included in the review package,")
# optional: within- versus across-city contrast in the Discussion
m = rep(m, "Across 254 large cities, green-space coverage explained about one-fifth of the cross-city variance in biogenic NEP.",
        "Across 254 large cities, green-space coverage explained about one-fifth of the cross-city variance in biogenic NEP. Within cities, trees supplied a larger share of modelled positive NEP than of area, whereas across cities the tree share of green space was not associated with city NEP once climate and region were accounted for (fitted difference 5\\,g\\,C\\,m$^{-2}$\\,yr$^{-1}$, 95\\% interval $-32$ to 42).")

ab = re.search(r"\\abstract\{(.*?)\}\n", m, re.S).group(1)
words = len(re.sub(r"\$[^$]*\$|\\[a-z]+|[{}]", " ", ab.replace("\\,", "")).split())
print("abstract words:", words); assert words <= 150, words

# supplement
s = rep(s, "the pooled monthly correlation was 0.85 for GPP,", "the pooled monthly Pearson correlation was 0.85 for GPP,")
s = rep(s, "& Ratio $>1$ & Trees +NEP (\\%)\\\\", "& Ratio $>1$ & Median city tree share of +NEP (\\%)\\\\")
s = rep(s, "hash-identified input snapshots and a SHA-256 manifest; step 35)", "hash-identified input snapshots and a SHA-256 manifest; step 43)")

for t in (m, s):
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", t), "CJK"
(MS / "sn-article_v16.tex").write_text(m, encoding="utf-8")
(MS / "supplementary_v16.tex").write_text(s, encoding="utf-8")
print("wrote v16")
