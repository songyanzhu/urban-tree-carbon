"""v11 step 36: supplementary_v11.tex from supplementary_v10.tex (fifth Codex check).

Changes: input-provenance statement narrowed to what Methods and the review package document (MCD43A4 C6.1 asset,
Muenster tower files, Koppen-Geiger layers added; inputs without a citable release identified by SHA-256); training
EVI2 named as MCD43A4 C6.1 at the tower pixel; 226-city exceedance counts labelled as a fixed IMERG-cap comparison;
review package step 35.
usage: python 36_make_si_v11.py
"""
import re
from pathlib import Path

MS = Path(r"D:\publications\urban_sust\manuscript_git")
s = (MS / "supplementary_v10.tex").read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"{n} x: {old[:90]}"
    s = s.replace(old, new)


rep("% Supplementary Information, v10 (2026-12-08), built by code/v4/33_make_si_v10.py",
    "% Supplementary Information, v11 (2026-12-08), built by code/v4/36_make_si_v11.py from supplementary_v10.tex (fifth Codex check);\n"
    "% v10 built by code/v4/33_make_si_v10.py")
rep("Figures/v10/", "Figures/v11/", count=15)

i = s.index("\\textbf{References and versions.}"); j = s.index("\n", i)
s = s[:i] + (
    "\\textbf{References and versions.} The main-text Methods cite each input; the supplement repeats names and versions "
    "only. Inputs without a citable release are identified by SHA-256 in the review package (provenance/upstream\\_inputs.csv): "
    "the FLUXNET Shuttle snapshot of 22 October 2026 (ONEFlux v1.3 products; the 598 training sites with their product "
    "identifiers and record lengths are listed in provenance/fluxnet\\_shuttle\\_training\\_sites.csv), the ForC tables "
    "(downloaded on 26 November 2026), the daily flux files of the two M\\\"unster towers (provided by the operators; no "
    "public release) and the K\\\"oppen--Geiger maps of Beck et al.\\ (V1, present day; the 1-km layer sampled at the tower "
    "coordinates and the 1/12$^\\circ$ layer for the city grid). Training EVI2 came from MODIS MCD43A4 Collection 6.1 "
    "(Google Earth Engine asset MODIS/061/MCD43A4) at the tower pixel.") + s[j:]

rep("Training used tower-footprint MCD43A4 EVI2;", "Training used daily MCD43A4 Collection 6.1 EVI2 of the 500-m pixel containing the tower;")
rep("hash-identified input snapshots and a SHA-256 manifest; step 31)", "hash-identified input snapshots and a SHA-256 manifest; step 35)")

assert "47 with IMERG" not in s and "73 with ERA5" not in s
assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", s), "CJK characters"
(MS / "supplementary_v11.tex").write_text(s, encoding="utf-8")
print("wrote supplementary_v11.tex")
