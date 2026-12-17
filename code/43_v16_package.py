r"""v16 step 43: local review package (not published) -> D:/publications/urban_sust/release_v16/

Starts from release_v11 (frozen tables, provenance, Source Data workbook of step 35) and adds what v14-v16 changed:
  - source_data/analysis/v15/: tree-dominated tower tables of steps 40-41 (monthly matched values, metrics, sites,
    harmonisation, typeset table) and source_data/models/holdout_trees/*.json (refit metadata)
  - provenance/tree_towers.csv: the five FLUXNET Shuttle records (site, product name, product citation, years;
    no personal data) and SHA-256 of the Shuttle daily file used
  - code/: all code/v4 scripts as run (steps 01-44)
  - manuscript/, pdf/: v16 sources, figures and compiled PDFs
  - source_data_v16.xlsx: v11 sheets plus SFig5_tree_tower_months and STab21_tree_towers; README index renumbered
    to v16 (Supplementary Figs 3/4 swapped in v14, Fig. 5 = tree towers, Fig. 6 = framework; Table 21 = tree
    towers, Table 22 = city list)
  - MANIFEST.csv: SHA-256 and size of every file.
"""
import hashlib, shutil
from pathlib import Path
import pandas as pd

ROOT = Path(r"D:\publications\urban_sust")
SRC, PKG = ROOT / "release_v11", ROOT / "release_v16"
CODE, MS, BUILD = ROOT / "code" / "v4", ROOT / "manuscript_git", ROOT / "build_v16"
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
for p in sorted(CODE.glob("*.py")) + sorted(CODE.glob("*.ps1")) + sorted(CODE.glob("*.tex")):
    shutil.copy2(p, PKG / "code" / p.name)
(PKG / "manuscript" / "Figures").mkdir(parents=True)
for f in ["sn-article_v16.tex", "supplementary_v16.tex", "sn-bibliography_v13.bib", "sn-jnl.cls", "sn-nature.bst"]:
    if (MS / f).exists():
        shutil.copy2(MS / f, PKG / "manuscript" / f)
for v in ["v11", "v14", "v15"]:
    shutil.copytree(MS / "Figures" / v, PKG / "manuscript" / "Figures" / v)
(PKG / "pdf").mkdir()
for f in ["sn-article_v16.pdf", "supplementary_v16.pdf"]:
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
sheets["Text_tree_tower_radii"] = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_metrics.csv")
new = pd.DataFrame([
    {"display": "Supplementary Fig. 5", "content": "a-e monthly observed and modelled NEE, GPP and ET at five tree-dominated towers (500 m)",
     "sheet": "SFig5_tree_tower_months", "files in source_data": "analysis/v15/tree_tower_monthly.csv", "step": "40, 41"},
    {"display": "Supplementary Table 21", "content": "Evaluation at tree-dominated towers in and near study cities (500 m)",
     "sheet": "STab21_tree_towers", "files in source_data": "analysis/v15/tree_tower_sites.csv; analysis/v15/tree_tower_metrics.csv", "step": "40, 41"},
    {"display": "Text (Results; Supplementary Note, urban tower evaluation)", "content": "tree-tower statistics at 250, 500 and 1000 m",
     "sheet": "Text_tree_tower_radii", "files in source_data": "analysis/v15/tree_tower_metrics.csv", "step": "40"}])
idx = pd.concat([idx, new], ignore_index=True)
with pd.ExcelWriter(PKG / "source_data_v16.xlsx") as w:
    idx.to_excel(w, sheet_name="README", index=False)
    for n, d in sheets.items():
        d.to_excel(w, sheet_name=n[:31], index=False)

readme = (SRC / "README.md").read_text(encoding="utf-8")
readme = readme.replace("review package (v11)", "review package (v16)").replace("source_data_v11.xlsx", "source_data_v16.xlsx")
readme += ("\n\n## Added in v16 (step 43)\n"
           "- Tree-dominated tower evaluation (steps 40, 41): `source_data/analysis/v15/`, refit metadata in "
           "`source_data/models/holdout_trees/`, records in `provenance/tree_towers.csv`. Step 40 `train` needs the "
           "monthly training table; `run` needs GEE and the global 0.05 deg drivers; `validate` needs the 30-m tower "
           "rasters and the FLUXNET Shuttle daily file. Step 41 runs from `source_data/analysis/v15/`.\n"
           "- Manuscript v16 (`manuscript/`, `pdf/`), built by steps 39, 42 and 44 from the v13 sources.\n"
           "- Source Data index renumbered to v16 (see step 43 docstring).\n")
(PKG / "README.md").write_text(readme, encoding="utf-8")

rows = [{"file": p.relative_to(PKG).as_posix(), "sha256": sha(p), "bytes": p.stat().st_size}
        for p in sorted(PKG.rglob("*")) if p.is_file() and p.name != "MANIFEST.csv"]
pd.DataFrame(rows).to_csv(PKG / "MANIFEST.csv", index=False)
print("files", len(rows), "->", PKG)
