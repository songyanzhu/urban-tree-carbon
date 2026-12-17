r"""v17 step 46: local review package (not published) -> D:/publications/urban_sust/release_v17/ (same as step 43 for
v16, plus analysis/v17 of step 45, code/assets, a runnable-commands section in README.md and a clean-copy test
of the documented commands). Original step-43 docstring:


Starts from release_v11 (frozen tables, provenance, Source Data workbook of step 35) and adds what v14-v16 changed:
  - source_data/analysis/v15/: tree-dominated tower tables of steps 40-41 (monthly matched values, metrics, sites,
    harmonisation, typeset table) and source_data/models/holdout_trees/*.json (refit metadata)
  - provenance/tree_towers.csv: the five FLUXNET Shuttle records (site, product name, product citation, years;
    no personal data) and SHA-256 of the Shuttle daily file used
  - code/: all code/v4 scripts as run (steps 01-44)
  - manuscript/, pdf/: v16 sources, figures and compiled PDFs
  - source_data_v17.xlsx: v11 sheets plus SFig5_tree_tower_months and STab21_tree_towers; README index renumbered
    to v16 (Supplementary Figs 3/4 swapped in v14, Fig. 5 = tree towers, Fig. 6 = framework; Table 21 = tree
    towers, Table 22 = city list)
  - MANIFEST.csv: SHA-256 and size of every file.
"""
import hashlib, shutil
from pathlib import Path
import pandas as pd

ROOT = Path(r"D:\publications\urban_sust")
SRC, PKG = ROOT / "release_v11", ROOT / "release_v17"
CODE, MS, BUILD = ROOT / "code" / "v4", ROOT / "manuscript_git", ROOT / "build_v17"
D_V4 = ROOT / "data" / "v4"
DAILY = Path(r"D:\workspace\UFLUX\0_Data\EC\fluxnet_shuttle_daily_all.csv.gz")
SNAP = Path(r"D:\workspace\climate-finance-grain-risk\data\raw\fluxnet_shuttle\snapshots\fluxnet_shuttle_snapshot_20261022T105907.csv")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


if PKG.exists():
    shutil.rmtree(PKG)
shutil.copytree(SRC / "source_data", PKG / "source_data")
shutil.copytree(SRC / "provenance", PKG / "provenance")
shutil.copytree(D_V4 / "analysis" / "v15", PKG / "source_data" / "analysis" / "v15")
shutil.copytree(D_V4 / "analysis" / "v17", PKG / "source_data" / "analysis" / "v17")
(PKG / "source_data" / "models" / "holdout_trees").mkdir(parents=True, exist_ok=True)
for j in (D_V4 / "models" / "holdout_trees").glob("*.json"):
    shutil.copy2(j, PKG / "source_data" / "models" / "holdout_trees" / j.name)

sn = pd.read_csv(SNAP).drop_duplicates("site_id").set_index("site_id")
tt = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_sites.csv")
prov = sn.loc[tt.site, ["site_name", "igbp", "first_year", "last_year", "fluxnet_product_name", "product_citation", "product_id"]]
prov["in_main_training_table"] = [s in ("CN-BeO", "KR-Kw1", "KR-Kw2") for s in prov.index]
prov["shuttle_daily_file_sha256"] = sha(DAILY)
prov.to_csv(PKG / "provenance" / "tree_towers.csv")

(PKG / "code").mkdir()
shutil.copytree(CODE / "assets", PKG / "code" / "assets")
for p in sorted(CODE.glob("*.py")) + sorted(CODE.glob("*.ps1")) + sorted(CODE.glob("*.tex")):
    shutil.copy2(p, PKG / "code" / p.name)
(PKG / "manuscript" / "Figures").mkdir(parents=True)
for f in ["sn-article_v17.tex", "supplementary_v17.tex", "sn-bibliography_v13.bib", "sn-jnl.cls", "sn-nature.bst"]:
    if (MS / f).exists():
        shutil.copy2(MS / f, PKG / "manuscript" / f)
for v in ["v11", "v14", "v15"]:
    shutil.copytree(MS / "Figures" / v, PKG / "manuscript" / "Figures" / v)
(PKG / "pdf").mkdir()
for f in ["sn-article_v17.pdf", "supplementary_v17.pdf"]:
    shutil.copy2(BUILD / f, PKG / "pdf" / f)

# Source Data workbook
x = pd.ExcelFile(SRC / "source_data_v11.xlsx")
sheets = {n: pd.read_excel(x, n) for n in x.sheet_names}
idx = sheets.pop("README")
swap = {"Supplementary Fig. 3": "Supplementary Fig. 4", "Supplementary Fig. 4": "Supplementary Fig. 3",
        "Supplementary Fig. 5": "Supplementary Fig. 6", "Supplementary Table 21": "Supplementary Table 22"}
