"""v11 figures -> manuscript_git/Figures/v11/, regenerated only from the review package (step 35, release_v11/source_data).
Fifth Codex check: Fig. 4a x-axis -480..400 (no clipped city points); SFig. 5 framework box without GDP.
Otherwise as v10:
Fourth Codex check: Fig. 3c open ERA5-Land markers plot tree ET_c capped with ERA5-Land rainfall (product-matched,
v10_dry.csv ETc_era5_0.10_0.50); Fig. 5a NEE axis widened to (-12, 24) so no observed site-month is clipped.
Otherwise identical to step 15_figures_v9 (docstring below).

Runs the v8 figure code (which runs the v6/v7 drawing code) on the package and changes, for the third Codex check:
  Fig. 3c  dry cities = the IMERG set of v9_dry.csv (city-mean IMERG rainfall < 500 mm, >= 1% tree cover), the same
           table as Supplementary Tables 10a,b; vertical bars span tree ET_c over both cap products x six greenness
           threshold pairs, the lower end further divided by 1 + the 75th-percentile ET overestimate
  SFig. 2c axis labels: models with / without the plant functional type (not "land-cover-free")
  SFig. 5  inputs box distinguishes model drivers (ERA5-Land, GLEAM on the 0.05 deg grid) from the rainfall used for
           the cap and the water-budget comparison (IMERG V07, 0.1 deg; ERA5-Land as alternative)
"""
import sys, types
from pathlib import Path

CODE = Path(__file__).parent
# usage from a review package: python code/15_figures_v11.py source_data OUT_DIR   (defaults: release_v11, Figures/v11)
PKG = Path(sys.argv[1]).resolve().as_posix() if len(sys.argv) > 1 else "D:/publications/urban_sust/release_v11/source_data"
OUT9 = Path(sys.argv[2]).resolve().as_posix() + "/" if len(sys.argv) > 2 else "D:/publications/urban_sust/manuscript_git/Figures/v11/"
Path(OUT9).mkdir(parents=True, exist_ok=True)
sys.argv = sys.argv[:1] + sys.argv[3:]          # the v8 runner reads remaining arguments as a figure list
t = (CODE / "15_figures_v8.py").read_text(encoding="utf-8")
REP = [
    ('SRC = r"D:\\publications\\urban_sust\\data\\v4\\analysis\\v8\\source_data"', f'SRC = r"{PKG}"'),
    ('OUT8 = "D:/publications/urban_sust/manuscript_git/Figures/v8/"', f'OUT8 = "{OUT9}"'),
    # SFig. 5 framework (v6 ed6) and SFig. 2c (v7 ed2): extra replacements in the v6/v7 sources
    ("             ('nm2 = {\"tree\"', 'nm2 = {\"EVI\": \"EVI2\", \"tree\"')]:",
     "             ('nm2 = {\"tree\"', 'nm2 = {\"EVI\": \"EVI2\", \"tree\"'),\n"
     "             ('Dynamic World land cover\\\\nERA5-Land, GLEAM, IMERG (0.05°)', "
     "'Dynamic World land cover\\\\nDrivers: ERA5-Land, GLEAM (0.05° grid)\\\\nCap and ET/P: IMERG V07 rainfall (0.1°)'),\n"
     "             ('LC-free sensitivity', 'models without PFT')]:"),
    ("             ('if __name__ == \"__main__\":', 'if False:')]:",
     "             ('if __name__ == \"__main__\":', 'if False:'),\n"
     "             ('ax[2].set_xlabel(\"Tree ratio, models with land cover\"); ax[2].set_ylabel(\"Tree ratio, land-cover-free models\")', "
     "'ax[2].set_xlabel(\"Tree ratio, models with PFT\"); ax[2].set_ylabel(\"Tree ratio, models without PFT\")')]:"),
    # Fig. 3c: one dry-city table
    ("    add = ('    dr = pd.read_csv(V8 + \"v8_dry.csv\", index_col=0)\\n'\n"
     "           '    for n, r in dry.iterrows():\\n'\n"
     "           '        if n in dr.index:\\n'\n"
     "           '            e = dr.loc[n]\\n'\n"
     "           '            ax[2].plot([r.tree_P_imerg] * 2, [e.ETc_imerg_min / (1 + ER), e.ETc_imerg_max], color=\"#333333\", lw=0.5, zorder=4)\\n'\n"
     "           '    lim = [30, 5000]')\n"
     "    body = body.replace(\"    lim = [30, 5000]\", add, 1)\n",
     "    add = ('    for n, r in dry.iterrows():\\n'\n"
     "           '        e = DR.loc[n]\\n'\n"
     "           '        ax[2].plot([r.tree_P_imerg] * 2, [e.ETc_min / (1 + ER), e.ETc_max], color=\"#333333\", lw=0.5, zorder=4)\\n'\n"
     "           '    lim = [30, 5000]')\n"
     "    body = body.replace(\"    lim = [30, 5000]\", add, 1)\n"
     "    a_ = '    dry = t[t.tree_P_imerg < 500].sort_values(\"tree_ET_c\")'\n"
     "    assert a_ in body\n"
     "    body = body.replace(a_, '    dry = t[t.index.isin(DR.index[DR.elig_imerg])].sort_values(\"tree_ET_c\"); assert len(dry) == DR.elig_imerg.sum()')\n"),
    ('label="thresholds, ET error"', 'label="scenario range"'),
    ("    ns = dict(f7.__dict__); ns[\"V8\"] = V8\n",
     "    ns = dict(f7.__dict__); ns[\"V8\"] = V8\n    ns[\"DR\"] = pd.read_csv(SRCF + \"analysis/v10/v10_dry.csv\", index_col=0)\n"),
]
# v10 (fourth Codex check); applied after the v9 replacements above, partly to text they inserted
F3_OLD = ('ax[2].scatter(dry.tree_P_era5, dry.tree_ET_c, s=8, facecolor="none", edgecolor="#444444", lw=0.4, label="ERA5-Land P")',
          '[r.tree_P_imerg, r.tree_P_era5], [r.tree_ET_c, r.tree_ET_c]')
