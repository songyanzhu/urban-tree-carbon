"""v6 figures (main 1-4, Extended Data 1-6) from the v4 analysis tables.
Writes PNG (300 dpi) to manuscript_git/Figures/v6/. No downloads (cartopy uses cached Natural Earth physical layers)."""
import os, numpy as np, pandas as pd, geopandas as gpd
import matplotlib as mpl; mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import TwoSlopeNorm
import cartopy.crs as ccrs, cartopy.feature as cf

D = "D:/publications/urban_sust/data/v4/"; A = D + "analysis/"
OUT = "D:/publications/urban_sust/manuscript_git/Figures/v6/"; os.makedirs(OUT, exist_ok=True)
mpl.rcParams.update({"font.family": "Arial", "font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7,
                     "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.5, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 300})
MM = 1 / 25.4; W = 180 * MM
KGC = {"A": "#009E73", "B": "#E69F00", "C": "#0072B2", "D": "#CC79A7", "E": "#999999"}          # Okabe-Ito, fixed order
KGN = {"A": "Tropical", "B": "Arid", "C": "Temperate", "D": "Continental", "E": "Polar/highland"}
CLC = {"trees": "#1B7837", "grass": "#A6D96A", "crops": "#F4C542", "shrub": "#8C6D31", "flooded": "#5AAE61",
       "built": "#8C8C8C", "bare": "#D9C08A", "water": "#4393C3", "snow": "#D0E1F2"}
VEG = ["trees", "grass", "shrub", "crops"]; ORDER = ["trees", "grass", "shrub", "crops", "built", "bare"]
DIV = plt.get_cmap("RdBu")  # red = source (negative NEP), blue = sink


def tag(ax, s, x=-0.14, y=1.04):
    ax.text(x, y, s, transform=ax.transAxes, fontweight="bold", fontsize=8, va="bottom", ha="left")


def save(fig, name):
    fig.savefig(OUT + name, bbox_inches="tight", facecolor="white"); plt.close(fig); print("wrote", name)


# ---------------- data ----------------
c = pd.read_csv(A + "results_city.csv").set_index("city_id")
g = gpd.read_file(D + "cities_254.gpkg"); g = g.set_index("city_id")
cen = g.to_crs("+proj=eqearth").centroid.to_crs(4326)
c["lon"], c["lat"] = cen.x.reindex(c.index), cen.y.reindex(c.index)
s = pd.read_csv(A + "results_socio_city.csv").set_index("city_id")
c["pop"] = s.ghsl_pop_2025
p = pd.read_csv(A + "city_class_period.csv"); a = p[p.period == "all"].copy()
tot = a.groupby("city_id").agg(km2c=("km2", "sum"), posc=("NEP_c_pos_GgC", "sum"), etc=("ET_c_tot_GgC", "sum"),
                               posml=("NEP_ml_pos_GgC", "sum"), posmed=("NEP_med_pos_GgC", "sum"))
a = a.join(tot, on="city_id")
a["S"] = a.km2 / a.km2c; a["C"] = a.NEP_c_pos_GgC / a.posc; a["E"] = a.ET_c_tot_GgC / a.etc
a["C_ml"] = a.NEP_ml_pos_GgC / a.posml; a["C_med"] = a.NEP_med_pos_GgC / a.posmed
q = a[a.S >= 0.01].copy(); q["ratio"] = q.C / q.S; q["cw"] = q.C / q.E
q["gC_kgW"] = q.NEP_c_pos_GgC / q.ET_c_tot_GgC
P = c.P_imerg


def boxes(ax, groups, data, colors, widths=0.6, pts=True, vert=True):
    bp = ax.boxplot(data, positions=range(len(groups)), widths=widths, patch_artist=True, showfliers=False,
                    medianprops=dict(color="black", lw=1), whiskerprops=dict(lw=0.6), capprops=dict(lw=0.6),
                    boxprops=dict(lw=0.6), orientation="vertical" if vert else "horizontal")
    for b, col in zip(bp["boxes"], colors): b.set_facecolor(col); b.set_alpha(0.55)
    if pts:
        rng = np.random.default_rng(0)
        for i, (d, col) in enumerate(zip(data, colors)):
            j = i + rng.uniform(-0.18, 0.18, len(d))
            (ax.scatter(j, d, s=2.5, color=col, lw=0, alpha=0.8, zorder=3) if vert
             else ax.scatter(d, j, s=2.5, color=col, lw=0, alpha=0.8, zorder=3))
    (ax.set_xticks if vert else ax.set_yticks)(range(len(groups)))
    (ax.set_xticklabels if vert else ax.set_yticklabels)(groups)


def basemap(ax):
    ax.set_global(); ax.set_extent([-180, 180, -50, 72], ccrs.PlateCarree())
    ax.add_feature(cf.LAND.with_scale("110m"), facecolor="#EFEFEF", edgecolor="none")
    ax.add_feature(cf.COASTLINE.with_scale("110m"), lw=0.3, edgecolor="#9A9A9A")
    ax.spines["geo"].set_linewidth(0.4); ax.spines["geo"].set_edgecolor("#9A9A9A")


def sizes(v, lo=4, hi=60):
    v = np.sqrt(np.asarray(v, float)); return lo + (hi - lo) * (v - v.min()) / (v.max() - v.min())


# ---------------- Fig 1: city NEP ----------------
REGC = {"Asia": "#0072B2", "Americas": "#D55E00", "Africa": "#E69F00", "Europe": "#009E73",
        "Middle East": "#CC79A7", "Oceania": "#56B4E9"}
c["region"] = s.region; c["green"] = 100 * s.green_frac; c["treeg"] = s.tree_frac / s.green_frac


def fig1():
    fig = plt.figure(figsize=(W, 135 * MM))
    ax = fig.add_axes([0.0, 0.43, 1.0, 0.57], projection=ccrs.EqualEarth()); basemap(ax)
    norm = TwoSlopeNorm(0, -300, 600)
    o = c.sort_values("km2", ascending=False); src = (o.NEP_c_gCm2 < 0).values
    sc = ax.scatter(o.lon, o.lat, c=o.NEP_c_gCm2.clip(-300, 600), cmap=DIV, norm=norm, s=sizes(o.km2),
                    edgecolor=np.where(src, "black", "#777777"), lw=np.where(src, 0.7, 0.2),
                    transform=ccrs.PlateCarree(), zorder=5)
    cax = fig.add_axes([0.30, 0.405, 0.40, 0.012])
    cb = fig.colorbar(sc, cax=cax, orientation="horizontal", extend="both", ticks=[-300, -150, 0, 200, 400, 600])
    cb.set_label("NEP (g C m$^{-2}$ yr$^{-1}$; positive = biogenic sink)", labelpad=1); cb.outline.set_linewidth(0.4)
    for v, lab in [(500, "500"), (2000, "2,000"), (6000, "6,000 km$^2$")]:
        ax.scatter([], [], s=sizes(np.r_[c.km2.values, v])[-1], facecolor="white", edgecolor="#777777", lw=0.3, label=lab)
    ax.scatter([], [], s=20, facecolor=DIV(0.25), edgecolor="black", lw=0.7, label="net source")
    ax.legend(loc="lower left", title="City area", title_fontsize=6.5, bbox_to_anchor=(0.0, 0.02), handletextpad=0.2)
    tag(ax, "a", x=0.0, y=0.97)
    b = fig.add_axes([0.07, 0.05, 0.40, 0.27]); ks = list("ABCD")
    data = [c.loc[c.KG == k, "NEP_c_gCm2"].values for k in ks]
    boxes(b, [f"{KGN[k]}\n(n={len(d)})" for k, d in zip(ks, data)], data, [KGC[k] for k in ks])
    b.axhline(0, color="black", lw=0.5); b.set_ylabel("City NEP (g C m$^{-2}$ yr$^{-1}$)"); tag(b, "b")
    cc = fig.add_axes([0.58, 0.05, 0.40, 0.27])
    for k in ks:
        d = c[c.KG == k]; cc.scatter(d.green, d.NEP_c_gCm2, s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    from scipy.stats import spearmanr
    rho = spearmanr(c.green, c.NEP_c_gCm2).statistic
    cc.text(0.97, 0.04, f"Spearman $\\rho$ = {rho:.2f}", transform=cc.transAxes, ha="right", fontsize=6)
    cc.axhline(0, color="black", lw=0.5)
    cc.set_xlabel("Green-space fraction (% of mapped area)"); cc.set_ylabel("City NEP (g C m$^{-2}$ yr$^{-1}$)")
    cc.legend(loc="upper left", handletextpad=0.1, markerscale=1.5); tag(cc, "c")
    save(fig, "fig1_city_nep.png")


# ---------------- Fig 2: trees and other classes ----------------
def fig2():
    fig, ax = plt.subplots(1, 3, figsize=(W, 62 * MM), gridspec_kw=dict(width_ratios=[1, 1.1, 1], wspace=0.45))
    t = q[q.cls == "trees"].copy(); t["region"] = s.region.reindex(t.city_id).values
    x = np.array([0.5, 100])
    for m, ls in [(1, "--"), (2, ":"), (4, ":")]:
        ax[0].plot(x, np.minimum(m * x, 100), color="#555555", lw=0.6, ls=ls, zorder=1)
    for r, col in REGC.items():
        d = t[t.region == r]; ax[0].scatter(100 * d.S, 100 * d.C, s=6, color=col, lw=0.2, edgecolor="white", label=r, zorder=3)
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].set_xlim(0.5, 100); ax[0].set_ylim(0.5, 100)
    ax[0].set_xlabel("Tree share of mapped area (%)"); ax[0].set_ylabel("Tree share of positive NEP (%)")
    ax[0].legend(loc="lower right", handletextpad=0.1, markerscale=1.5, fontsize=5.5); tag(ax[0], "a", x=-0.22)
    ks = [k for k in ORDER if k in q.cls.unique()]
    data = [q.loc[q.cls == k, "ratio"].values for k in ks]
    boxes(ax[1], ks, data, [CLC[k] for k in ks])
    ax[1].axhline(1, color="black", lw=0.5); ax[1].set_yscale("log"); ax[1].set_ylim(1e-3, 40)
    for i, d in enumerate(data):
        ax[1].text(i, 15, f"{(d > 1).sum()}/\n{len(d)}", ha="center", fontsize=5, linespacing=1.0)
    ax[1].set_ylabel("Contribution ratio\n(share of positive NEP / share of area)"); tag(ax[1], "b", x=-0.25)
    import statsmodels.api as sm
    fit = sm.OLS(c.NEP_c_gCm2, sm.add_constant(c.green)).fit(); res = fit.resid
    for k in "ABCD":
        m = c.KG == k
        ax[2].scatter(100 * c.treeg[m], res[m], s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    f2 = sm.OLS(res, sm.add_constant(100 * c.treeg)).fit(cov_type="HC3"); xx = np.array([0, 100])
    ax[2].plot(xx, f2.params.iloc[0] + f2.params.iloc[1] * xx, color="black", lw=0.8)
    ax[2].axhline(0, color="#BBBBBB", lw=0.4)
    ax[2].set_xlabel("Tree share of green space (%)"); ax[2].set_ylabel("NEP beyond green-space fit\n(g C m$^{-2}$ yr$^{-1}$)")
    ax[2].legend(loc="upper left", handletextpad=0.1, markerscale=1.5, fontsize=5.5); tag(ax[2], "c", x=-0.3)
    save(fig, "fig2_tree_contribution.png")


# ---------------- Fig 3: carbon-water ----------------
DRY = ["Alexandria", "Denver", "Kabul", "Karachi", "Multan", "Rabat", "Tehran", "Tel Aviv", "Ürümqi"]


def fig3():
    fig, ax = plt.subplots(1, 3, figsize=(W, 62 * MM), gridspec_kw=dict(wspace=0.45, width_ratios=[0.9, 1, 1]))
    sh = a.groupby("cls")[["S", "E", "C"]].sum().div(a.city_id.nunique()) * 100
    sh = sh.reindex([k for k in ["trees", "grass", "shrub", "crops", "flooded", "built", "bare", "water", "snow"] if k in sh.index])
    for j, col in enumerate(["S", "E", "C"]):
        bot = 0
        for k, v in sh[col].items():
            ax[0].bar(j, v, bottom=bot, color=CLC[k], width=0.65, edgecolor="white", lw=0.8, label=k if j == 0 else None)
            if v > 6: ax[0].text(j, bot + v / 2, f"{v:.0f}", ha="center", va="center", fontsize=6,
                                 color="white" if k in ["trees", "built", "shrub", "water"] else "black")
            bot += v
    ax[0].set_xticks([0, 1, 2]); ax[0].set_xticklabels(["Area", "ET", "Positive\nNEP"]); ax[0].set_ylim(0, 100)
    ax[0].set_ylabel("Mean share across 254 cities (%)")
    ax[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, handlelength=0.9, fontsize=5.5, columnspacing=0.8)
    tag(ax[0], "a", x=-0.35)
    t = q[q.cls == "trees"].set_index("city_id"); t["P"] = P.reindex(t.index); t["KG"] = c.KG.reindex(t.index)
    for k in "ABCD":
        d = t[t.KG == k]; ax[1].scatter(d.P, d.cw, s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    ax[1].axhline(1, color="#555555", lw=0.6, ls="--"); ax[1].set_xscale("log"); ax[1].set_yscale("log")
    ax[1].set_xlabel("Annual precipitation (mm yr$^{-1}$)"); ax[1].set_ylabel("Tree carbon/water ratio\n(share of positive NEP / share of ET)")
    ax[1].legend(loc="lower left", handletextpad=0.1, markerscale=1.5, fontsize=5.5); tag(ax[1], "b", x=-0.3)
    for k in "ABCD":
        d = t[t.KG == k]; ax[2].scatter(d.P, d.ET_c_mean, s=6, color=KGC[k], lw=0.2, edgecolor="white")
    lim = [60, 5000]; ax[2].plot(lim, lim, color="#555555", lw=0.6, ls="--"); ax[2].axvline(500, color="#555555", lw=0.6, ls=":")
    ax[2].set_xscale("log"); ax[2].set_yscale("log"); ax[2].set_xlim(lim); ax[2].set_ylim(300, 2200)
    nm = pd.read_csv(D + "cities_254.csv", index_col="city_id").GC_UCN_MAI_2025
    dry = t[t.P < 500].sort_values("ET_c_mean")
    ys = np.geomspace(330, 1900, len(dry))
    for (n, r), yl in zip(dry.iterrows(), ys):
        ax[2].annotate(nm[n], (r.P, r.ET_c_mean), xytext=(63, yl), fontsize=5, color="#444444", va="center",
                       arrowprops=dict(arrowstyle="-", lw=0.3, color="#999999"))
    from matplotlib.ticker import FixedLocator, ScalarFormatter, NullFormatter
    for a_ in ax[1:]:
        a_.xaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000])); a_.xaxis.set_major_formatter(ScalarFormatter())
        a_.xaxis.set_minor_formatter(NullFormatter()); a_.yaxis.set_minor_formatter(NullFormatter())
    ax[1].yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 4, 8])); ax[1].yaxis.set_major_formatter(ScalarFormatter())
    ax[2].yaxis.set_major_locator(FixedLocator([300, 500, 1000, 2000])); ax[2].yaxis.set_major_formatter(ScalarFormatter())
    ax[2].set_xlabel("Annual precipitation (mm yr$^{-1}$)"); ax[2].set_ylabel("Tree ET (mm yr$^{-1}$)"); tag(ax[2], "c", x=-0.3)
    save(fig, "fig3_carbon_water.png")


