"""v11 step 35: local review package (not published) -> D:/publications/urban_sust/release_v11/

As step 31 (v10) with, for the fifth Codex check: Fig. 3c sheet with all 226 plotted cities (filter tree_area >= 0.01)
next to the dry-city sheet; provenance of the Muenster tower files, the Koppen-Geiger layers and the MCD43A4 asset.


Two stages:
  python 35_v11_export.py data    source_data/ (the v9 package tables + step-29 product-matched dry-city table, with the
                                   v10 derived tables regenerated from the package and compared with the working copy)
                                   and provenance/ (input snapshots identified by hash); run before the figures and the
                                   v10 manuscript builders, which read the package
  python 35_v11_export.py final   code/, manuscript/ (v10 tex, bib, figures), pdf/ (compiled submission PDFs), the Source
                                   Data workbook, README.md and MANIFEST.csv

Source Data workbook (source_data_v11.xlsx): a README sheet with one row per display item (every main-text figure panel,
Supplementary Figure and Supplementary Table) giving its data sheet(s), the file in source_data/ and the step that
wrote it; one data sheet per figure panel (full-precision values) and, for each Supplementary Table, the values as
typeset (parsed from supplementary_v11.tex) next to the full-precision source file.
"""
import hashlib, re, shutil, subprocess, sys
from pathlib import Path
import pandas as pd

