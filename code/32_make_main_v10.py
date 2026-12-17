"""v10 step 32: sn-article_v10.tex and sn-bibliography_v10.bib from v9 (fourth Codex check).

Changes: annual dry-city statement with each product's own cap (steps 29, 30); Fig. 3c caption (product-matched open
markers); tower wording (uptake-biased NEE at all seven vegetated towers with >= 6 months, eight of nine with the short
records); abstract ("below 500 mm yr-1", no direct dry-city validation); ForC sampling unit; FLUXNET Shuttle snapshot;
review package (step 31) and Source Data statement; uncited forc2024zenodo removed from the bibliography.
usage: python 32_make_main_v10.py
"""
import re
from pathlib import Path
import pandas as pd

MS = Path(r"D:\publications\urban_sust\manuscript_git")
PKG = Path(r"D:\publications\urban_sust\release_v10\source_data")
s = (MS / "sn-article_v9.tex").read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"{n} x: {old[:90]}"
    s = s.replace(old, new)


rep("\\externaldocument[SI-]{supplementary_v9}", "\\externaldocument[SI-]{supplementary_v10}")
rep("Figures/v9/", "Figures/v10/", count=5)
rep("\\bibliography{sn-bibliography_v9}", "\\bibliography{sn-bibliography_v10}")
rep("% examples (25), fold-calibration and tower wording, local review package (27). Text built by code/v4/28_make_main_v9.py.\n",
    "% examples (25), fold-calibration and tower wording, local review package (27). Text built by code/v4/28_make_main_v9.py.\n"
    "% v10 (2026-12-08): fourth Codex check: annual dry-city counts with each product's own cap (29, 30), Source Data index and\n"
    "% provenance (31), source-pixel prevalence (34), tower and abstract wording. Text built by code/v4/32_make_main_v10.py.\n")

# ---------------------------------------------------------------- abstract
rep("for 2016--2025 in all 254 urban centres with at least two million inhabitants",
    "for 2016--2025 in the 254 urban centres with at least two million inhabitants")
rep("In nine cities with city-mean satellite rainfall below 500\\,mm and at least 1\\% tree cover, modelled tree ET exceeded "
    "rainfall under both precipitation products, an untested model scenario.",
    "In nine cities with city-mean satellite rainfall below 500\\,mm\\,yr$^{-1}$ and at least 1\\% tree cover, modelled tree "
    "ET exceeded rainfall under both precipitation products, a result lacking direct validation.")
rep("of positive NEP, more than their area share in every city (median 3.3-fold)",
    "of positive NEP, exceeding their area share in every city (median 3.3-fold)")
ab = re.search(r"\\abstract\{(.*?)\}\n", s, re.S).group(1)
words = len(re.sub(r"\$[^$]*\$|\\[a-z]+|[{}]", " ", ab.replace("\\,", "")).split())
print("abstract words:", words)
assert words <= 150, words

# ---------------------------------------------------------------- dry cities (blocking 1)
d = pd.read_csv(PKG / "analysis" / "v10" / "v10_dry.csv", index_col=0)
I = d[d.elig_imerg]
assert int(I.years_ETc_gt_P_imerg.min()) >= 9 and int(I.years_ETc_gt_P_era5.min()) >= 9
rep("(cap recomputed with ERA5-Land), in at least nine of the ten years, and for all six tested pairs",
    "(cap recomputed with ERA5-Land), in at least nine of the ten years with each product (each year's ET$_c$ capped with "
    "the rainfall it is compared with), and for all six tested pairs")
rep("(filled, GPM IMERG V07; open, ERA5-Land, for the labelled cities)",
    "(filled, GPM IMERG V07; open, ERA5-Land, for the labelled cities; each marker pairs a precipitation product with tree "
    "ET$_c$ capped with that product)")

# ---------------------------------------------------------------- towers
rep("At all seven of these towers the model was too strong a sink (median site bias",
    "Modelled NEE was uptake-biased (more negative than observed) at all seven of these towers (median site bias")
rep("of the two towers with fewer months, the model was too strong a sink at US-IND (4 months) but too weak at US-INB",
    "of the two towers with fewer months, NEE was also uptake-biased at US-IND (4 months), giving eight of nine, but not at US-INB")
rep("that were too strong a sink at seven of the nine vegetated urban towers,",
    "that gave uptake-biased NEE at all seven vegetated urban towers with at least six months (eight of nine including the "
    "two short records),")

rep("At the seven vegetated urban towers with at least six months the model remained too strong a sink,",
    "At all seven vegetated urban towers with at least six months modelled NEE remained uptake-biased,")

# ---------------------------------------------------------------- ForC and Shuttle provenance
rep("For trees they came from forest plots with both NEP and GPP in the ForC database",
    "For trees they came from the ratio of the site medians of NEP and of GPP at forest sites with both variables in the ForC "
    "database (tables downloaded on 26 November 2026)")
rep("distributed through the FLUXNET Shuttle and processed with ONEFlux;",
    "distributed through the FLUXNET Shuttle (snapshot of 22 October 2026) and processed with ONEFlux v1.3;")
rep("from forest plots in the ForC database", "from forest sites in the ForC database")

# ---------------------------------------------------------------- statistics, availability
rep("containing the code, the frozen analysis tables and a SHA-256 manifest (step 27)",
    "containing the code, the frozen analysis tables, hash-identified input snapshots and a SHA-256 manifest (step 31)")
rep("Source data for all figures and tables are provided with this paper. The frozen analysis tables, their SHA-256 manifest "
    "and the Source Data form a review package that will be made available to the editors and reviewers;",
    "Source Data are provided with this paper: an index sheet lists every figure panel and Supplementary Table with the sheet "
    "holding its values and the file of the review package from which they were taken. The review package (frozen analysis "
    "tables, code, hash-identified snapshots of the FLUXNET Shuttle and ForC inputs, SHA-256 manifest, and a list of which "
    "pipeline steps run from the frozen tables and which need the 30-m rasters or the flux-tower training table) will be "
    "made available to the editors and reviewers;")
rep("The analysis code (pipeline steps 01--28)", "The analysis code (pipeline steps 01--34)")

assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", s), "CJK characters"
(MS / "sn-article_v10.tex").write_text(s, encoding="utf-8")

b = (MS / "sn-bibliography_v9.bib").read_text(encoding="utf-8")
i = b.index("@misc{forc2024zenodo,"); j = b.index("\n}\n", i) + 3
assert "forc2024zenodo" not in s
b = b[:i] + b[j:].lstrip("\n")
(MS / "sn-bibliography_v10.bib").write_text(b, encoding="utf-8")
print("wrote sn-article_v10.tex, sn-bibliography_v10.bib")