# ---------------- Fig 4: transitions and centre/periphery ----------------
def transitions():
    tr = pd.read_csv(A + "city_transition.csv")
    w = lambda d: (d.NEP_c_mean * d.NEP_c_n).sum() / max(d.NEP_c_n.sum(), 1)
    same = tr[tr["from"] == tr["to"]].groupby(["city_id", "from"]).apply(w, include_groups=False).rename("ref")
    tc = tr[tr["from"] != tr["to"]].join(same, on=["city_id", "from"]); tc["adj"] = tc.NEP_c_mean - tc.ref
    NAT = ["trees", "grass", "shrub"]

    def path(f, to):
        if to == "built" and f != "built": return "Urbanisation"
        if to in NAT and f in ["built", "bare", "water", "crops", "snow", "flooded"]: return "Greening"
        if f in NAT + ["crops", "flooded"] and to == "bare": return "Clearing"
        if f in NAT and to == "crops": return "Agricultural\nexpansion"
        return None
    tc["path"] = [path(f, t) for f, t in zip(tc["from"], tc["to"])]
    return tc[tc.NEP_c_n >= 50]


def fig4():
    tc = transitions()
    fig, ax = plt.subplots(1, 2, figsize=(W * 0.9, 66 * MM), gridspec_kw=dict(width_ratios=[1.2, 1], wspace=0.45))
    pa = tc.dropna(subset=["path"])
    pc = pa.groupby(["path", "city_id"]).apply(lambda e: (e.adj * e.NEP_c_n).sum() / e.NEP_c_n.sum(), include_groups=False)
    order = ["Urbanisation", "Clearing", "Agricultural\nexpansion", "Greening"]
    rng = np.random.default_rng(0)
    for i, o in enumerate(order):
        d = pc.loc[o].values; e = pa[pa.path == o]; m = (e.adj * e.NEP_c_n).sum() / e.NEP_c_n.sum()
        col = DIV(0.15) if m < 0 else DIV(0.85)
        ax[0].scatter(d, i + rng.uniform(-0.22, 0.22, len(d)), s=3, color=col, lw=0, alpha=0.7)
        ax[0].plot([m, m], [i - 0.32, i + 0.32], color="black", lw=1.6)
        frac = (d < 0).mean() if m < 0 else (d > 0).mean()
        ax[0].text(395, i, f"{m:+.0f}".replace("-", "−") + f"\n{100 * frac:.0f}% {'<' if m < 0 else '>'} 0", ha="right", va="center", fontsize=5.5)
    ax[0].set_yticks(range(len(order))); ax[0].set_yticklabels([f"{o}\n(n={pc.loc[o].size})" for o in order])
    ax[0].axvline(0, color="#555555", lw=0.5); ax[0].set_xlim(-400, 400); ax[0].invert_yaxis()
    ax[0].set_xlabel("Adjusted $\\Delta$NEP (g C m$^{-2}$ yr$^{-1}$)"); tag(ax[0], "a", x=-0.4)
    z = pd.read_csv(A + "results_zone.csv").set_index("city_id"); z["KG"] = c.KG
    for k in "ABCD":
        d = z[z.KG == k]
        ax[1].scatter(d.NEP_c_gCm2_centre, d.NEP_c_gCm2_periph, s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    lim = [-450, 900]; ax[1].plot(lim, lim, color="#555555", lw=0.6, ls="--"); ax[1].set_xlim(lim); ax[1].set_ylim(lim)
    ax[1].axhline(0, color="#BBBBBB", lw=0.4); ax[1].axvline(0, color="#BBBBBB", lw=0.4)
    nhi = (z.NEP_c_gCm2_periph > z.NEP_c_gCm2_centre).sum()
    ax[1].text(0.03, 0.97, f"periphery > centre\nin {nhi}/{len(z)} cities", transform=ax[1].transAxes, va="top", fontsize=6)
    ax[1].set_xlabel("Centre NEP (g C m$^{-2}$ yr$^{-1}$)"); ax[1].set_ylabel("Periphery NEP (g C m$^{-2}$ yr$^{-1}$)")
    ax[1].legend(loc="lower right", handletextpad=0.1, markerscale=1.5); tag(ax[1], "b", x=-0.3)
    save(fig, "fig4_transitions_zones.png")


# ---------------- ED1: locations ----------------
def ed1():
    fig = plt.figure(figsize=(W, 80 * MM))
    ax = fig.add_axes([0, 0, 1, 1], projection=ccrs.EqualEarth()); basemap(ax)
    o = c.sort_values("pop", ascending=False)
    for k in "ABCDE":
        d = o[o.KG == k]
        ax.scatter(d.lon, d.lat, s=sizes(o["pop"])[o.KG.values == k], color=KGC[k], edgecolor="#333333", lw=0.25,
                   alpha=0.9, transform=ccrs.PlateCarree(), zorder=5, label=f"{KGN[k]} ({len(d)})")
    l1 = ax.legend(loc="lower left", title="Köppen group", title_fontsize=6.5, markerscale=1, bbox_to_anchor=(0.0, 0.02))
    for h in l1.legend_handles: h.set_sizes([20])
    ax.add_artist(l1)
    hs = [ax.scatter([], [], s=sizes(np.r_[o["pop"].values, v])[-1], facecolor="white", edgecolor="#333333", lw=0.4)
          for v in [2e6, 10e6, 40e6]]
    ax.legend(hs, ["2 M", "10 M", "40 M"], loc="lower left", bbox_to_anchor=(0.16, 0.02), title="Population 2025", title_fontsize=6.5)
    save(fig, "ed1_city_locations.png")


# ---------------- ED2: towers ----------------
def ed2():
    tm = pd.read_csv(A + "tower_monthly.csv"); tm = tm[tm.radius == 500]
    mt = pd.read_csv(A + "tower_metrics.csv"); mt = mt[mt.radius == 500]
    fig, ax = plt.subplots(1, 2, figsize=(W * 0.75, 66 * MM), gridspec_kw=dict(wspace=0.35))
    GC = {"vegetated": "#009E73", "urban": "#D55E00"}
    for i, (ov, mv, lab, unit, lim) in enumerate([("NEE", "NEE_c_mod", "NEE", "g C m$^{-2}$ d$^{-1}$", (-12, 20)),
                                                  ("ET", "ET_mod", "ET", "mm d$^{-1}$", (-0.5, 7))]):
        for gname in ["urban", "vegetated"]:
            d = tm[(tm.group == gname)].dropna(subset=[ov, mv])
            m = mt[(mt.group == gname) & (mt["var"] == (mv.replace("_mod", "") if ov == "NEE" else ov))]
            r = np.corrcoef(d[ov], d[mv])[0, 1] if len(d) > 2 else np.nan
            ax[i].scatter(d[ov], d[mv], s=4, color=GC[gname], lw=0, alpha=0.6,
                          label=f"{gname} ({d.site.nunique()} sites, r = {r:.2f})")
        ax[i].plot(lim, lim, color="#555555", lw=0.6); ax[i].set_xlim(lim); ax[i].set_ylim(lim)
        ax[i].set_xlabel(f"Observed {lab} ({unit})"); ax[i].set_ylabel(f"Modelled {lab} ({unit})")
        ax[i].legend(loc="upper left", markerscale=2); tag(ax[i], "ab"[i], x=-0.2)
    save(fig, "ed2_towers.png")


# ---------------- ED3: constraint sensitivity ----------------
def ed3():
    fig, ax = plt.subplots(1, 2, figsize=(W, 62 * MM), gridspec_kw=dict(wspace=0.35))
    labs = ["Unconstrained", "IQR constraint\n(main)", "Median-ratio\nconstraint"]
    cols = ["#BBBBBB", "#0072B2", "#56B4E9"]
    data = [c.NEP_ml_gCm2.values, c.NEP_c_gCm2.values, c.NEP_med_gCm2.values]
    boxes(ax[0], [f"{l}\n{c[k].sum():.1f} Tg C yr$^{{-1}}$" for l, k in zip(labs, ["NEP_ml_TgC", "NEP_c_TgC", "NEP_med_TgC"])],
          data, cols)
    for i in range(254): ax[0].plot([0, 1, 2], [d[i] for d in data], color="#999999", lw=0.15, alpha=0.4, zorder=1)
    ax[0].axhline(0, color="black", lw=0.5); ax[0].set_ylabel("City NEP (g C m$^{-2}$ yr$^{-1}$)"); tag(ax[0], "a")
    t = q[q.cls == "trees"]
    data = [(t.C_ml / t.S).values, (t.C / t.S).values, (t.C_med / t.S).values]
    boxes(ax[1], labs, data, cols); ax[1].axhline(1, color="black", lw=0.5)
    ax[1].set_ylabel("Tree contribution ratio"); tag(ax[1], "b")
    save(fig, "ed3_constraint.png")


# ---------------- ED4: drivers ----------------
def ed4():
    wc = pd.read_csv(A + "driver_within_city.csv"); wc = wc[wc.target == "NEP_c"]
    feats = ["EVI", "LC", "LUE|LUE_th", "WUE|IWUE_th", "Rn", "T", "VPD", "P", "Patm"]
    names = {"LUE|LUE_th": "LUE", "WUE|IWUE_th": "WUE", "Patm": "P$_{atm}$", "P": "Precip.", "LC": "Land cover"}
    fig, ax = plt.subplots(1, 2, figsize=(W, 62 * MM), gridspec_kw=dict(wspace=0.4, width_ratios=[1.3, 1]))
    y = np.arange(len(feats)); hgt = 0.19
    sets = [("apparent", "xgb", "#0072B2", "Apparent LUE/WUE, XGBoost"), ("apparent", "ridge", "#56B4E9", "Apparent, ridge"),
            ("theoretical", "xgb", "#D55E00", "GPP-free LUE$_{th}$/IWUE$_{th}$, XGBoost"), ("theoretical", "ridge", "#F0A070", "GPP-free, ridge")]
    for j, (st, mdl, col, lab) in enumerate(sets):
        d = wc[wc.set == st][[f"{mdl}_{f}" for f in feats]].clip(lower=0)
        d = d.div(d.sum(1), axis=0).mean()
        ax[0].barh(y + (j - 1.5) * hgt, d.values, height=hgt, color=col, label=lab, edgecolor="white", lw=0.4)
    ax[0].set_yticks(y); ax[0].set_yticklabels([names.get(f, f) for f in feats]); ax[0].invert_yaxis()
    ax[0].set_xlabel("Mean normalised importance (254 within-city models)"); ax[0].legend(loc="lower right"); tag(ax[0], "a", x=-0.18)
    ac = pd.read_csv(A + "driver_across_city.csv"); ac = ac[ac.target == "NEP_c"].sort_values("xgb_imp", ascending=False)
    yy = np.arange(len(ac))
    ax[1].barh(yy - 0.18, ac.xgb_imp, height=0.36, color="#0072B2", label=f"XGBoost (CV R$^2$ = {ac.r2_xgb_cv.iloc[0]:.2f})")
    ax[1].barh(yy + 0.18, ac.ridge_imp, height=0.36, color="#56B4E9", label=f"Ridge (R$^2$ = {ac.r2_ridge.iloc[0]:.2f})")
    nm2 = {"tree": "Tree fraction", "built": "Built fraction", "lucc": "Land-cover change", "SM": "Soil moisture",
           "Patm": "P$_{atm}$", "P": "Precip.", "LUE_th": "LUE$_{th}$", "IWUE_th": "IWUE$_{th}$"}
    ax[1].set_yticks(yy); ax[1].set_yticklabels([nm2.get(x, x) for x in ac.feature]); ax[1].invert_yaxis()
    ax[1].set_xlabel("Importance (cross-city NEP model)"); ax[1].legend(loc="lower right"); tag(ax[1], "b", x=-0.25)
    save(fig, "ed4_drivers.png")


# ---------------- ED5: socio-economic ----------------
def ed5():
    fig, ax = plt.subplots(1, 3, figsize=(W, 60 * MM), gridspec_kw=dict(wspace=0.75, width_ratios=[1, 1, 1]))
    bins = np.linspace(-1, 1, 41)
    for col, lab, cl in [("rho_ntl_nep", "NTL–NEP", "#D55E00"), ("rho_popdens_nep", "Density–NEP", "#0072B2"),
                         ("rho_popdens_veg", "Density–veg.", "#009E73")]:
        ax[0].hist(s[col], bins=bins, histtype="step", color=cl, lw=1,
                   label=f"{lab} ({s[col].median():.2f})".replace("-", "\u2212"))
    ax[0].axvline(0, color="black", lw=0.5); ax[0].set_xlabel("Within-city Spearman $\\rho$"); ax[0].set_ylabel("Cities")
    ax[0].legend(loc="upper right", fontsize=5.5, title="median", title_fontsize=5.5); ax[0].set_xlim(-1, 0.6); ax[0].set_ylim(0, 75); tag(ax[0], "a", x=-0.25)
    regs = s.groupby("region").NEPc_kgC_cap.median().sort_values().index.tolist()
    data = [s.loc[s.region == r, "NEPc_kgC_cap"].values for r in regs]
    boxes(ax[1], [f"{r} ({len(d)})" for r, d in zip(regs, data)], data, ["#999999"] * len(regs), vert=False)
    ax[1].axvline(0, color="black", lw=0.5); ax[1].set_xscale("symlog", linthresh=10)
    ax[1].set_xlabel("Per-capita NEP (kg C person$^{-1}$ yr$^{-1}$)"); tag(ax[1], "b", x=-0.5)
    for k in "ABCD":
        d = s[s.KG == k]; ax[2].scatter(d.ntl_ratio, d.dveg_pp, s=6, color=KGC[k], lw=0.2, edgecolor="white", label=KGN[k])
    ax[2].set_xscale("log"); ax[2].axhline(0, color="black", lw=0.5)
    from matplotlib.ticker import FixedLocator, ScalarFormatter, NullFormatter
    ax[2].xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 4, 8])); ax[2].xaxis.set_major_formatter(ScalarFormatter())
    ax[2].xaxis.set_minor_formatter(NullFormatter())
    ax[2].set_xlabel("NTL radiance ratio, 2025/2016"); ax[2].set_ylabel("$\\Delta$ vegetation fraction (pp)")
    ax[2].legend(loc="lower left", handletextpad=0.1, markerscale=1.5); tag(ax[2], "c", x=-0.3)
    save(fig, "ed5_socioeconomic.png")


