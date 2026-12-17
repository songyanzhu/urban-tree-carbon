"""v7 figures: main 1-5, Extended Data 1-5 -> manuscript_git/Figures/v7/ (300 dpi, 180 mm, Arial 7 pt).
Re-uses the v6 drawing code (15_figures_v6.py) and replaces the panels changed for the Codex pre-submission check:
  Fig. 2a  axes extended so that every city is drawn (tree area down to 0.1 %)
  Fig. 2c  added-variable plot of the fitted model (green-space fraction, climate group, region, log P) (item 6)
  Fig. 3   tree-pixel precipitation on the x axis, capped and uncapped ET in c (item 3), positive NEP labelled
  Fig. 4a  vegetation->built separated from other->built; valid-in-both-periods pixels (items 5, 7)
  Fig. 5   urban tower evaluation, promoted from Extended Data, with site-level bias (item 2)
  ED2      NEP level choices (none / common vegetation range / class ranges / class median) and land-cover-free models (item 1)
"""
import importlib.util, os
from pathlib import Path
import numpy as np, pandas as pd
CODE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("f6", CODE / "15_figures_v6.py"); f6 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f6)
plt, MM, W, KGC, KGN, CLC, DIV, tag, boxes = f6.plt, f6.MM, f6.W, f6.KGC, f6.KGN, f6.CLC, f6.DIV, f6.tag, f6.boxes
A, D = f6.A, f6.D; V = A + "v7/"
OUT = "D:/publications/urban_sust/manuscript_git/Figures/v7/"; os.makedirs(OUT, exist_ok=True)
RENAME = {"ed1_city_locations.png": "ed1_city_locations.png", "ed4_drivers.png": "ed3_drivers.png",
          "ed5_socioeconomic.png": "ed4_socioeconomic.png", "ed6_framework.png": "ed5_framework.png"}
def save(fig, name):
    name = RENAME.get(name, name)
    fig.savefig(OUT + name, bbox_inches="tight", facecolor="white"); plt.close(fig); print("wrote", name)
f6.save = save
c, q, s = f6.c, f6.q, f6.s
lev = pd.read_csv(V + "v7_city_levels.csv").set_index("city_id")
cw = pd.read_csv(V + "v7_carbon_water_city.csv").set_index("city_id")
nm = pd.read_csv(D + "cities_254.csv", index_col="city_id").GC_UCN_MAI_2025


