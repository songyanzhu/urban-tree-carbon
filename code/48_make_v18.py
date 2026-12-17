r"""v18 step 48: sn-article_v18.tex and supplementary_v18.tex from v17 (loop round 3 report loop_urban_r3.md).

Abstract trimmed to <= 145 words counting hyphenated compounds and ranges as one word and with GPP/IMERG removed;
sample sizes by flux at the tree-dominated towers (GPP and NEE 315, ET 310 site-months); package step 49 (release_v18)
whose Source Data index takes Supplementary Table and Figure numbers from the compiled SI .aux.
Title unchanged (the user's decision). Bibliography unchanged (sn-bibliography_v13.bib).
"""
import re
from pathlib import Path
import pandas as pd

MS = Path(r"D:\publications\urban_sust\manuscript_git")
A = Path(r"D:\publications\urban_sust\data\v4\analysis\v15")
m = (MS / "sn-article_v17.tex").read_text(encoding="utf-8")
s = (MS / "supplementary_v17.tex").read_text(encoding="utf-8")


def rep(t, old, new, count=1):
    n = t.count(old)
    assert n == count, f"{n} x: {old[:110]}"
    return t.replace(old, new)


def words(ab):
    """journal-style count: hyphenated compounds and ranges are one word; thin spaces separate words"""
    x = ab.replace("\\,", " ").replace("~", " ")
    x = re.sub(r"\$[^$]*\$", "", x)
    x = re.sub(r"\\[a-zA-Z]+", " ", x).replace("{", " ").replace("}", " ")
    return len(x.split())


# sample sizes from the frozen table
M = pd.read_csv(A / "tree_tower_monthly.csv"); M = M[M.radius == 500]
n_nee, n_gpp, n_et = (len(M.dropna(subset=[a, b])) for a, b in [("NEE", "NEE_c_mod"), ("GPP", "GPP_mod"), ("ET", "ET_mod")])
assert (n_nee, n_gpp, n_et) == (315, 315, 310), (n_nee, n_gpp, n_et)
et_months = M.dropna(subset=["ET", "ET_mod"]).groupby("site").size()

m = rep(m, "\\externaldocument[SI-]{supplementary_v17}", "\\externaldocument[SI-]{supplementary_v18}")
ab0 = re.search(r"\\abstract\{(.*?)\}\n", m, re.S).group(1)
AB = (r"Urban greening targets specify vegetated area. We modelled net ecosystem production (NEP) and evapotranspiration (ET) at 30\,m for 2016--2025 in 254 urban centres with at least two million inhabitants, using flux-tower-trained models and a constrained long-term NEP level. "
      r"Trees covered a median 8\% of mapped area and supplied a median 27\% of modelled positive biogenic NEP (17--32\% across four long-term levels). "
      r"In the primary scenario their uptake share exceeded their area share in every city, by a median 3.3-fold (2.4--3.7-fold across levels). "
      r"At five tree-dominated towers withheld from training, modelled monthly photosynthesis and ET tracked observations, but not site-mean NEP. "
      r"Trees' share of positive NEP exceeded their share of capped ET in 223 of 226 cities, mainly because of built surfaces, and within vegetation in 197. "
      r"In nine cities with satellite rainfall below 500\,mm\,yr$^{-1}$, modelled tree ET exceeded rainfall at tree pixels.")
m = rep(m, ab0, AB)
w = words(AB); print("abstract words (hyphen compounds = 1, thin space = break):", w); assert w <= 145, w

m = rep(m, "Across 315 site-months, modelled monthly GPP and ET covaried with observations (Pearson $r=0.85$ and 0.90; pooled ET bias",
        "Modelled monthly GPP and ET covaried with observations (Pearson $r=0.85$ over 315 site-months and 0.90 over 310; pooled ET bias")
m = rep(m, "and constrained NEE correlated at $r=0.53$ (0.56 within sites).",
        "and constrained NEE correlated at $r=0.53$ over 315 site-months (0.56 within sites).")

s = rep(s, "Site & City & IGBP & Distance & Trees (\\%) & Months &", "Site & City & IGBP & Distance & Trees (\\%) & NEE months &")
order = ["JP-Fmt", "CN-BeO", "JP-Yms", "KR-Kw1", "KR-Kw2"]
s = rep(s, "Trees: tree share of the 500-m circle (Dynamic World).",
        "Trees: tree share of the 500-m circle (Dynamic World). NEE months: matched site-months for NEE and GPP; ET has "
        + ", ".join(str(int(et_months[k])) for k in order) + " matched months in row order.")
s = rep(s, "the pooled monthly Pearson correlation was 0.85 for GPP, 0.90 for ET and 0.53 for constrained NEE",
        f"the pooled monthly Pearson correlation was 0.85 for GPP ({n_gpp} site-months), 0.90 for ET ({n_et}) and 0.53 for constrained NEE ({n_nee})")
m = rep(m, "a SHA-256 manifest (step 46);", "a SHA-256 manifest (step 49);")
m = rep(m, "The analysis code (pipeline steps 01--47), included in the review package,", "The analysis code (pipeline steps 01--49), included in the review package,")
s = rep(s, "a SHA-256 manifest; step 46)", "a SHA-256 manifest; step 49)")

for t in (m, s):
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", t), "CJK"
(MS / "sn-article_v18.tex").write_text(m, encoding="utf-8")
(MS / "supplementary_v18.tex").write_text(s, encoding="utf-8")
print("wrote v18")