CODE = Path(__file__).parent
ROOT = Path(r"D:\publications\urban_sust")
D = ROOT / "data" / "v4"
V9PKG = ROOT / "release_v9" / "source_data"
PKG = ROOT / "release_v11"
SRC = PKG / "source_data"
MS = ROOT / "manuscript_git"
BUILD = ROOT / "build_v11"
V10_IN = ["dry_city_sensitivity.csv", "dry_city_error.csv", "source_pixels_city.csv", "source_pixels_summary.txt"]
V10_OUT = ["v10_dry.csv", "v10_carbon_water_class.csv", "v10_numbers.txt"]
FORC = Path(r"D:\workspace\UFLUX_DALEC\data\ground\forc")
SHUTTLE = Path(r"D:\workspace\climate-finance-grain-risk\data\raw\fluxnet_shuttle\snapshots\fluxnet_shuttle_snapshot_20261022T105907.csv")
TRAIN = D / "site_training" / "fluxnet_monthly_features_v35rules.parquet"
META = Path(r"D:\workspace\UFLUX\2_Monthly\UFLUX_monthly_final_meta.json")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def stage_data():
    if PKG.exists():
        shutil.rmtree(PKG)
    shutil.copytree(V9PKG, SRC)
    (SRC / "analysis" / "v10").mkdir(parents=True)
    for f in V10_IN:
        shutil.copy2(D / "analysis" / "v10" / f, SRC / "analysis" / "v10" / f)
    r = subprocess.run([sys.executable, str(CODE / "30_v10_tables.py"), str(SRC), str(SRC / "analysis" / "v10")],
                       capture_output=True, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    for f in V10_OUT:
        assert (SRC / "analysis" / "v10" / f).read_bytes() == (D / "analysis" / "v10" / f).read_bytes(), f
    print("v10 derived tables identical in package and working copy")
    # provenance: inputs outside the package, identified by hash (not redistributed)
    pv = PKG / "provenance"; pv.mkdir()
    rows = [{"input": "ForC database tables (forc-db/ForC, GitHub data folder)", "file": p.name, "sha256": sha(p),
             "bytes": p.stat().st_size, "retrieved": "2026-11-26", "used_by": "08_knowledge_prior_test.py"}
            for p in [FORC / "ForC_measurements.csv", FORC / "ForC_sites.csv"]]
    rows += [{"input": "FLUXNET Shuttle snapshot (site and product list; ONEFlux v1.3 products)", "file": SHUTTLE.name,
              "sha256": sha(SHUTTLE), "bytes": SHUTTLE.stat().st_size, "retrieved": "2026-10-22",
              "used_by": "UFLUX v3.8 site table -> 06_site_training_table.py"},
             {"input": "monthly training table (598 sites, rebuilt from UFLUX v3.8)", "file": TRAIN.name, "sha256": sha(TRAIN),
              "bytes": TRAIN.stat().st_size, "retrieved": "", "used_by": "07, 07b, 08, 14, 19"},
             {"input": "UFLUX v3.8 model metadata (feature sets)", "file": META.name, "sha256": sha(META),
              "bytes": META.stat().st_size, "retrieved": "", "used_by": "05, 07, 07b, 08, 14, 19"}]
    MU = Path("operator_supplied_tower_files")
    KG = Path(r"D:\workspace\UFLUX\0_Data\Grid\Beck_KG_V1")
    rows += [{"input": f"Muenster urban tower {t}, daily CO2 fluxes (provided by the tower operators; no public release)",
              "file": f"{t}_daily_CO2_fluxes.xlsx", "sha256": sha(MU / f"{t}_daily_CO2_fluxes.xlsx"),
              "bytes": (MU / f"{t}_daily_CO2_fluxes.xlsx").stat().st_size, "retrieved": "2026-10-29", "used_by": "11b"}
             for t in ["DEHsb", "DEStr"]]
    rows += [{"input": f"Koppen-Geiger present-day map, Beck et al. 2018 V1 ({lab})", "file": f.name, "sha256": sha(f),
              "bytes": f.stat().st_size, "retrieved": "", "used_by": use}
             for f, lab, use in [(KG / "Beck_KG_V1_present_0p0083.tif", "1 km; sampled at tower coordinates", "UFLUX v3.8 site table, 11b"),
                                 (KG / "Beck_KG_V1_present_0p083.tif", "1/12 deg; city grid", "04")]]
    rows += [{"input": "MODIS MCD43A4 Collection 6.1 daily NBAR (Google Earth Engine asset MODIS/061/MCD43A4), tower pixel",
              "file": "", "sha256": "", "bytes": "", "retrieved": "", "used_by": "UFLUX v3.8 training EVI2 (06), 11b"}]
    pd.DataFrame(rows).to_csv(pv / "upstream_inputs.csv", index=False)
    # training sites: identifiers and product names from the Shuttle snapshot (no personal data), record lengths
    m = pd.read_parquet(TRAIN)
    ids = m.index.get_level_values("ID").astype(str)
    t = pd.DataFrame({"ID": ids, "NEE": m["NEE"].notna().to_numpy(),
                      "LE": m["LE_obs"].notna().to_numpy()})
    g = t.groupby("ID").agg(months_NEE=("NEE", "sum"), months_LE=("LE", "sum"))
    sn = pd.read_csv(SHUTTLE).set_index("site_id")
    cols = ["data_hub", "network", "igbp", "first_year", "last_year", "fluxnet_product_name", "product_id",
            "oneflux_code_version", "product_source_network"]
    out = g.join(sn[cols], how="left")
    assert out.data_hub.notna().all() and len(out) == 598, "training site missing from the Shuttle snapshot"
    out.index.name = "site_id"
    out.to_csv(pv / "fluxnet_shuttle_training_sites.csv")
    print("provenance written:", len(rows), "inputs,", len(out), "training sites")


# ---------------------------------------------------------------- Source Data workbook
def strip_tex(x):
    x = x.replace('\\"o', "ö").replace("\\ ", " ")
    x = x.replace("\\textit{", "").replace("\\textbf{", "").replace("\\,", " ").replace("{,}", ",")
    x = x.replace("$-$", "-").replace("\\%", "%").replace("\\&", "&").replace('\\"U', "Ü").replace('\\"u', "ü")
    x = re.sub(r"\\(mathrm|text|emph)\{([^}]*)\}", r"\2", x)
    x = x.replace("$", "").replace("{", "").replace("}", "").replace("~", " ").replace("\\pm", "±")
    x = re.sub(r"\\[a-zA-Z]+\s?", "", x)
    return re.sub(r"\s+", " ", x).strip()


def tex_tables(si):
    """Supplementary Tables in order of appearance: label -> (number, title, DataFrame of typeset cells)."""
    out = {}
    for k, mt in enumerate(re.finditer(r"\\supptablecaption\{(.*?)\}\{.*?\\label\{(tab:[A-Za-z_]+)\}", si, re.S), start=1):
        title, lab = mt.group(1), mt.group(2)
        lt = si.rfind("\\begin{longtable}", 0, mt.start())
        if lt >= 0 and si.index("\\end{longtable}", lt) > mt.end():          # caption inside a longtable
            j = si.index("\\end{longtable}", lt)
            hd = si[si.index("\\toprule", lt):si.index("\\endfirsthead", lt)]
            body = si[si.index("\\endhead", lt) + len("\\endhead"):j]
            body = hd + "\\\\" + body
        else:
            i = si.index("\\begin{tabular}", mt.end()); j = si.index("\\end{tabular}", i)
            body = si[i:j]
            body = body[body.index("}", body.index("}{") + 2) + 1:]
        body = re.sub(r"\\(top|mid|bottom)rule|\\cmidrule(\([lr]+\))?\{[^}]*\}|\\addlinespace|\\hline", "", body)
        rows = []
        for r in body.split("\\\\"):
            r = r.strip()
            if not r:
                continue
            cells = []
            for c in r.split("&"):
                mc = re.match(r"\s*\\multicolumn\{(\d+)\}\{[^}]*\}\{(.*)\}\s*$", c, re.S)
                if mc:
                    cells += [strip_tex(mc.group(2))] + [""] * (int(mc.group(1)) - 1)
                else:
                    cells.append(strip_tex(c))
            if any(cells):
                rows.append(cells)
        w = max(len(r) for r in rows)
        out[lab] = (k, strip_tex(title), pd.DataFrame([r + [""] * (w - len(r)) for r in rows]))
    return out


A_ = "analysis/"
FIG = [  # (display, panel/content, sheet, files in source_data, step, filter)
    ("Fig. 1", "a-c city NEP, climate group, green-space fraction", "Fig1_city", [A_ + "results_city.csv"], "10, 12", None),
    ("Fig. 2", "a tree contribution ratio (four level choices)", "Fig2a_tree_levels", [A_ + "v7/v7_city_levels.csv"], "16", None),
    ("Fig. 2", "b area, NEP and ET shares by class", "Fig2b_class_shares", [A_ + "city_class_period.csv"], "10", "all"),
    ("Fig. 2", "c added-variable plot", "Fig2c_added_variable", [A_ + "v7/v7_added_variable.csv"], "16", None),
    ("Fig. 3", "a,b carbon per water and tree ratio by city", "Fig3ab_carbon_water", [A_ + "v7/v7_carbon_water_city.csv"], "16", None),
    ("Fig. 3", "a pooled class values", "Fig3a_class_pooled", [A_ + "v7/v7_class_pooled.csv"], "16", None),
    ("Fig. 3", "c filled markers: all 226 plotted cities (tree_area >= 0.01; x tree_P_imerg, y tree_ET_c, cap with IMERG; colour KG)", "Fig3c_all_cities", [A_ + "v7/v7_carbon_water_city.csv", A_ + "results_city.csv"], "16", "fig3c"),
    ("Fig. 3", "c labelled dry cities: open markers (x tree_P_era5, y ETc_era5_0.10_0.50), bars (ETc_min/1.20 to ETc_max)", "Fig3c_dry_cities", [A_ + "v10/v10_dry.csv"], "29, 30", None),
    ("Fig. 4", "a transition pathways (city points, means)", "Fig4a_transitions", [A_ + "v7/v7_transition.csv"], "16", None),
    ("Fig. 4", "b centre and periphery", "Fig4b_zones", [A_ + "results_zone.csv"], "10, 12", None),
    ("Fig. 5", "a,b tower site-months (500 m)", "Fig5ab_tower_months", [A_ + "tower_monthly.csv"], "11b", "r500"),
    ("Fig. 5", "c site-mean bias (500 m)", "Fig5c_tower_sites", [A_ + "tower_metrics.csv"], "11b", "r500"),
    ("Fig. 5", "legend samples (sites, months, r)", "Fig5_tower_samples", [A_ + "v8/v8_tower_samples.csv"], "22", None),
    ("Supplementary Fig. 1", "city locations, climate group, population", "SFig1_cities", ["cities_254.csv", A_ + "results_city.csv"], "01, 12", "sfig1"),
    ("Supplementary Fig. 2", "a,b NEP and tree ratio for four level choices", "SFig2ab_levels", [A_ + "v7/v7_city_levels.csv"], "16", None),
    ("Supplementary Fig. 2", "c tree ratio with and without PFT (40 cities)", "SFig2c_noPFT", [A_ + "v7/v7_noLC_city.csv"], "14, 16", None),
    ("Supplementary Fig. 3", "a within-city predictor importance (254 cities)", "SFig3a_drivers_within", [A_ + "driver_within_city.csv"], "13c", None),
    ("Supplementary Fig. 3", "b cross-city predictor importance", "SFig3b_drivers_across", [A_ + "driver_across_city.csv"], "13c", None),
    ("Supplementary Fig. 4", "a-c within-city correlations, per-capita NEP, NTL ratio and vegetation change", "SFig4_socioeconomic", [A_ + "results_socio_city.csv"], "13", None),
    ("Supplementary Fig. 4", "b per-capita NEP (WorldPop)", "SFig4b_percapita", [A_ + "v7/v7_percapita.csv"], "16", None),
    ("Supplementary Fig. 4", "annual population and night-time lights by city", "SFig4_city_year_pop_ntl", [A_ + "city_year_pop.csv", A_ + "city_year_ntl.csv"], "04d, 04e, 13", "merge_year"),
]
STAB_SRC = {  # Supplementary Table label -> (files in source_data, step)
    "tab:mask": ([A_ + "v7/v7_mask_by_class.csv"], "16"),
    "tab:model_cv": (["models/nee_cv_comparison.csv", "models/le_cv_comparison.csv", "models/noLC/noLC_cv.csv"], "07, 07b, 14"),
    "tab:priors": (["models/nep_gpp_prior.csv", "models/forc_nep_gpp_ratio.csv"], "08, 10"),
    "tab:fold_prior": ([A_ + "v8/fold_prior_cv.csv", A_ + "v8/fold_prior_cv_sites.csv"], "19"),
    "tab:levels": ([A_ + "v7/v7_city_levels.csv", A_ + "v7/v7_class.csv"], "16"),
    "tab:class_signed": ([A_ + "v8/v8_class_signed.csv"], "22"),
    "tab:noLC": ([A_ + "v7/v7_noLC_city.csv", A_ + "noLC/compare_city.csv"], "14, 16"),
    "tab:noLC_transitions": ([A_ + "v7/v7_pathways_noLC.csv"], "16"),
    "tab:etp": ([A_ + "v7/v7_carbon_water_city.csv"], "16"),
    "tab:dry": ([A_ + "v10/v10_dry.csv"], "29, 30"),
    "tab:dry_scen": ([A_ + "v10/v10_dry.csv"], "29, 30"),
    "tab:pathways": ([A_ + "v7/v7_pathways.csv", A_ + "v7s/v7_pathways_strict.csv"], "16"),
    "tab:composition": ([A_ + "v7/v7_added_variable.csv", A_ + "results_socio_city.csv"], "16"),
    "tab:drivers": ([A_ + "driver_across_city.csv", A_ + "driver_within_city.csv"], "13c"),
    "tab:audit_pixel": ([A_ + "v8/audit.txt"], "21"),
    "tab:audit_et": ([A_ + "v9/audit_v9.txt"], "25"),
    "tab:audit_missing": ([A_ + "v9/audit_v9.txt"], "25"),
    "tab:tower_samples": ([A_ + "v8/v8_tower_samples.csv"], "22"),
    "tab:tower_skill": ([A_ + "v7/v7_tower_skill.csv"], "16"),
    "tab:towers": ([A_ + "tower_metrics.csv"], "11b"),
    "tab:city_list": ([A_ + "results_city.csv", "cities_254.csv"], "01, 10, 12"),
}
EXTRA = [  # values quoted in the text without a display of their own
    ("Text (Supplementary Note 3)", "signed and positive carbon per water by class", "Text_carbon_water_class", [A_ + "v10/v10_carbon_water_class.csv"], "30", None),
    ("Text (Supplementary Note 1)", "area denominators", "Text_denominators", [A_ + "v8/v8_denominators.csv"], "22", None),
    ("Text (Supplementary Note 7)", "calendar check, 254 cities", "Text_calendar_city", [A_ + "v9/calendar_city.csv"], "24", None),
    ("Text (Results, water)", "ET error at 71 dry FLUXNET sites", "Text_dry_ET_error", [A_ + "v10/dry_city_error.csv"], "29", None),
    ("Text (Supplementary Note 3)", "area with negative mean NEP by city and class", "Text_source_pixels", [A_ + "v10/source_pixels_city.csv"], "34", None),
]


def load(files, flt):
    if flt == "merge_year":
        a, b = (pd.read_csv(SRC / f) for f in files)
        return a.merge(b, on=[c for c in a.columns if c in b.columns and c in ("city_id", "year")], how="outer")
    df = pd.read_csv(SRC / files[0])
    if flt == "all":
        df = df[df.period == "all"]
    elif flt == "r500":
        df = df[df.radius == 500]
    elif flt == "fig3c":
        kg = pd.read_csv(SRC / files[1]).set_index("city_id").KG
        df = df[df.tree_area >= 0.01][["city_id", "tree_area", "tree_P_imerg", "tree_ET_c", "tree_P_era5", "tree_ET"]]
        df.insert(1, "KG", df.city_id.map(kg)); assert len(df) == 226
    elif flt == "sfig1":
        rc = pd.read_csv(SRC / files[1])[["city_id", "KG"]]
        df = df.drop(columns=[c for c in df.columns if c == "geometry"]).merge(rc, on="city_id", how="left")
    return df


def stage_final():
    for sub in ["code", "manuscript", "pdf"]:
        if (PKG / sub).exists():
            shutil.rmtree(PKG / sub)
    (PKG / "code").mkdir()
    for p in sorted(CODE.glob("*.py")) + sorted(CODE.glob("*.ps1")) + sorted(CODE.glob("*.tex")):
        shutil.copy2(p, PKG / "code" / p.name)
    (PKG / "manuscript").mkdir()
    for f in ["sn-article_v11.tex", "supplementary_v11.tex", "sn-bibliography_v11.bib"]:
        shutil.copy2(MS / f, PKG / "manuscript" / f)
    shutil.copytree(MS / "Figures" / "v11", PKG / "manuscript" / "Figures" / "v11")
    (PKG / "pdf").mkdir()
    for f in ["sn-article_v11.pdf", "supplementary_v11.pdf"]:
        shutil.copy2(BUILD / f, PKG / "pdf" / f)
    si = (MS / "supplementary_v11.tex").read_text(encoding="utf-8")
    tabs = tex_tables(si)
    assert set(tabs) == set(STAB_SRC), f"table index mismatch: {set(tabs) ^ set(STAB_SRC)}"
    idx, sheets = [], {}
    for disp, what, sh, files, step, flt in FIG + EXTRA:
        sheets[sh] = load(files, flt)
        idx.append({"display": disp, "content": what, "sheet": sh, "files in source_data": "; ".join(files), "step": step})
    idx.append({"display": "Supplementary Fig. 5", "content": "analytical framework (diagram, no data)", "sheet": "",
                "files in source_data": "", "step": "15"})
    for lab, (k, title, df) in sorted(tabs.items(), key=lambda x: x[1][0]):
        files, step = STAB_SRC[lab]
        sh = f"STab{k}_{lab[4:]}"[:31]
        sheets[sh] = df
        for f in files:
            assert (SRC / f).exists(), f
        idx.append({"display": f"Supplementary Table {k}", "content": f"{title} (values as typeset; full precision in the files)",
                    "sheet": sh, "files in source_data": "; ".join(files), "step": step})
    for f in [r["files in source_data"] for r in idx]:
        for g in filter(None, f.split("; ")):
            assert (SRC / g).exists(), g
    with pd.ExcelWriter(PKG / "source_data_v11.xlsx") as xw:
        pd.DataFrame(idx).to_excel(xw, sheet_name="README", index=False)
        for sh, df in sheets.items():
            df.to_excel(xw, sheet_name=sh[:31], index=False, header=not sh.startswith("STab"))
    n_tab = sum(1 for r in idx if r["display"].startswith("Supplementary Table"))
    print(f"workbook: {len(sheets)} data sheets; {n_tab} Supplementary Tables, "
          f"{sum(1 for r in idx if 'Fig.' in r['display'])} figure rows")
    (PKG / "README.md").write_text(README, encoding="utf-8")
    man = [{"file": str(p.relative_to(PKG)).replace("\\", "/"), "sha256": sha(p), "bytes": p.stat().st_size}
           for p in sorted(PKG.rglob("*")) if p.is_file() and p.name != "MANIFEST.csv"]
    pd.DataFrame(man).to_csv(PKG / "MANIFEST.csv", index=False)
    print("package:", PKG, len(man), "files,", round(sum(m["bytes"] for m in man) / 1e6, 1), "MB")


README = """# Urban tree carbon uptake and water use: review package (v11)

Local package for editors and reviewers; not published.

## Contents
- `source_data_v11.xlsx`: Source Data. The README sheet lists every display item of manuscript v11 (main Figs. 1-5 by
  panel, Supplementary Figs. 1-5, Supplementary Tables 1-21 and values quoted only in the text) with its sheet, the
  file in `source_data/` it was copied from and the pipeline step that wrote that file. Figure sheets hold the full
  plotted values; each Supplementary Table sheet holds the values as typeset, with full precision in the listed files.
  Supplementary Fig. 5 is a diagram and has no data.
- `source_data/`: frozen analysis tables in the layout of the working data directory (`data/v4`).
- `provenance/`: inputs that are not redistributed, identified by SHA-256: the ForC tables (retrieved 2026-11-26),
  the FLUXNET Shuttle snapshot of 2026-10-22 (ONEFlux v1.3 products), the monthly training table, the UFLUX model
  metadata, the two Muenster tower files and the Koppen-Geiger layers (the MCD43A4 asset is named); `fluxnet_shuttle_training_sites.csv` lists the 598 training sites with their Shuttle product names and
  record lengths (no personal data).
- `code/`: pipeline steps as run (code/v4).
- `manuscript/`, `pdf/`: v11 LaTeX sources, figures and the compiled PDFs.
- `MANIFEST.csv`: SHA-256 and size of every file.

## Which steps run from this package
Run from the frozen tables in `source_data/` (input paths are set at the top of each script):
- `30_v10_tables.py source_data source_data/analysis/v10` (dry-city tables, carbon per water, numbers; rerun by step
  35 and byte-identical to the working copy);
- `15_figures_v11.py` (all figures; reads `release_v11/source_data`);
- `18_make_si_v8.py`, `18_make_si_v9.py`, `33_make_si_v10.py`, `36_make_si_v11.py` (Supplementary Information) and `23_make_main_v8.py`,
  `28_make_main_v9.py`, `32_make_main_v10.py`, `37_make_main_v11.py` (main text); `12_city_results.py` and `17_v7_numbers.py` read only
  analysis tables.

Need upstream inputs that are not in the package:
- 30-m rasters (about 1 TB): `02`-`05`, `09`, `09b`, `10`, `11a`, `11b` (also urban tower files), `13`, `13a`, `13b`,
  `14`, `16`, `20`, `21`, `24`, `25`, `29`, `34`;
- driver samples written by `13b` (parquet, from the rasters): `13c`;
- FLUXNET training table and UFLUX v3.8 metadata (`provenance/upstream_inputs.csv`): `06`, `07`, `07b`, `08`, `14`, `19`
  (`08` also reads the ForC tables);
- the package builders `22`, `27`, `31` and `35` assemble the frozen tables from the working data directory.
"""

if __name__ == "__main__":
    {"data": stage_data, "final": stage_final}[sys.argv[1]]()