def fig2():
    fig, ax = plt.subplots(1, 3, figsize=(W, 62 * MM), gridspec_kw=dict(width_ratios=[1, 1.1, 1], wspace=0.45))
    t = q[q.cls == "trees"].copy(); t["region"] = s.region.reindex(t.city_id).values
    tall = lev.copy(); tall["region"] = s.region.reindex(tall.index)
    x = np.array([0.05, 100])
    for m, ls in [(1, "--"), (2, ":"), (4, ":")]:
        ax[0].plot(x, np.minimum(m * x, 100), color="#555555", lw=0.6, ls=ls, zorder=1)
    for r, col in f6.REGC.items():
        d = tall[tall.region == r]
        ax[0].scatter(100 * d.tree_area, 100 * d.tree_pos_NEP_c, s=6, color=col, lw=0.2, edgecolor="white", label=r, zorder=3)
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].set_xlim(0.05, 100); ax[0].set_ylim(0.05, 100)
    ax[0].set_xlabel("Tree share of mapped area (%)"); ax[0].set_ylabel("Tree share of positive NEP (%)")
    ax[0].legend(loc="lower right", handletextpad=0.1, markerscale=1.5, fontsize=5.5); tag(ax[0], "a", x=-0.22)
    ks = [k for k in f6.ORDER if k in q.cls.unique()]
    data = [q.loc[q.cls == k, "ratio"].values for k in ks]
    boxes(ax[1], ks, data, [CLC[k] for k in ks])
    ax[1].axhline(1, color="black", lw=0.5); ax[1].set_yscale("log"); ax[1].set_ylim(1e-3, 40)
    for i, d in enumerate(data):
        ax[1].text(i, 15, f"{(d > 1).sum()}/\n{len(d)}", ha="center", fontsize=5, linespacing=1.0)
    ax[1].set_ylabel("Contribution ratio\n(share of positive NEP / share of area)"); tag(ax[1], "b", x=-0.25)
    av = pd.read_csv(V + "v7_added_variable.csv").set_index("city_id")
    for k in "ABCDE":
        m = av.KG == k
        if m.any():
            ax[2].scatter(100 * av.res_tshare[m], av.res_NEP[m], s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    b, a0 = np.polyfit(100 * av.res_tshare, av.res_NEP, 1); xx = np.array([av.res_tshare.min(), av.res_tshare.max()]) * 100
    ax[2].plot(xx, a0 + b * xx, color="black", lw=0.8); ax[2].axhline(0, color="#BBBBBB", lw=0.4); ax[2].axvline(0, color="#BBBBBB", lw=0.4)
    ax[2].set_xlabel("Tree share of green space\n| controls (%)"); ax[2].set_ylabel("City NEP | controls\n(g C m$^{-2}$ yr$^{-1}$)")
    ax[2].legend(loc="upper left", handletextpad=0.1, markerscale=1.5, fontsize=5.5); tag(ax[2], "c", x=-0.3)
    save(fig, "fig2_tree_contribution.png")


def fig3():
    fig, ax = plt.subplots(1, 3, figsize=(W, 62 * MM), gridspec_kw=dict(wspace=0.45, width_ratios=[0.9, 1, 1]))
    a = f6.a
    sh = a.groupby("cls")[["S", "E", "C"]].sum().div(a.city_id.nunique()) * 100
    sh = sh.reindex([k for k in ["trees", "grass", "shrub", "crops", "flooded", "built", "bare", "water", "snow"] if k in sh.index])
    for j, col in enumerate(["S", "E", "C"]):
        bot = 0
        for k, v in sh[col].items():
            ax[0].bar(j, v, bottom=bot, color=CLC[k], width=0.65, edgecolor="white", lw=0.8, label=k if j == 0 else None)
            if v > 6: ax[0].text(j, bot + v / 2, f"{v:.0f}", ha="center", va="center", fontsize=6,
                                 color="white" if k in ["trees", "built", "shrub", "water"] else "black")
            bot += v
    ax[0].set_xticks([0, 1, 2]); ax[0].set_xticklabels(["Area", "ET$_c$", "Positive\nNEP"]); ax[0].set_ylim(0, 100)
    ax[0].set_ylabel("Mean share across 254 cities (%)")
    ax[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, handlelength=0.9, fontsize=5.5, columnspacing=0.8)
    tag(ax[0], "a", x=-0.35)
    t = cw[cw.tree_area >= 0.01].copy(); t["KG"] = c.KG.reindex(t.index)
    for k in "ABCDE":
        d = t[t.KG == k]
        if len(d): ax[1].scatter(d.tree_P_imerg, d.cw_uncapped, s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    ax[1].axhline(1, color="#555555", lw=0.6, ls="--"); ax[1].set_xscale("log"); ax[1].set_yscale("log")
    ax[1].set_xlabel("Precipitation at tree pixels (mm yr$^{-1}$)")
    ax[1].set_ylabel("Tree share of positive NEP /\ntree share of uncapped ET")
    ax[1].legend(loc="lower left", handletextpad=0.1, markerscale=1.5, fontsize=5.5); tag(ax[1], "b", x=-0.3)
    for k in "ABCDE":
        d = t[t.KG == k]
        if len(d): ax[2].scatter(d.tree_P_imerg, d.tree_ET_c, s=6, color=KGC[k], lw=0.2, edgecolor="white")
    dry = t[t.tree_P_imerg < 500].sort_values("tree_ET_c")
    ax[2].scatter(dry.tree_P_era5, dry.tree_ET_c, s=8, facecolor="none", edgecolor="#444444", lw=0.4, label="ERA5-Land P")
    for n, r in dry.iterrows():
        ax[2].plot([r.tree_P_imerg, r.tree_P_era5], [r.tree_ET_c, r.tree_ET_c], color="#999999", lw=0.3)
    lim = [30, 5000]; ax[2].plot(lim, lim, color="#555555", lw=0.6, ls="--"); ax[2].axvline(500, color="#555555", lw=0.6, ls=":")
    ax[2].set_xscale("log"); ax[2].set_yscale("log"); ax[2].set_xlim(lim); ax[2].set_ylim(300, 2200)
    ys = np.geomspace(330, 1900, len(dry))
    for (n, r), yl in zip(dry.iterrows(), ys):
        ax[2].annotate(nm[n], (r.tree_P_imerg, r.tree_ET_c), xytext=(33, yl), fontsize=5, color="#444444", va="center",
                       arrowprops=dict(arrowstyle="-", lw=0.3, color="#999999"))
    ax[2].legend(loc="lower right", fontsize=5.5, handletextpad=0.2)
    from matplotlib.ticker import FixedLocator, ScalarFormatter, NullFormatter
    for a_ in ax[1:]:
        a_.xaxis.set_major_locator(FixedLocator([30, 100, 300, 1000, 3000])); a_.xaxis.set_major_formatter(ScalarFormatter())
        a_.xaxis.set_minor_formatter(NullFormatter()); a_.yaxis.set_minor_formatter(NullFormatter())
    ax[1].yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 4, 8])); ax[1].yaxis.set_major_formatter(ScalarFormatter())
    ax[2].yaxis.set_major_locator(FixedLocator([300, 500, 1000, 2000])); ax[2].yaxis.set_major_formatter(ScalarFormatter())
    ax[2].set_xlabel("Precipitation at tree pixels (mm yr$^{-1}$)"); ax[2].set_ylabel("Tree ET$_c$ (mm yr$^{-1}$)"); tag(ax[2], "c", x=-0.3)
    save(fig, "fig3_carbon_water.png")