F3_NEW = ('ax[2].scatter(dry.tree_P_era5, DR.loc[dry.index, "ETc_era5_0.10_0.50"], s=8, facecolor="none", edgecolor="#444444", lw=0.4, label="ERA5-Land P and cap")',
          '[r.tree_P_imerg, r.tree_P_era5], [r.tree_ET_c, DR.loc[n, "ETc_era5_0.10_0.50"]]')
REP += [
    # Fig. 3c: open markers = ERA5-Land-capped ET_c against ERA5-Land rainfall (product-matched)
    ("    body = body.replace(\"    lim = [30, 5000]\", add, 1)\n",
     "    body = body.replace(\"    lim = [30, 5000]\", add, 1)\n"
     f"    for a_, b_ in [{F3_OLD[0]!r}, {F3_NEW[0]!r}], [{F3_OLD[1]!r}, {F3_NEW[1]!r}]:\n"
     "        assert a_ in body, a_\n"
     "        body = body.replace(a_, b_)\n"),
    # Fig. 5a: no observed NEE site-month clipped (max observed 22.1)
    ('("NEE", "NEE_c_mod", "NEE", "g C m$^{-2}$ d$^{-1}$", (-12, 20))', '("NEE", "NEE_c_mod", "NEE", "g C m$^{-2}$ d$^{-1}$", (-12, 24))'),
]
# v11 (fifth Codex check): Fig. 4a axis shows all city points (min -459, Naples); framework box no longer lists GDP,
# which is not analysed in the paper. Applied to the replacement lists that the v8 code passes to the v6/v7 sources.
REP += [
    ("             ('LC-free sensitivity', 'models without PFT')]:",
     "             ('LC-free sensitivity', 'models without PFT'),\n"
     "             ('population, night-time lights and GDP', 'population and night-time lights')]:"),
    ("'ax[2].set_xlabel(\"Tree ratio, models with PFT\"); ax[2].set_ylabel(\"Tree ratio, models without PFT\")')]:",
     "'ax[2].set_xlabel(\"Tree ratio, models with PFT\"); ax[2].set_ylabel(\"Tree ratio, models without PFT\")'),\n"
     "             ('ax[0].set_xlim(-400, 400)', 'ax[0].set_xlim(-480, 400)')]:"),
]
for a, b in REP:
    assert a in t, a[:80]
    t = t.replace(a, b)
m = types.ModuleType("f11"); m.__file__ = str(CODE / "15_figures_v11.py")
sys.argv = [sys.argv[0]] + sys.argv[1:]
exec(compile(t, "15_figures_v8[v11]", "exec"), {"__name__": "__main__", "__file__": str(CODE / "15_figures_v8.py")})
