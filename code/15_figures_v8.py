"""v8 figures -> manuscript_git/Figures/v8/, regenerated only from the frozen export (step 22, source_data/).
Runs the v6 and v7 drawing code on the export and replaces the panels changed for the second Codex check:
  Fig. 2a  axes extended to 0.001% so that all 254 cities are drawn (Riyadh 0.002%, Kuwait City, Mogadishu)
  Fig. 3c  vertical bars: tree ET_c over six greenness thresholds, lower end reduced by the 75th-percentile ET
           overestimate at dry FLUXNET sites (step 20)
  Fig. 5   "all available site-months" with n per sample; ET uncapped; panel c shows every site, sites with
           fewer than six months hatched
  SFig. 3  EVI labelled EVI2
"""
import importlib.util, os, sys, types
from pathlib import Path
import numpy as np, pandas as pd

CODE = Path(__file__).parent
SRC = r"D:\publications\urban_sust\data\v4\analysis\v8\source_data"
SRCF = SRC.replace("\\", "/") + "/"
OUT8 = "D:/publications/urban_sust/manuscript_git/Figures/v8/"


def module(name, text):
    m = types.ModuleType(name); m.__file__ = str(CODE / f"{name}.py")
    exec(compile(text, name, "exec"), m.__dict__); return m


t6 = (CODE / "15_figures_v6.py").read_text(encoding="utf-8")
for a, b in [('D = "D:/publications/urban_sust/data/v4/"', f'D = "{SRCF}"'),
             ('OUT = "D:/publications/urban_sust/manuscript_git/Figures/v6/"', f'OUT = "{OUT8}"'),
             ('names = {"LUE|LUE_th"', 'names = {"EVI": "EVI2", "LUE|LUE_th"'),
             ('nm2 = {"tree"', 'nm2 = {"EVI": "EVI2", "tree"')]:
    assert a in t6, a; t6 = t6.replace(a, b)
f6 = module("f6", t6)
t7 = (CODE / "15_figures_v7.py").read_text(encoding="utf-8")
for a, b in [('spec = importlib.util.spec_from_file_location("f6", CODE / "15_figures_v6.py"); f6 = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(f6)', "f6 = F6"),
             ('OUT = "D:/publications/urban_sust/manuscript_git/Figures/v7/"', f'OUT = "{OUT8}"'),
             ('if __name__ == "__main__":', 'if False:')]:
    assert a in t7, a; t7 = t7.replace(a, b)
f7 = types.ModuleType("f7"); f7.F6 = f6; f7.__file__ = str(CODE / "15_figures_v7.py")
exec(compile(t7, "f7", "exec"), f7.__dict__)
plt, MM, W, KGC, KGN, tag, save = f6.plt, f6.MM, f6.W, f6.KGC, f6.KGN, f6.tag, f7.save
V7, V8 = SRCF + "analysis/v7/", SRCF + "analysis/v8/"
assert f7.V == V7, f7.V


def fig2_v8():
    """v7 fig2 with the axis floor at 0.001% (all 254 cities on the log axes)"""
    src = (CODE / "15_figures_v7.py").read_text(encoding="utf-8")
    body = src[src.index("def fig2():"):src.index("def fig3():")]
    body = (body.replace("x = np.array([0.05, 100])", "x = np.array([0.001, 100])")
                .replace("ax[0].set_xlim(0.05, 100); ax[0].set_ylim(0.05, 100)", "ax[0].set_xlim(0.001, 100); ax[0].set_ylim(0.03, 100)")
                .replace('ax[0].set_xlabel("Tree share of mapped area (%)")',
                         'ax[0].set_xlabel("Tree share of mapped area (%)")\n    from matplotlib.ticker import FixedLocator, FuncFormatter\n'
                         '    ax[0].xaxis.set_major_locator(FixedLocator([0.001, 0.01, 0.1, 1, 10, 100])); ax[0].yaxis.set_major_locator(FixedLocator([0.1, 1, 10, 100]))\n'
                         '    fm = FuncFormatter(lambda v, _: f"{v:g}"); ax[0].xaxis.set_major_formatter(fm); ax[0].yaxis.set_major_formatter(fm)\n'
                         '    ax[0].text(0.03, 0.97, f"{len(tall)} cities", transform=ax[0].transAxes, va="top", fontsize=6)'))
    ns = dict(f7.__dict__); exec(body.replace("def fig2():", "def _f():"), ns); ns["_f"]()