# ---------------- ED6: framework ----------------
def ed6():
    fig = plt.figure(figsize=(W, 72 * MM)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 47); ax.axis("off")

    def box(x, y, w, h, title, body, fc):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=fc, ec="#555555", lw=0.6))
        ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontweight="bold", fontsize=7)
        ax.text(x + w / 2, y + h - 4.6, body, ha="center", va="top", fontsize=6, linespacing=1.3)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", lw=0.8, color="#555555"))
    IN, MOD, CON, OUTc = "#E8F1FA", "#FFF4E0", "#EAF6EE", "#F3EAF5"
    box(1, 33, 30, 13, "Inputs (2016–2025)", "254 GHS-UCDB urban centres (≥2 M people)\nHLS 30-m EVI2, harmonised to MCD43C4\nDynamic World land cover\nERA5-Land, GLEAM, IMERG (0.05°)", IN)
    box(35, 33, 30, 13, "UFLUX models", "XGBoost trained on 598 EC sites\nGPP, Reco, NEE, ET (LE)\nmonthly, 30 m", MOD)
    box(69, 33, 30, 13, "Constraints", "NEP: net-to-gross production\nratio (ForC, towers) by class\nET: precipitation supply on\nnon-vegetated surfaces (IMERG)", CON)
    box(35, 17.5, 30, 10.5, "Evaluation", "20 independent urban and\nperi-urban EC towers\n(11 urban fabric, 9 vegetated)", IN)
    box(1, 1, 98, 10.5, "Analyses", "City NEP and totals  ·  land-cover contribution ratios  ·  carbon–water ratios  ·  land-cover transitions (2016–20 vs 2021–25)\n"
        "centre vs periphery  ·  population, night-time lights and GDP  ·  predictor importance (ridge, XGBoost)  ·  LC-free sensitivity", OUTc)
    arrow(31, 39.5, 35, 39.5); arrow(65, 39.5, 69, 39.5); arrow(50, 33, 50, 28.5); arrow(84, 33, 72, 12); arrow(50, 17.5, 50, 12)
    save(fig, "ed6_framework.png")


if __name__ == "__main__":
    import sys
    todo = sys.argv[1:] or ["fig1", "fig2", "fig3", "fig4", "ed1", "ed2", "ed3", "ed4", "ed5", "ed6"]
    for f in todo: globals()[f]()
