r"""v15 step 41: Supplementary figure and table for the tree-dominated towers (step 40 outputs).

Writes manuscript_git/Figures/v15/si_tree_towers.{png,pdf} and data/v4/analysis/v15/tree_tower_table.tex
"""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import matplotlib.dates as mdates

import sys
# usage from a review package: python code/41_tree_tower_si.py source_data/analysis/v15 OUT_DIR
A = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\publications\urban_sust\data\v4\analysis\v15")
FIG = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(r"D:\publications\urban_sust\manuscript_git\Figures\v15")
FIG.mkdir(parents=True, exist_ok=True)
TAB = FIG if len(sys.argv) > 2 else A                     # where tree_tower_table.tex is written
M = pd.read_csv(A / "tree_tower_monthly.csv"); M = M[M.radius == 500].copy()
M["t"] = pd.PeriodIndex(M.month, freq="M").to_timestamp()
S = pd.read_csv(A / "tree_tower_sites.csv").set_index("site")
order = ["JP-Fmt", "CN-BeO", "JP-Yms", "KR-Kw1", "KR-Kw2"]
LAB = {"JP-Fmt": "JP-Fmt, Tokyo (inside)", "CN-BeO": "CN-BeO, Beijing (inside)", "JP-Yms": "JP-Yms, Osaka (7.8 km)",
       "KR-Kw1": "KR-Kw1, Seoul (2.8 km)", "KR-Kw2": "KR-Kw2, Seoul (2.6 km)"}

plt.rcParams.update({"font.family": "Arial", "font.size": 8})
fig, ax = plt.subplots(5, 3, figsize=(7.2, 8.6), gridspec_kw={"width_ratios": [3, 1, 1]})
for i, s in enumerate(order):
    d = M[M.site == s].sort_values("t")
    full = d.set_index("t").reindex(pd.date_range(d.t.min(), d.t.max(), freq="MS"))   # gaps break the lines
    a = ax[i, 0]
    a.plot(full.index, full.NEE, "o-", ms=2.2, lw=0.8, color="k", label="observed")
    a.plot(full.index, full.NEE_c_mod, "o-", ms=2.2, lw=0.8, color="#1f8a70", label="model (constrained)")
    a.axhline(0, color="0.7", lw=0.5)
    a.set_ylabel("NEE (g C m$^{-2}$ d$^{-1}$)")
    a.set_title(f"{'abcde'[i]}  {LAB[s]}; trees {S.loc[s, 'frac_trees']:.0%} of 500-m circle",
                loc="left", fontweight="bold", fontsize=7.5)
    a.xaxis.set_major_locator(mdates.YearLocator()); a.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    if i == 0:
        a.legend(loc="lower right", frameon=False, fontsize=7)
    for j, (o, m, lab, unit) in enumerate([("GPP", "GPP_mod", "GPP", "g C m$^{-2}$ d$^{-1}$"),
                                           ("ET", "ET_mod", "ET", "mm d$^{-1}$")], start=1):
        b = ax[i, j]; e = d.dropna(subset=[o, m])
        b.scatter(e[o], e[m], s=5, color="#2f6f8f")
        lim = [0, max(e[o].max(), e[m].max()) * 1.05]
        b.plot(lim, lim, "--", color="0.5", lw=0.6); b.set_xlim(lim); b.set_ylim(lim)
        b.set_title(f"{lab}, r = {np.corrcoef(e[o], e[m])[0, 1]:.2f}", fontsize=7.5)
        b.set_xlabel(f"observed ({unit})", fontsize=7); b.set_ylabel("model", fontsize=7)
fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(FIG / f"si_tree_towers.{ext}", dpi=300)

T = pd.read_csv(A / "tree_tower_metrics.csv"); T = T[T.radius == 500].set_index(["site", "var"])
def n(x, f):
    v = format(x, f)
    return "$-$" + v[1:] if v.startswith("-") else v


rows = []
for s in order:
    r = S.loc[s]; g = lambda k: T.loc[(s, "GPP"), k]
    rows.append(" & ".join([s, r.city, r.igbp, r.urban_centre, n(r.frac_trees * 100, ".0f"), str(int(r.months)),
                            n(r.obs_NEP, ".0f"), n(r.mod_NEP_c, ".0f"), n(r.r_monthly, ".2f"), n(g("obs_mean"), ".2f"),
                            n(g("mod_mean"), ".2f"), n(g("r"), ".2f"), n(r.obs_ET, ".0f"), n(r.mod_ET, ".0f"),
                            n(r.r_ET, ".2f")]) + "\\\\")
(TAB / "tree_tower_table.tex").write_text("\n".join(rows), encoding="utf-8")
print((TAB / "tree_tower_table.tex").read_text(encoding="utf-8"))
