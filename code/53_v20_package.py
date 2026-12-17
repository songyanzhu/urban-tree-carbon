r"""v20 step 53: local review package (not published) -> D:/publications/urban_sust/release_v20/ (same as step 43 for
v16, plus analysis/v17 of step 45, code/assets, a runnable-commands section in README.md and a clean-copy test
of the documented commands). Original step-43 docstring:


Starts from release_v11 (frozen tables, provenance, Source Data workbook of step 35) and adds what v14-v16 changed:
  - source_data/analysis/v15/: tree-dominated tower tables of steps 40-41 (monthly matched values, metrics, sites,
    harmonisation, typeset table) and source_data/models/holdout_trees/*.json (refit metadata)
  - provenance/tree_towers.csv: the five FLUXNET Shuttle records (site, product name, product citation, years;
    no personal data) and SHA-256 of the Shuttle daily file used
  - code/: all code/v4 scripts as run (steps 01-44)
  - manuscript/, pdf/: v16 sources, figures and compiled PDFs
  - source_data_v20.xlsx: v11 sheets plus SFig5_tree_tower_months and STab21_tree_towers; README index renumbered
    to v16 (Supplementary Figs 3/4 swapped in v14, Fig. 5 = tree towers, Fig. 6 = framework; Table 21 = tree
    towers, Table 22 = city list)
  - MANIFEST.csv: SHA-256 and size of every file.
"""
import hashlib, shutil
from pathlib import Path
import pandas as pd

ROOT = Path(r"D:\publications\urban_sust")
SRC, PKG = ROOT / "release_v11", ROOT / "release_v20"
CODE, MS, BUILD = ROOT / "code" / "v4", ROOT / "manuscript_git", ROOT / "build_v20"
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
for f in ["sn-article_v20.tex", "supplementary_v20.tex", "sn-bibliography_v13.bib", "sn-jnl.cls", "sn-nature.bst"]:
    if (MS / f).exists():
        shutil.copy2(MS / f, PKG / "manuscript" / f)
for v in ["v11", "v14", "v15"]:
    shutil.copytree(MS / "Figures" / v, PKG / "manuscript" / "Figures" / v)
(PKG / "pdf").mkdir()
for f in ["sn-article_v20.pdf", "supplementary_v20.pdf"]:
    shutil.copy2(BUILD / f, PKG / "pdf" / f)

# Source Data workbook
x = pd.ExcelFile(SRC / "source_data_v11.xlsx")
sheets = {n: pd.read_excel(x, n) for n in x.sheet_names}
idx = sheets.pop("README")
M = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_monthly.csv")
sheets["SFig5_tree_tower_months"] = M[M.radius == 500]
_TM = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_metrics.csv")
_G = (_TM[(_TM.radius == 500) & (_TM["var"] == "GPP")].set_index("site")[["n", "obs_mean", "mod_mean", "r"]]
      .rename(columns={"n": "GPP_months", "obs_mean": "obs_GPP_gCm2d", "mod_mean": "mod_GPP_gCm2d", "r": "r_GPP"}))
sheets["STab21_tree_towers"] = pd.read_csv(D_V4 / "analysis" / "v15" / "tree_tower_sites.csv").join(_G, on="site")
assert sheets["STab21_tree_towers"].r_GPP.notna().all()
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