idx["display"] = idx["display"].replace(swap)
idx["sheet"] = idx["sheet"].replace({"STab21_city_list": "STab22_city_list"})
sheets["STab22_city_list"] = sheets.pop("STab21_city_list")
M = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_monthly.csv")
sheets["SFig5_tree_tower_months"] = M[M.radius == 500]
sheets["STab21_tree_towers"] = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_sites.csv")
sheets["STab_cw_sensitivity"] = pd.read_csv(D_V4 / "analysis" / "v17" / "cw_sensitivity.csv")
sheets["Text_cw_sensitivity_city"] = pd.read_csv(D_V4 / "analysis" / "v17" / "cw_sensitivity_city.csv")
sheets["Text_tree_tower_radii"] = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_metrics.csv")
new = pd.DataFrame([
    {"display": "Supplementary Fig. 5", "content": "a-e monthly observed and modelled NEE, GPP and ET at five tree-dominated towers (500 m)",
     "sheet": "SFig5_tree_tower_months", "files in source_data": "analysis/v15/tree_tower_monthly.csv", "step": "40, 41"},
    {"display": "Supplementary Table 21", "content": "Evaluation at tree-dominated towers in and near study cities (500 m)",
     "sheet": "STab21_tree_towers", "files in source_data": "analysis/v15/tree_tower_sites.csv; analysis/v15/tree_tower_metrics.csv", "step": "40, 41"},
    {"display": "Text (Results; Supplementary Note, urban tower evaluation)", "content": "tree-tower statistics at 250, 500 and 1000 m",
     "sheet": "Text_tree_tower_radii", "files in source_data": "analysis/v15/tree_tower_metrics.csv", "step": "40"},
    {"display": "Supplementary Table (Note on water; label tab:cw_sens)", "content": "tree carbon-water ratio by NEP scenario and denominator",
     "sheet": "STab_cw_sensitivity", "files in source_data": "analysis/v17/cw_sensitivity.csv", "step": "45"},
    {"display": "Text (Results, water; Discussion)", "content": "per-city tree carbon-water ratios, four scenarios x two denominators",
     "sheet": "Text_cw_sensitivity_city", "files in source_data": "analysis/v17/cw_sensitivity_city.csv", "step": "45"}])
idx = pd.concat([idx, new], ignore_index=True)
with pd.ExcelWriter(PKG / "source_data_v17.xlsx") as w:
    idx.to_excel(w, sheet_name="README", index=False)
    for n, d in sheets.items():
        d.to_excel(w, sheet_name=n[:31], index=False)

readme = (SRC / "README.md").read_text(encoding="utf-8")
readme = readme.replace("review package (v11)", "review package (v17)").replace("source_data_v11.xlsx", "source_data_v17.xlsx")
readme += ("\n\n## Added in v14-v17 (steps 38-47)\n"
           "- Tree-dominated tower evaluation (steps 40, 41): `source_data/analysis/v15/`, refit metadata in "
           "`source_data/models/holdout_trees/`, records in `provenance/tree_towers.csv`. Step 40 `train` needs the "
           "monthly training table; `run` needs GEE and the global 0.05 deg drivers; `validate` needs the 30-m tower "
           "rasters and the FLUXNET Shuttle daily file. Step 41 runs from `source_data/analysis/v15/`.\n"
           "- Manuscript v17 (`manuscript/`, `pdf/`).\n"
           "- Source Data index renumbered to v17 (Supplementary Figs 3/4 swapped in v14; Fig. 5 tree towers, Fig. 6 framework; Table 21 tree towers, Table 22 city list); the new Supplementary Table on the carbon-water denominators is the step-45 output `analysis/v17/cw_sensitivity.csv`.\n")
RUN_LINES = ['## Runnable from this package (tested on a clean copy by step 46)', 'From the package root, with Python 3.11+, pandas, numpy, matplotlib, geopandas, cartopy, pillow, openpyxl:', '- `python code/15_figures_v11.py source_data OUT/` - main Figs 1-5 and Supplementary Figs 1-4', '- `python code/41_tree_tower_si.py source_data/analysis/v15 OUT/` - Supplementary Fig. 5 and the Table 21 rows', '- `python code/38b_framework_figure_v14.py source_data OUT/` - Supplementary Fig. 6 (assets in code/assets)', '- `python code/45_cw_sensitivity.py source_data/analysis OUT/` - carbon-water denominator table', 'The manuscript sources in `manuscript/` (v17 TeX, figures, bibliography, class and style files) are the starting point for review and compile as shipped; the builder scripts 39, 42, 44 and 47 record the edits from earlier versions and need those earlier TeX files, which are not shipped.']
readme += chr(10) + chr(10).join(RUN_LINES) + chr(10)
(PKG / "README.md").write_text(readme, encoding="utf-8")

rows = [{"file": p.relative_to(PKG).as_posix(), "sha256": sha(p), "bytes": p.stat().st_size}
        for p in sorted(PKG.rglob("*")) if p.is_file() and p.name != "MANIFEST.csv"]
pd.DataFrame(rows).to_csv(PKG / "MANIFEST.csv", index=False)
print("files", len(rows), "->", PKG)

# clean-copy test of the documented commands
import subprocess, tempfile, sys as _sys
tmp = Path(tempfile.mkdtemp(prefix="release_v17_test_"))
shutil.copytree(PKG, tmp / "pkg")
for cmd in [["code/15_figures_v11.py", "source_data", "OUT/"], ["code/41_tree_tower_si.py", "source_data/analysis/v15", "OUT/"],
            ["code/38b_framework_figure_v14.py", "source_data", "OUT/"], ["code/45_cw_sensitivity.py", "source_data/analysis", "OUT/"]]:
    r = subprocess.run([_sys.executable] + cmd, cwd=tmp / "pkg", capture_output=True, text=True)
    print(cmd[0], "exit", r.returncode, r.stderr.strip().splitlines()[-1:] if r.returncode else "")
print("outputs:", sorted(p.name for p in (tmp / "pkg" / "OUT").iterdir()))
