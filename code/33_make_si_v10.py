"""v10 step 33: supplementary_v10.tex from supplementary_v9.tex (fourth Codex check), values from the review package.

Changes:
  - dry cities: one table v10_dry.csv (step 30); annual counts with each product's own cap (step 29): Years E of
    Supplementary Table 10 regenerated, text and caption state the product matching
  - LE to ET example: LE column described as equivalent LE back-calculated from the stored ET
  - tower wording: uptake-biased NEE at all seven vegetated towers with at least six months (eight of nine with the
    two short records)
  - ForC prior: sampling unit (site medians of NEP and of GPP, then their ratio; grouped by sites.sitename and the
    Koppen letter) and the snapshot (download date, SHA-256 in provenance/)
  - inputs: pointer to the main-text references and the snapshot identification of ForC and the FLUXNET Shuttle
  - signed vs positive: source-pixel prevalence (step 34)
  - review package: step 31, Source Data index
usage: python 33_make_si_v10.py
"""
import re
from pathlib import Path
import pandas as pd

MS = Path(r"D:\publications\urban_sust\manuscript_git")
PKG = Path(r"D:\publications\urban_sust\release_v10\source_data")
V10 = PKG / "analysis" / "v10"
s = (MS / "supplementary_v9.tex").read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"{n} x: {old[:90]}"
    s = s.replace(old, new)


# ---------------------------------------------------------------- header, figure paths
rep("% Supplementary Information, v9 (2026-12-08), regenerated from the review package release_v9/source_data by code/v4/18_make_si_v9.py (steps 24-27 added)",
    "% Supplementary Information, v10 (2026-12-08), built by code/v4/33_make_si_v10.py from supplementary_v9.tex (code/v4/18_make_si_v9.py)\n"
    "% with values from the review package release_v10/source_data (steps 29-31, 34 added)")
rep("Figures/v9/", "Figures/v10/", count=15)

# ---------------------------------------------------------------- dry cities (blocking 1)
d = pd.read_csv(V10 / "v10_dry.csv", index_col=0)
rep("One table (v9\\_dry.csv, step 26)", "One table (v10\\_dry.csv, step 30)")
rep("in each scenario, ET$_c$ capped with one product is compared with the rainfall of the same product.",
    "in each scenario, ET$_c$ capped with one product is compared with the rainfall of the same product. The annual counts "
    "follow the same rule: in each year, tree ET$_c$ capped with one product's rainfall of that year is compared with that "
    "product's rainfall (step 29).")
I = d[d.elig_imerg]
yi, ye = int(I.years_ETc_gt_P_imerg.min()), int(I.years_ETc_gt_P_era5.min())
assert (yi, ye) == (9, 10), (yi, ye)
rep("In set I, tree ET$_c$ exceeded tree-pixel rainfall in all 9 cities in all twelve scenarios and, with IMERG, in at least 9 of 10 years.",
    "In set I, tree ET$_c$ exceeded tree-pixel rainfall in all 9 cities in all twelve scenarios, and in at least 9 of 10 years "
    "with IMERG and in all 10 years with ERA5-Land, each year's ET$_c$ capped with the rainfall it is compared with.")
rep("Years: years in which tree ET$_c$ exceeded tree $P$ / years with a value, with IMERG (I) or ERA5-Land (E).",
    "Years: years in which tree ET$_c$ exceeded tree $P$ / years with a value, with IMERG (I) or ERA5-Land (E), each year's "
    "ET$_c$ capped with the rainfall of the same product.")
i0 = s.index("\\label{tab:dry}"); i1 = s.index("\\end{tabular}", i0)
tab = s[i0:i1]; n_changed = 0
for _, r in d.iterrows():
    pat = re.compile(r"(\n" + re.escape(r["name"]) + r" & [^\n]*? & )(\d+)/(\d+) & (\d+)/(\d+)\\\\")
    m = pat.search(tab)
    assert m, r["name"]
    assert int(m.group(2)) == r.years_ETc_gt_P_imerg and int(m.group(3)) == r.years_P_imerg, r["name"]
    new = f"{m.group(1)}{m.group(2)}/{m.group(3)} & {int(r.years_ETc_gt_P_era5)}/{int(r.years_P_era5)}\\\\"
    n_changed += new != m.group(0)
    tab = tab[:m.start()] + new + tab[m.end():]
s = s[:i0] + tab + s[i1:]
print("tab:dry Years E rows changed:", n_changed)

# ---------------------------------------------------------------- source-pixel prevalence (signed vs positive)
sp = pd.read_csv(V10 / "source_pixels_city.csv")
VEG = ["trees", "grass", "flooded", "crops", "shrub"]


def neg(sel, v):
    g = sp[sel]; return 100 * g[f"km2_neg_{v}"].sum() / g[f"km2_valid_{v}"].sum()


pv, pt, pb = neg(sp.cls.isin(VEG), "NEP_ml"), neg(sp.cls == "trees", "NEP_ml"), neg(sp.cls == "built", "NEP_ml")
pv_c, pb_c = neg(sp.cls.isin(VEG), "NEP_c"), neg(sp.cls == "built", "NEP_c")
others = {c: neg(sp.cls == c, "NEP_ml") for c in ["grass", "flooded", "crops", "shrub"]}
assert pv_c == 0
rep("Without the constraint, pixels with negative mean NEP offset 0.2\\% of the positive NEP of trees",
    f"Without the constraint, {pv:.1f}\\% of the valid vegetated area had a negative 2016--2025 mean NEP (trees {pt:.1f}\\%, "
    f"other vegetation classes {min(others.values()):.1f}--{max(others.values()):.1f}\\%; with the constraint none; step 34), "
    "and these pixels offset 0.2\\% of the positive NEP of trees")