# Fig. 3a plots equal-weight means of city class shares (15_figures_v7.fig3); Fig. 3b plots the 226 cities with >=1% trees
P = pd.read_csv(D_V4 / "analysis" / "city_class_period.csv"); P = P[P.period == "all"].copy()
T = P.groupby("city_id").agg(km2c=("km2", "sum"), posc=("NEP_c_pos_GgC", "sum"), etc=("ET_c_tot_GgC", "sum"))
P = P.join(T, on="city_id")
P["area_share"] = P.km2 / P.km2c; P["ETc_share"] = P.ET_c_tot_GgC / P.etc; P["posNEP_share"] = P.NEP_c_pos_GgC / P.posc
ncity = P.city_id.nunique(); assert ncity == 254
F3a = (P.groupby("cls")[["area_share", "ETc_share", "posNEP_share"]].sum() / ncity * 100).rename(columns=lambda c: c + "_%_mean_of_254_cities").reset_index()
assert abs(F3a.set_index("cls").loc["trees"].iloc[0] - 10.23) < 0.01, F3a
sheets["Fig3a_mean_city_shares"] = F3a
# Fig. 1: green-space fraction (panel c) and map centroids (panel a), as computed in 15_figures_v6
import geopandas as _gpd
_soc = pd.read_csv(D_V4 / "analysis" / "results_socio_city.csv").set_index("city_id")
_g = _gpd.read_file(D_V4 / "cities_254.gpkg").set_index("city_id")
_cen = _g.to_crs("+proj=eqearth").centroid.to_crs(4326)
_f1 = sheets["Fig1_city"].set_index("city_id")
_f1["green_frac_%"] = 100 * _soc.green_frac.reindex(_f1.index)
_f1["lon_centroid"] = _cen.x.reindex(_f1.index); _f1["lat_centroid"] = _cen.y.reindex(_f1.index)
_f1["in_Fig1bc"] = _f1.KG != "E"
assert _f1[["green_frac_%", "lon_centroid", "lat_centroid"]].notna().all().all() and _f1.in_Fig1bc.sum() == 253
sheets["Fig1_city"] = _f1.reset_index()
idx.loc[idx.sheet == "Fig1_city", "content"] = ("a-c city NEP (a: lon/lat_centroid, km2, NEP_c_gCm2; b: KG A-D; c: green_frac_%, "
                                               "253 cities with in_Fig1bc; Spearman rho over these and over all 254)")
idx.loc[idx.sheet == "Fig1_city", "files in source_data"] = "analysis/results_city.csv; analysis/results_socio_city.csv; cities_254.gpkg"
sheets["Fig3a_city_class_shares"] = P[["city_id", "cls", "area_share", "ETc_share", "posNEP_share"]]
CW = pd.read_csv(D_V4 / "analysis" / "v7" / "v7_carbon_water_city.csv")
F3b = CW[CW.tree_area >= 0.01][["city_id", "KG", "tree_area", "tree_P_imerg", "cw_uncapped"]]
assert len(F3b) == 226
sheets["Fig3b_226_cities"] = F3b
f3 = idx.sheet.isin(["Fig3ab_carbon_water", "Fig3a_class_pooled"])
idx.loc[idx.sheet == "Fig3ab_carbon_water", ["display", "content"]] = ["Text (Results, carbon and water)", "carbon per water and tree ratios for all 254 cities, four NEP scenarios"]
idx.loc[idx.sheet == "Fig3a_class_pooled", ["display", "content"]] = ["Text (Results, pooled class values)", "class totals pooled over 254 cities (not plotted)"]
idx = pd.concat([pd.DataFrame([
    {"display": "Fig. 3", "content": "a plotted values: class shares of area, capped ET and positive NEP, equal-weight mean of 254 city shares (%)",
     "sheet": "Fig3a_mean_city_shares", "files in source_data": "analysis/city_class_period.csv (period all)", "step": "10"},
    {"display": "Fig. 3", "content": "a per-city class shares averaged in panel a",
     "sheet": "Fig3a_city_class_shares", "files in source_data": "analysis/city_class_period.csv (period all)", "step": "10"},
    {"display": "Fig. 3", "content": "b 226 cities with tree_area >= 0.01: x tree_P_imerg, y cw_uncapped, colour KG",
     "sheet": "Fig3b_226_cities", "files in source_data": "analysis/v7/v7_carbon_water_city.csv", "step": "16"}]), idx], ignore_index=True)