def fig3_v8():
    src = (CODE / "15_figures_v7.py").read_text(encoding="utf-8")
    body = src[src.index("def fig3():"):src.index("def fig4():")]
    add = ('    dr = pd.read_csv(V8 + "v8_dry.csv", index_col=0)\n'
           '    for n, r in dry.iterrows():\n'
           '        if n in dr.index:\n'
           '            e = dr.loc[n]\n'
           '            ax[2].plot([r.tree_P_imerg] * 2, [e.ETc_imerg_min / (1 + ER), e.ETc_imerg_max], color="#333333", lw=0.5, zorder=4)\n'
           '    lim = [30, 5000]')
    body = body.replace("    lim = [30, 5000]", add, 1)
    body = body.replace('label="ERA5-Land P")', 'label="ERA5-Land P")\n    ax[2].plot([], [], color="#333333", lw=0.5, label="thresholds, ET error")')
    ns = dict(f7.__dict__); ns["V8"] = V8
    ns["ER"] = float(pd.read_csv(V8 + "dry_city_error.csv").e_q75.iloc[0])
    exec(body.replace("def fig3():", "def _f():"), ns); ns["_f"]()


def fig5_v8():
    tm = pd.read_csv(f6.A + "tower_monthly.csv"); tm = tm[tm.radius == 500]
    fig, ax = plt.subplots(1, 3, figsize=(W, 66 * MM), gridspec_kw=dict(wspace=0.55, width_ratios=[1, 1, 1.15]))
    GC = {"vegetated": "#009E73", "urban": "#D55E00"}
    for i, (ov, mv, lab, unit, lim) in enumerate([("NEE", "NEE_c_mod", "NEE", "g C m$^{-2}$ d$^{-1}$", (-12, 20)),
                                                  ("ET", "ET_mod", "ET", "mm d$^{-1}$", (-0.5, 7))]):
        for gname in ["urban", "vegetated"]:
            d = tm[(tm.group == gname)].dropna(subset=[ov, mv])
            r = np.corrcoef(d[ov], d[mv])[0, 1]
            ax[i].scatter(d[ov], d[mv], s=4, color=GC[gname], lw=0, alpha=0.6,
                          label=f"{gname}: {d.site.nunique()} sites,\n{len(d)} months, r = {r:.2f}")
        ax[i].plot(lim, lim, color="#555555", lw=0.6); ax[i].set_xlim(lim); ax[i].set_ylim(lim)
        ax[i].set_xlabel(f"Observed {lab} ({unit})")
        ax[i].set_ylabel("Modelled NEE, constrained (" + unit + ")" if lab == "NEE" else "Modelled ET, uncapped (" + unit + ")")
        ax[i].legend(loc="upper left" if i == 0 else "lower right", markerscale=2, fontsize=5, title="all available site-months", title_fontsize=5)
        tag(ax[i], "ab"[i], x=-0.22)
    rows = []
    for (ov, mv, lab) in [("NEE", "NEE_c_mod", "NEE"), ("ET", "ET_mod", "ET")]:
        d = tm.dropna(subset=[ov, mv]); st = d.groupby(["site", "group"]).agg(n=(ov, "size"), o=(ov, "mean"), p=(mv, "mean")).reset_index()
        st["bias"] = st.p - st.o; st["var"] = lab; rows.append(st)
    st = pd.concat(rows); st = st[~((st["var"] == "NEE") & (st.group == "urban"))]
    st = st.sort_values(["var", "group", "bias"]); y = np.arange(len(st))
    for yy, (_, r) in zip(y, st.iterrows()):
        ax[2].barh(yy, r.bias, color=GC[r.group], height=0.7, hatch="////" if r.n < 6 else None,
                   alpha=0.45 if r.n < 6 else 1, edgecolor="white" if r.n >= 6 else GC[r.group], lw=0.3)
    ax[2].set_yticks(y); ax[2].set_yticklabels([f"{r.site} {r['var']} ({r.n})" for _, r in st.iterrows()], fontsize=4.5)
    ax[2].axvline(0, color="black", lw=0.5)
    ax[2].set_xlabel("Site-mean bias (model − observed)\nNEE g C m$^{-2}$ d$^{-1}$; ET mm d$^{-1}$")
    ax[2].text(0.02, 0.02, "hatched: < 6 months", transform=ax[2].transAxes, ha="left", fontsize=5)
    tag(ax[2], "c", x=-0.55)
    save(fig, "fig5_towers.png")


if __name__ == "__main__":
    os.makedirs(OUT8, exist_ok=True)
    todo = sys.argv[1:] or ["fig1", "fig2", "fig3", "fig4", "fig5", "ed1", "ed2", "ed4", "ed5", "ed6"]
    over = {"fig2": fig2_v8, "fig3": fig3_v8, "fig5": fig5_v8}
    for fn in todo:
        (over.get(fn) or getattr(f7, fn, None) or getattr(f6, fn))()
