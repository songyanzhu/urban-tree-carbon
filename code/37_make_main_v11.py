"""v11 step 37: sn-article_v11.tex and sn-bibliography_v11.bib from v10 (fifth Codex check).

Changes: 226-city exceedance counts labelled as a fixed IMERG-cap comparison (Results, Methods); effect of the ET cap on
the tree carbon-water ratio stated empirically (97 cities up, 47 down, median ratio 2.44 either way); Methods step
references for the dry-city tables; training EVI2 (MCD43A4 C6.1, new bib entry), Koppen-Geiger layers and Muenster tower
files identified; GDP sentence removed (no GDP result reported); review package step 35, code steps 01-37.
usage: python 37_make_main_v11.py
"""
import re
from pathlib import Path
import pandas as pd

MS = Path(r"D:\publications\urban_sust\manuscript_git")
PKG = Path(r"D:\publications\urban_sust\release_v11\source_data")
s = (MS / "sn-article_v10.tex").read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"{n} x: {old[:90]}"
    s = s.replace(old, new)


rep("\\externaldocument[SI-]{supplementary_v10}", "\\externaldocument[SI-]{supplementary_v11}")
rep("Figures/v10/", "Figures/v11/", count=5)
rep("\\bibliography{sn-bibliography_v10}", "\\bibliography{sn-bibliography_v11}")
rep("% provenance (31), source-pixel prevalence (34), tower and abstract wording. Text built by code/v4/32_make_main_v10.py.\n",
    "% provenance (31), source-pixel prevalence (34), tower and abstract wording. Text built by code/v4/32_make_main_v10.py.\n"
    "% v11 (2026-12-08): fifth Codex check: fixed-IMERG-cap label for the 226-city counts, cap effect, input provenance,\n"
    "% Fig. 4a axis, GDP removed, package step 35. Text built by code/v4/37_make_main_v11.py.\n")

# ---------------------------------------------------------------- 226-city counts (blocking 1), checked against the tables
cw = pd.read_csv(PKG / "analysis" / "v7" / "v7_carbon_water_city.csv")
t = cw[cw.tree_area >= 0.01]
ni, ne = int((t.tree_ET_c > t.tree_P_imerg).sum()), int((t.tree_ET_c > t.tree_P_era5).sum())
nb = int(((t.tree_ET_c > t.tree_P_imerg) & (t.tree_ET_c > t.tree_P_era5)).sum())
assert (len(t), ni, ne, nb) == (226, 47, 73, 35), (len(t), ni, ne, nb)
rep("Over all 226 cities, mean tree ET$_c$ exceeded tree-pixel precipitation in 35 under both precipitation products (47 with IMERG, 73 with ERA5-Land).",
    "Over all 226 cities, mean tree ET$_c$ capped with IMERG exceeded tree-pixel precipitation in 47 cities with IMERG and "
    "73 with ERA5-Land precipitation, and in 35 with both; unlike the dry-city tests above, this comparison keeps the IMERG "
    "cap for both products.")
rep("and tree-pixel ET was compared with the precipitation of the 0.05$^\\circ$ cells of the tree pixels (area-weighted) from both IMERG and ERA5-Land, for the decadal mean and for each year (step 16).",
    "and for all 226 cities tree-pixel ET$_c$, capped with IMERG, was compared with the precipitation of the 0.05$^\\circ$ "
    "cells of the tree pixels (area-weighted) from both IMERG and ERA5-Land (step 16); this fixed-cap comparison gives the "
    "226-city counts.")
rep("(step 20). Set membership uses the city means, and the exceedance compares tree-pixel ET$_c$ with the precipitation of the same product at the tree pixels; all values come from one table (step 26).",
    "(step 20). Set membership uses the city means, and the exceedance compares tree-pixel ET$_c$, capped with one product, "
    "with the precipitation of the same product at the tree pixels, for the decadal mean and for each year (step 29); all "
    "values come from one table (step 30).")

# ---------------------------------------------------------------- cap effect (non-blocking 3)
rep("This was not produced by the cap on non-vegetated ET, which, where it acts, raises the tree share of ET and so lowers rather than raises this ratio: with unconstrained ET",
    "This was not produced by the cap on non-vegetated ET: across the 226 cities the cap raised the tree share of ET in 97 "
    "and lowered it in 47, where tree pixels of intermediate greenness are themselves capped, and left the median ratio "
    "unchanged (2.44 with and without the cap); with unconstrained ET")

# ---------------------------------------------------------------- provenance (non-blocking 5)
rep("The UFLUX models were trained with MODIS nadir-BRDF-adjusted EVI2;",
    "The UFLUX models were trained with daily MODIS MCD43A4 (Collection 6.1) nadir-BRDF-adjusted EVI2 of the 500-m pixel "
    "containing each tower \\cite{schaaf2021mcd43a4};")
rep("the K\\\"oppen--Geiger climate class \\cite{beck2018koppen},",
    "the K\\\"oppen--Geiger climate class of the present-day map V1 (1/12$^\\circ$ for the cities; 1-km layer at the "
    "towers) \\cite{beck2018koppen},")
rep("and two M\\\"unster towers (steps 11a, 11b).",
    "and two M\\\"unster towers (DEHsb, DEStr; daily flux files provided by the operators, without a public release, and "
    "identified by SHA-256 in the review package; steps 11a, 11b).")
rep(" National 2024 purchasing-power-parity GDP per capita was used as an economic indicator.", "")
rep("hash-identified snapshots of the FLUXNET Shuttle and ForC inputs",
    "SHA-256 identification of the inputs without a citable release (FLUXNET Shuttle snapshot, ForC tables, M\\\"unster "
    "tower files, K\\\"oppen--Geiger layers)")
rep("hash-identified input snapshots and a SHA-256 manifest (step 31)", "hash-identified input snapshots and a SHA-256 manifest (step 35)")
rep("The analysis code (pipeline steps 01--34)", "The analysis code (pipeline steps 01--37)")
assert "purchasing-power-parity" not in s, [m.start() for m in re.finditer("GDP", s)]

assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", s), "CJK characters"
(MS / "sn-article_v11.tex").write_text(s, encoding="utf-8")

b = (MS / "sn-bibliography_v10.bib").read_text(encoding="utf-8")
anchor = "@misc{schaaf2021mcd43c4,"
assert anchor in b and "schaaf2021mcd43a4" not in b
b = b.replace(anchor, "@misc{schaaf2021mcd43a4,\n"
              "  author       = {Schaaf, Crystal and Wang, Zhuosen},\n"
              "  title        = {{MODIS/Terra+Aqua} {BRDF/Albedo} Nadir {BRDF} Adjusted Ref Daily {L3} Global - 500m {V061}},\n"
              "  howpublished = {NASA Land Processes Distributed Active Archive Center [Dataset]},\n"
              "  year         = {2021},\n"
              "  doi          = {10.5067/MODIS/MCD43A4.061}\n"
              "}\n\n" + anchor)
(MS / "sn-bibliography_v11.bib").write_text(b, encoding="utf-8")
print("wrote sn-article_v11.tex, sn-bibliography_v11.bib")