sheets["Text_carbon_water_city"] = sheets.pop("Fig3ab_carbon_water"); sheets["Text_class_pooled"] = sheets.pop("Fig3a_class_pooled")
idx["sheet"] = idx["sheet"].replace({"Fig3ab_carbon_water": "Text_carbon_water_city", "Fig3a_class_pooled": "Text_class_pooled"})
order = idx.display.str.extract(r"^(Fig\.|Supplementary Fig\.|Supplementary Table|Text)")[0].map({"Fig.": 0, "Supplementary Fig.": 1, "Supplementary Table": 2, "Text": 3}).fillna(3)
fign = pd.to_numeric(idx.display.str.extract(r"(\d+)")[0], errors="coerce").fillna(99)
idx = idx.assign(_o=order, _n=fign).sort_values(["_o", "_n"], kind="stable").drop(columns=["_o", "_n"]).reset_index(drop=True)

# numbering from the compiled SI (.aux of build_v20): sheet -> LaTeX label -> number
import re as _re
aux = (BUILD / "supplementary_v20.aux").read_text(encoding="utf-8", errors="ignore")
NUM = {k: int(v) for k, v in _re.findall(r"\\newlabel\{((?:tab|fig)[-:][A-Za-z_]+)\}\{\{(\d+)\}", aux)}
TAB = {"STab1_mask": "mask", "STab2_model_cv": "model_cv", "STab3_priors": "priors", "STab4_fold_prior": "fold_prior",
       "STab5_levels": "levels", "STab6_class_signed": "class_signed", "STab7_noLC": "noLC",
       "STab8_noLC_transitions": "noLC_transitions", "STab9_etp": "etp", "STab_cw_sensitivity": "cw_sens",
       "STab10_dry": "dry", "STab11_dry_scen": "dry_scen", "STab12_pathways": "pathways", "STab13_composition": "composition",
       "STab14_drivers": "drivers", "STab15_audit_pixel": "audit_pixel", "STab16_audit_et": "audit_et",
       "STab17_audit_missing": "audit_missing", "STab18_tower_samples": "tower_samples", "STab19_tower_skill": "tower_skill",
       "STab20_towers": "towers", "STab21_tree_towers": "tree_towers", "STab21_city_list": "city_list"}
FIGL = {"SFig1": "fig-city_locations", "SFig2": "fig-constraint", "SFig3": "fig-drivers", "SFig4": "fig-socioeconomic",
        "SFig5_tree": "fig-tree_towers"}                   # v11 sheet prefixes (v11 SFig3 = drivers, SFig4 = socioeconomic)
missing = [l for l in list(TAB.values()) if "tab:" + l not in NUM] + [l for l in FIGL.values() if l not in NUM]
assert not missing, missing
ren = {}
for sh, lab in TAB.items():
    n = NUM["tab:" + lab]; ren[sh] = f"STab{n}_{_re.sub(r'^STab\d*_', '', sh)}"
for sh in list(sheets):
    for pre, lab in FIGL.items():
        if sh.startswith(pre) and (pre != "SFig5_tree" or "tree" in sh):
            ren[sh] = f"SFig{NUM[lab]}" + sh[len(pre.split('_')[0]):]
for sh in list(sheets):
    if sh in ren:
        sheets[ren[sh]] = sheets.pop(sh)
idx["sheet"] = idx["sheet"].replace(ren)
def disp(sh, old):
    if not isinstance(sh, str) or not sh:
        return old
    m_ = _re.match(r"STab(\d+)_", sh)
    if m_:
        return f"Supplementary Table {m_.group(1)}"
    m_ = _re.match(r"SFig(\d+)", sh)
    if m_:
        return f"Supplementary Fig. {m_.group(1)}"
    return old
idx["display"] = [disp(sh, d) for sh, d in zip(idx["sheet"], idx["display"])]
fw = idx["content"].astype(str).str.startswith("analytical framework")
idx.loc[fw, "display"] = f"Supplementary Fig. {NUM['fig-overview'] if 'fig-overview' in NUM else 6}"
print(idx[["display", "sheet"]].to_string())
with pd.ExcelWriter(PKG / "source_data_v20.xlsx") as w:
    idx.to_excel(w, sheet_name="README", index=False)
    for n, d in sheets.items():
        d.to_excel(w, sheet_name=n[:31], index=False)