def fig4():
    tr = pd.read_csv(V + "v7_transition.csv")
    same = tr[tr["from"] == tr["to"]].set_index(["city_id", "from"]); ref = (same.dNEP_sum / same.n_valid).rename("ref")
    tc = tr[tr["from"] != tr["to"]].join(ref, on=["city_id", "from"]); tc["adj_sum"] = tc.dNEP_sum - tc.n_valid * tc.ref
    VEGC = ["trees", "grass", "crops", "shrub", "flooded"]; NAT = ["trees", "grass", "shrub"]
    def path(f, to):
        if to == "built" and f in VEGC: return "Vegetation\nto built"
        if to == "built" and f != "built": return "Bare or water\nto built"
        if to in NAT and f in ["built", "bare", "water", "crops", "snow", "flooded"]: return "Greening"
        if f in VEGC and to == "bare": return "Clearing"
        if f in NAT and to == "crops": return "Agricultural\nexpansion"
        return None
    tc["path"] = [path(f, t) for f, t in zip(tc["from"], tc["to"])]
    pa = tc.dropna(subset=["path"])
    cv = pa.groupby(["path", "city_id"])[["adj_sum", "n_valid"]].sum(); cv = cv[cv.n_valid >= 50]
    pc = cv.adj_sum / cv.n_valid
    fig, ax = plt.subplots(1, 2, figsize=(W * 0.9, 70 * MM), gridspec_kw=dict(width_ratios=[1.2, 1], wspace=0.45))
    order = ["Vegetation\nto built", "Bare or water\nto built", "Clearing", "Agricultural\nexpansion", "Greening"]
    rng = np.random.default_rng(0)
    for i, o in enumerate(order):
        d = pc.loc[o].values; e = pa[pa.path == o]; m = e.adj_sum.sum() / e.n_valid.sum()
        col = DIV(0.15) if m < 0 else DIV(0.85)
        ax[0].scatter(d, i + rng.uniform(-0.22, 0.22, len(d)), s=3, color=col, lw=0, alpha=0.7)
        ax[0].plot([m, m], [i - 0.32, i + 0.32], color="black", lw=1.6)
        frac = (d < 0).mean() if m < 0 else (d > 0).mean()
        ax[0].text(395, i, f"{m:+.0f}".replace("-", "−") + f"\n{100 * frac:.0f}% {'<' if m < 0 else '>'} 0", ha="right", va="center", fontsize=5.5)
    ax[0].set_yticks(range(len(order))); ax[0].set_yticklabels([f"{o}\n(n={pc.loc[o].size})" for o in order])
    ax[0].axvline(0, color="#555555", lw=0.5); ax[0].set_xlim(-400, 400); ax[0].invert_yaxis()
    ax[0].set_xlabel("Adjusted $\\Delta$NEP (g C m$^{-2}$ yr$^{-1}$)"); tag(ax[0], "a", x=-0.4)
    z = pd.read_csv(A + "results_zone.csv").set_index("city_id"); z["KG"] = c.KG
    for k in "ABCDE":
        d = z[z.KG == k]
        ax[1].scatter(d.NEP_c_gCm2_centre, d.NEP_c_gCm2_periph, s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    lim = [-450, 900]; ax[1].plot(lim, lim, color="#555555", lw=0.6, ls="--"); ax[1].set_xlim(lim); ax[1].set_ylim(lim)
    ax[1].axhline(0, color="#BBBBBB", lw=0.4); ax[1].axvline(0, color="#BBBBBB", lw=0.4)
    nhi = (z.NEP_c_gCm2_periph > z.NEP_c_gCm2_centre).sum()
    ax[1].text(0.03, 0.97, f"periphery > centre\nin {nhi}/{len(z)} cities", transform=ax[1].transAxes, va="top", fontsize=6)
    ax[1].set_xlabel("Centre NEP (g C m$^{-2}$ yr$^{-1}$)"); ax[1].set_ylabel("Periphery NEP (g C m$^{-2}$ yr$^{-1}$)")
    ax[1].legend(loc="lower right", handletextpad=0.1, markerscale=1.5); tag(ax[1], "b", x=-0.3)
    save(fig, "fig4_transitions_zones.png")


def fig5():
    tm = pd.read_csv(A + "tower_monthly.csv"); tm = tm[tm.radius == 500]
    fig, ax = plt.subplots(1, 3, figsize=(W, 62 * MM), gridspec_kw=dict(wspace=0.42, width_ratios=[1, 1, 1.15]))
    GC = {"vegetated": "#009E73", "urban": "#D55E00"}
    for i, (ov, mv, lab, unit, lim) in enumerate([("NEE", "NEE_c_mod", "NEE", "g C m$^{-2}$ d$^{-1}$", (-12, 20)),
                                                  ("ET", "ET_mod", "ET", "mm d$^{-1}$", (-0.5, 7))]):
        for gname in ["urban", "vegetated"]:
            d = tm[(tm.group == gname)].dropna(subset=[ov, mv])
            r = np.corrcoef(d[ov], d[mv])[0, 1] if len(d) > 2 else np.nan
            ax[i].scatter(d[ov], d[mv], s=4, color=GC[gname], lw=0, alpha=0.6, label=f"{gname} ({d.site.nunique()} sites, r = {r:.2f})")
        ax[i].plot(lim, lim, color="#555555", lw=0.6); ax[i].set_xlim(lim); ax[i].set_ylim(lim)
        ax[i].set_xlabel(f"Observed {lab} ({unit})"); ax[i].set_ylabel(f"Modelled {lab} ({unit})")
        ax[i].legend(loc="upper left", markerscale=2, fontsize=5.5); tag(ax[i], "ab"[i], x=-0.22)
    rows = []
    for (ov, mv, lab) in [("NEE", "NEE_c_mod", "NEE"), ("ET", "ET_mod", "ET")]:
        d = tm.dropna(subset=[ov, mv]); st = d.groupby(["site", "group"]).agg(n=(ov, "size"), o=(ov, "mean"), p=(mv, "mean")).reset_index()
        st = st[st.n >= 6]; st["bias"] = st.p - st.o; st["var"] = lab; rows.append(st)
    st = pd.concat(rows); st = st[~((st["var"] == "NEE") & (st.group == "urban"))]
    st = st.sort_values(["var", "group", "bias"]); y = np.arange(len(st))
    ax[2].barh(y, st.bias, color=[GC[g] for g in st.group], height=0.7)
    ax[2].set_yticks(y); ax[2].set_yticklabels([f"{r.site} {r['var']} ({r.n})" for _, r in st.iterrows()], fontsize=4.5)
    ax[2].axvline(0, color="black", lw=0.5); ax[2].set_xlabel("Site-mean bias (model − observed)\nNEE g C m$^{-2}$ d$^{-1}$; ET mm d$^{-1}$")
    tag(ax[2], "c", x=-0.55)
    save(fig, "fig5_towers.png")


def ed2():
    fig, ax = plt.subplots(1, 3, figsize=(W, 62 * MM), gridspec_kw=dict(wspace=0.42, width_ratios=[1.2, 1.2, 1]))
    LV = ["NEP_ml", "NEP_com", "NEP_c", "NEP_med"]
    labs = ["None", "Common", "IQR\n(main)", "Median"]; cols = ["#BBBBBB", "#E69F00", "#0072B2", "#56B4E9"]
    data = [lev[f"{v}_gCm2"].values for v in LV]
    boxes(ax[0], [f"{l}\n{lev[f'{v}_TgC'].sum():.1f}" for l, v in zip(labs, LV)], data, cols)
    ax[0].axhline(0, color="black", lw=0.5); ax[0].set_ylabel("City NEP (g C m$^{-2}$ yr$^{-1}$)")
    ax[0].set_xlabel("Level constraint (total, Tg C yr$^{-1}$)"); tag(ax[0], "a")
    data = [lev[f"ratio_{v}"].values for v in LV]
    boxes(ax[1], labs, data, cols); ax[1].axhline(1, color="black", lw=0.5); ax[1].set_yscale("log")
    ax[1].set_ylabel("Tree contribution ratio"); ax[1].set_xlabel("Level constraint"); tag(ax[1], "b")
    f = Path(V + "v7_noLC_city.csv")
    if f.exists():
        j = pd.read_csv(f).set_index("city_id"); j["KG"] = c.KG.reindex(j.index)
        for k in "ABCD":
            d = j[j.KG == k]
            ax[2].scatter(d.ratio_NEP_c_LC, d.ratio_NEP_c_noLC, s=7, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
        lim = [0.5, 20]; ax[2].plot(lim, lim, color="#555555", lw=0.6, ls="--"); ax[2].axhline(1, color="#BBBBBB", lw=0.4)
        ax[2].set_xscale("log"); ax[2].set_yscale("log"); ax[2].set_xlim(lim); ax[2].set_ylim(0.3, 20)
        ax[2].set_xlabel("Tree ratio, models with land cover"); ax[2].set_ylabel("Tree ratio, land-cover-free models")
        ax[2].legend(loc="upper left", fontsize=5.5, handletextpad=0.1, markerscale=1.5)
    tag(ax[2], "c", x=-0.3)
    save(fig, "ed2_constraint_landcover.png")


if __name__ == "__main__":
    import sys
    todo = sys.argv[1:] or ["fig1", "fig2", "fig3", "fig4", "fig5", "ed1", "ed2", "ed4", "ed5", "ed6"]
    for fn in todo:
        (globals()[fn] if fn in globals() else getattr(f6, fn))()
