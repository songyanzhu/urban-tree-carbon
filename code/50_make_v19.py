r"""v19 step 50: sn-article_v19.tex and supplementary_v19.tex from v18 (loop round 4 report loop_urban_r4.md).

Abstract states the >=1% tree-cover eligibility once (226 cities) and defines the nine dry cities as the eligible
subset with city-mean satellite rainfall below 500 mm/yr (verified: 32 cities below 500 mm/yr in IMERG, 9 of them with
>=1% tree cover). Source Data changes are in package step 51. Title unchanged. Bibliography unchanged (v13).
"""
import re
from pathlib import Path

MS = Path(r"D:\publications\urban_sust\manuscript_git")
m = (MS / "sn-article_v18.tex").read_text(encoding="utf-8")
s = (MS / "supplementary_v18.tex").read_text(encoding="utf-8")


def rep(t, old, new, count=1):
    n = t.count(old)
    assert n == count, f"{n} x: {old[:110]}"
    return t.replace(old, new)


def words(ab):
    x = ab.replace("\\,", " ").replace("~", " ")
    x = re.sub(r"\$[^$]*\$", "", x)
    x = re.sub(r"\\[a-zA-Z]+", " ", x).replace("{", " ").replace("}", " ")
    return len(x.split())


m = rep(m, "\\externaldocument[SI-]{supplementary_v18}", "\\externaldocument[SI-]{supplementary_v19}")
ab0 = re.search(r"\\abstract\{(.*?)\}\n", m, re.S).group(1)
AB = (r"Greening targets specify vegetated area. We modelled net ecosystem production (NEP) and evapotranspiration (ET) at 30\,m for 2016--2025 in 254 cities of at least two million people, with flux-tower-trained models and constrained long-term NEP. "
      r"Trees covered a median 8\% of mapped area and supplied a median 27\% of modelled positive biogenic NEP (17--32\% across four levels). "
      r"In the primary scenario, tree uptake share exceeded area share in every city (median 3.3-fold; 2.4--3.7-fold across levels). "
      r"At five tree-dominated towers withheld from training, monthly modelled photosynthesis and ET tracked observations; site-mean NEP did not. "
      r"Among 226 cities with at least 1\% tree cover, trees' share of positive NEP exceeded their share of capped ET in 223, mainly owing to built surfaces, and within vegetation in 197. "
      r"In nine of these with city-mean satellite rainfall below 500\,mm\,yr$^{-1}$, modelled tree ET exceeded rainfall at tree pixels.")
m = rep(m, ab0, AB)
w = words(AB); print("abstract words:", w); assert w <= 145, w

m = rep(m, "a SHA-256 manifest (step 49);", "a SHA-256 manifest (step 51);")
m = rep(m, "The analysis code (pipeline steps 01--49), included in the review package,", "The analysis code (pipeline steps 01--51), included in the review package,")
s = rep(s, "a SHA-256 manifest; step 49)", "a SHA-256 manifest; step 51)")
for t in (m, s):
    assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", t), "CJK"
(MS / "sn-article_v19.tex").write_text(m, encoding="utf-8")
(MS / "supplementary_v19.tex").write_text(s, encoding="utf-8")
print("wrote v19")