readme = (SRC / "README.md").read_text(encoding="utf-8")
readme = readme.replace("review package (v11)", "review package (v20)")
readme = (readme.replace("display item of manuscript v11", "display item of manuscript v20")
                .replace("Supplementary Figs. 1-5, Supplementary Tables 1-21", "Supplementary Figs. 1-6, Supplementary Tables 1-23")
                .replace("Supplementary Fig. 5 is a diagram and has no data.", "Supplementary Fig. 6 is a diagram and has no data.")
                .replace("`manuscript/`, `pdf/`: v11 LaTeX sources", "`manuscript/`, `pdf/`: v20 LaTeX sources")
                .replace("(all figures; reads `release_v11/source_data`)", "(main Figs 1-5 and Supplementary Figs 1-4; `python code/15_figures_v11.py source_data OUT/`)")).replace("source_data_v11.xlsx", "source_data_v20.xlsx")
readme += ("\n\n## Added in v14-v20 (steps 38-53)\n"
           "- Tree-dominated tower evaluation (steps 40, 41): `source_data/analysis/v15/`, refit metadata in "
           "`source_data/models/holdout_trees/`, records in `provenance/tree_towers.csv`. Step 40 `train` needs the "
           "monthly training table; `run` needs GEE and the global 0.05 deg drivers; `validate` needs the 30-m tower "
           "rasters and the FLUXNET Shuttle daily file. Step 41 runs from `source_data/analysis/v15/`.\n"
           "- Manuscript v20 (`manuscript/`, `pdf/`).\n"
           "- Source Data index numbered from the compiled v20 SI (.aux; sheet names carry the v20 numbers); the Supplementary Table on the carbon-water denominators is the step-45 output `analysis/v17/cw_sensitivity.csv`.\n")
RUN_LINES = ['## Runnable from this package (tested on a clean copy by step 53)', 'From the package root, with Python 3.11+, pandas, numpy, matplotlib, geopandas, cartopy, pillow, openpyxl:', '- `python code/15_figures_v11.py source_data OUT/` - main Figs 1-5 and Supplementary Figs 1-4', '- `python code/41_tree_tower_si.py source_data/analysis/v15 OUT/` - Supplementary Fig. 5 and the Supplementary Table 22 rows', '- `python code/38b_framework_figure_v14.py source_data OUT/` - Supplementary Fig. 6 (assets in code/assets)', '- `python code/45_cw_sensitivity.py source_data/analysis OUT/` - carbon-water denominator table', 'The manuscript sources in `manuscript/` (v20 TeX, figures, bibliography, class and style files) are the starting point for review and compile as shipped; the builder scripts 39, 42, 44, 47, 48, 50 and 52 record the edits from earlier versions and need those earlier TeX files, which are not shipped.']
readme += chr(10) + chr(10).join(RUN_LINES) + chr(10)
(PKG / "README.md").write_text(readme, encoding="utf-8")

rows = [{"file": p.relative_to(PKG).as_posix(), "sha256": sha(p), "bytes": p.stat().st_size}
        for p in sorted(PKG.rglob("*")) if p.is_file() and p.name != "MANIFEST.csv"]
pd.DataFrame(rows).to_csv(PKG / "MANIFEST.csv", index=False)
print("files", len(rows), "->", PKG)

# clean-copy test of the documented commands
import subprocess, tempfile, sys as _sys
tmp = Path(tempfile.mkdtemp(prefix="release_v20_test_"))
shutil.copytree(PKG, tmp / "pkg")
for cmd in [["code/15_figures_v11.py", "source_data", "OUT/"], ["code/41_tree_tower_si.py", "source_data/analysis/v15", "OUT/"],
            ["code/38b_framework_figure_v14.py", "source_data", "OUT/"], ["code/45_cw_sensitivity.py", "source_data/analysis", "OUT/"]]:
    r = subprocess.run([_sys.executable] + cmd, cwd=tmp / "pkg", capture_output=True, text=True)
    print(cmd[0], "exit", r.returncode, r.stderr.strip().splitlines()[-1:] if r.returncode else "")
print("outputs:", sorted(p.name for p in (tmp / "pkg" / "OUT").iterdir()))
