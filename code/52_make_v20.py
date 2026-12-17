r"""v20 step 52: sn-article_v20.tex / supplementary_v20.tex from v19 (loop round 5, loop_urban_r5.md).

Fig. 1 caption: panel c plots the 253 cities of panel b (La Paz, the single polar/highland city, is in a only);
Spearman rho = 0.36 for these 253 (0.364) and for all 254 (0.358), recomputed from results_city.csv and
results_socio_city.csv. Source Data Fig1_city gains green_frac_% and map centroids (package step 53).
"""
import re
from pathlib import Path
MS = Path(r"D:\publications\urban_sust\manuscript_git")
m = (MS / "sn-article_v19.tex").read_text(encoding="utf-8")
s = (MS / "supplementary_v19.tex").read_text(encoding="utf-8")


def rep(t, old, new, count=1):
    n = t.count(old); assert n == count, f"{n} x: {old[:110]}"; return t.replace(old, new)


m = rep(m, r"\externaldocument[SI-]{supplementary_v19}", r"\externaldocument[SI-]{supplementary_v20}")
m = rep(m, r"(the single polar/highland city, La Paz, appears only in \textbf{a}). \textbf{c}, City NEP against green-space fraction (trees, grass, crops, and shrub and scrub; Spearman's $\rho=0.36$).",
        r"(the single polar/highland city, La Paz, appears only in \textbf{a}). \textbf{c}, City NEP against green-space fraction (trees, grass, crops, and shrub and scrub) for the 253 cities in \textbf{b}; Spearman's $\rho=0.36$ for these and for all 254 cities.")
m = rep(m, "a SHA-256 manifest (step 51);", "a SHA-256 manifest (step 53);")
m = rep(m, "The analysis code (pipeline steps 01--51), included in the review package,", "The analysis code (pipeline steps 01--53), included in the review package,")
s = rep(s, "a SHA-256 manifest; step 51)", "a SHA-256 manifest; step 53)")
for t in (m, s):
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", t), "CJK"
(MS / "sn-article_v20.tex").write_text(m, encoding="utf-8")
(MS / "supplementary_v20.tex").write_text(s, encoding="utf-8")
print("wrote v20")
