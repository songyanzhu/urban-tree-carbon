"""v9 step 27: local review package (not published) -> D:/publications/urban_sust/release_v9/

    source_data/   the frozen v8 export (step 22: every analysis table the paper uses, same layout as data/v4)
                   + analysis/v9/ calendar check (24), worked examples (25) and the v9 derived tables (26, regenerated
                   here from the package itself and compared with the working copy)
    code/          pipeline steps 01-28 exactly as run (code/v4), with SHA-256
    source_data_v9.xlsx   Source Data: one sheet per figure panel / Supplementary Table, README sheet with the file
                   each sheet was copied from
    MANIFEST.csv   full SHA-256 and size of every file in the package
    README.md
"""
import hashlib, shutil, subprocess, sys
from pathlib import Path
import pandas as pd

CODE = Path(__file__).parent
D = Path(r"D:\publications\urban_sust\data\v4")
V8SRC = D / "analysis" / "v8" / "source_data"
PKG = Path(r"D:\publications\urban_sust\release_v9")
SRC = PKG / "source_data"
V9_IN = ["calendar_city.csv", "calendar_summary.txt", "audit_v9.txt"]
V9_OUT = ["v9_dry.csv", "v9_carbon_water_class.csv", "v9_numbers.txt"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


if __name__ == "__main__":
    if PKG.exists():
        shutil.rmtree(PKG)
    shutil.copytree(V8SRC, SRC)
    for f in ["MANIFEST.csv", "MANIFEST_upstream.csv"]:
        (SRC / f).unlink()
    (SRC / "analysis" / "v9").mkdir(parents=True)
    for f in V9_IN:
        shutil.copy2(D / "analysis" / "v9" / f, SRC / "analysis" / "v9" / f)
    # v9 derived tables regenerated from the package, then compared with the working copy
    subprocess.run([sys.executable, str(CODE / "26_v9_tables.py"), str(SRC), str(SRC / "analysis" / "v9")], check=True,
                   capture_output=True)
    for f in V9_OUT:
        a, b = (SRC / "analysis" / "v9" / f).read_bytes(), (D / "analysis" / "v9" / f).read_bytes()
        assert a == b, f"{f} differs between package and working copy"
    print("v9 derived tables identical in package and working copy")
    # code
    (PKG / "code").mkdir()
    for p in sorted(CODE.glob("*.py")) + sorted(CODE.glob("*.ps1")) + sorted(CODE.glob("*.tex")):
        shutil.copy2(p, PKG / "code" / p.name)
    # Source Data workbook
    A, V7, V8, V9 = SRC / "analysis", SRC / "analysis" / "v7", SRC / "analysis" / "v8", SRC / "analysis" / "v9"
    SHEETS = {"Fig1_city": A / "results_city.csv", "Fig2a_tree_levels": V7 / "v7_city_levels.csv",
              "Fig2b_class_ratio": A / "city_class_period.csv", "Fig2c_added_variable": V7 / "v7_added_variable.csv",
              "Fig3_carbon_water": V7 / "v7_carbon_water_city.csv", "Fig3c_STab10_dry_cities": V9 / "v9_dry.csv",
              "Fig4a_transitions": V7 / "v7_transition.csv", "Fig4b_zones": A / "results_zone.csv",
              "Fig5_towers_monthly": A / "tower_monthly.csv", "Fig5_tower_samples": V8 / "v8_tower_samples.csv",
              "SFig2_noPFT": V7 / "v7_noLC_city.csv", "STab_class_signed": V8 / "v8_class_signed.csv",
              "STab_carbon_water_class": V9 / "v9_carbon_water_class.csv",
              "STab_denominators": V8 / "v8_denominators.csv", "STab_fold_prior_cv": V8 / "fold_prior_cv.csv",
              "STab_fold_prior_sites": V8 / "fold_prior_cv_sites.csv", "STab_pathways": V7 / "v7_pathways.csv",
              "STab_mask": V7 / "v7_mask_by_class.csv", "STab_calendar_city": V9 / "calendar_city.csv"}
    with pd.ExcelWriter(PKG / "source_data_v9.xlsx") as xw:
        pd.DataFrame({"sheet": list(SHEETS), "file in source_data": [str(p.relative_to(SRC)).replace("\\", "/") for p in SHEETS.values()]}
                     ).to_excel(xw, sheet_name="README", index=False)
        for nm, p in SHEETS.items():
            df = pd.read_csv(p)
            if nm == "Fig2b_class_ratio":
                df = df[df.period == "all"]
            df.to_excel(xw, sheet_name=nm[:31], index=False)
    (PKG / "README.md").write_text(
        "# Urban tree carbon uptake and water use: review package (v9)\n\n"
        "Local package for editors and reviewers; not published.\n\n"
        "- `code/`: pipeline steps 01-28 as run. Steps 01-10 read the 30-m rasters (not included; about 1 TB),\n"
        "  steps 10-29 read only the tables in `source_data/`.\n"
        "- `source_data/`: frozen analysis tables in the layout of the working data directory. Figures, tables and\n"
        "  numbers of manuscript v9 were regenerated from this directory (steps 15_figures_v9, 18_make_si_v9, 28_make_main_v9).\n"
        "- `source_data_v9.xlsx`: Source Data, one sheet per figure panel or Supplementary Table.\n"
        "- `MANIFEST.csv`: SHA-256 and size of every file.\n\n"
        "Rerun the derived v9 tables: `python code/26_v9_tables.py source_data source_data/analysis/v9`.\n",
        encoding="utf-8")
    man = [{"file": str(p.relative_to(PKG)).replace("\\", "/"), "sha256": sha(p), "bytes": p.stat().st_size}
           for p in sorted(PKG.rglob("*")) if p.is_file() and p.name != "MANIFEST.csv"]
    pd.DataFrame(man).to_csv(PKG / "MANIFEST.csv", index=False)
    print("package:", PKG, len(man), "files,", round(sum(m["bytes"] for m in man) / 1e6, 1), "MB")