rep("Built pixels, which are not constrained, are often sources: negative pixels offset 80\\% of their positive NEP.",
    f"Built pixels, which are not constrained, are often sources: {pb:.0f}\\% of their valid area had a negative mean NEP, "
    "offsetting 80\\% of their positive NEP.")

# ---------------------------------------------------------------- LE to ET (equivalent LE)
rep("annualised like the carbon fluxes. For the same pixel-year",
    "annualised like the carbon fluxes. The model's LE output is not archived, so the LE column of Supplementary "
    "Table~\\ref{tab:audit_et} is the equivalent LE back-calculated from the stored ET; the example checks the unit "
    "conversion and the annualisation of ET, not the LE prediction itself. For the same pixel-year")
rep("monthly mean daily ET as stored (mm\\,d$^{-1}$), the equivalent LE (W\\,m$^{-2}$) and monthly EVI2.",
    "monthly mean daily ET as stored (mm\\,d$^{-1}$), the equivalent LE back-calculated from it (W\\,m$^{-2}$) and monthly EVI2.")
rep("Month & Days & ET & LE & EVI2\\\\", "Month & Days & ET & Equiv.\\ LE & EVI2\\\\")

# ---------------------------------------------------------------- towers
rep("The model was too strong a sink at all seven of these towers; of the two towers with fewer months, US-IND (4 months) was also biased towards uptake, whereas at US-INB (5 months, 75\\% mapped tree cover within 500\\,m) the model was too weak a sink",
    "Modelled NEE was uptake-biased (more negative than observed) at all seven of these towers, and at eight of the nine "
    "including the two towers with fewer months: US-IND (4 months) was also biased towards uptake, whereas at US-INB "
    "(5 months, 75\\% mapped tree cover within 500\\,m) the model was too weak a sink")

# ---------------------------------------------------------------- ForC prior (sampling unit, snapshot)
fr = pd.read_csv(PKG / "models" / "forc_nep_gpp_ratio.csv").set_index("KG")
assert (int(fr.loc["A", "n_sites"]), int(fr.loc["C", "n_sites"]), int(fr.loc["D", "n_sites"]), int(fr.loc["B", "n_sites"])) == (21, 81, 29, 1)
rep("Tree ranges came from ForC forest plots reporting both NEP and GPP, by K\\\"oppen group (tropical 21, temperate 81, continental 29 plots; the single arid plot was not used, arid cities take the temperate range and the polar city the continental range).",
    "Tree ranges came from the ForC database (data tables downloaded from the forc-db/ForC repository on 26 November 2026; "
    "SHA-256 of the measurement and site tables in the review package, provenance/). For each ForC site "
    "(\\texttt{sites.sitename}) the median of all its NEP records and the median of all its GPP records were taken "
    "separately and their ratio formed; sites with both were grouped by the first letter of their K\\\"oppen class, and the "
    "range is the interquartile range of the site ratios (tropical 21, temperate 81, continental 29 sites; the single arid "
    "site was not used, arid cities take the temperate range and the polar city the continental range; step 08).")
rep("The tree ranges come from ForC forest plots and the other ranges", "The tree ranges come from ForC forest sites and the other ranges")
rep("because they come from forest plots outside the flux-model training data", "because they come from forest sites outside the flux-model training data")
rep("net-to-gross production ratios from ForC forest plots and FLUXNET towers", "net-to-gross production ratios from ForC forest sites and FLUXNET towers")

# ---------------------------------------------------------------- inputs: references and snapshots
rep("\\suppnote{Inputs, harmonisation and land-cover mapping}\\label{note:inputs}\n",
    "\\suppnote{Inputs, harmonisation and land-cover mapping}\\label{note:inputs}\n"
    "\\textbf{References and versions.} Every input named in these notes (GHS-UCDB R2024A, HLS, Dynamic World, MODIS "
    "MCD12Q1, MCD43A4 and MCD43C4, ERA5-Land, GLEAM v4.3a, GPM IMERG V07, VIIRS night-time lights, WorldPop, the FLUXNET "
    "Shuttle, ForC and the urban tower records) is cited with its release in the main-text Methods and Data availability "
    "statement; the supplement repeats names and versions only. Two inputs have no versioned release: the FLUXNET Shuttle "
    "training records come from the Shuttle snapshot of 22 October 2026 (ONEFlux v1.3 products; the 598 training sites "
    "with their product identifiers and record lengths are listed in the review package, "
    "provenance/fluxnet\\_shuttle\\_training\\_sites.csv) and the ForC tables were downloaded on 26 November 2026; both are "
    "identified by SHA-256 in provenance/upstream\\_inputs.csv.\n\n")

# ---------------------------------------------------------------- review package
rep("(code, frozen analysis tables and a SHA-256 manifest; step 27); the Source Data file contains the values behind each display.",
    "(code, frozen analysis tables, hash-identified input snapshots and a SHA-256 manifest; step 31); the README sheet of the "
    "Source Data workbook lists every figure panel and Supplementary Table with its data sheet and the package file it "
    "was taken from.")

assert not re.search(r"[\u3000-\u9fff\uff00-\uffef]", s), "CJK characters"
(MS / "supplementary_v10.tex").write_text(s, encoding="utf-8")
print("wrote", MS / "supplementary_v10.tex")
