import numpy as np, pandas as pd
from scipy import stats
A = "D:/publications/urban_sust/data/v4/analysis/"
p = pd.read_csv(A + "city_class_period.csv"); a = p[p.period == "all"].copy()
c = pd.read_csv(A + "results_city.csv").set_index("city_id")
print(c.columns.tolist())
tot = a.groupby("city_id").agg(km2=("km2", "sum"), pos=("NEP_c_pos_GgC", "sum"), et=("ET_c_tot_GgC", "sum"))
a = a.join(tot, on="city_id", rsuffix="_city")
a["S"] = a.km2 / a.km2_city; a["C"] = a.NEP_c_pos_GgC / a.pos; a["E"] = a.ET_c_tot_GgC / a.et
q = a[a.S >= 0.01].copy(); q["ratio"] = q.C / q.S; q["cw"] = q.C / q.E
print("\n== contribution ratio C/S by class (cities with class >=1%)")
print(q.groupby("cls").apply(lambda d: pd.Series({"n": len(d), "gt1": (d.ratio > 1).sum(), "median": d.ratio.median(),
      "cw_gt1": (d.cw > 1).sum(), "cw_median": d.cw.median()}), include_groups=False).round(2))
print("\n== mean shares across 254 cities (S, E, C) by class")
print(a.groupby("cls")[["S", "E", "C"]].sum().div(254).round(3))
# carbon gained per kg water: 365? annual NEP g/m2/yr and ET mm/yr -> pos NEP GgC / ET (1e6 m3 = 1e9 kg)
g = a.groupby("cls")[["NEP_c_pos_GgC", "ET_c_tot_GgC"]].sum()
print("\n== g C per kg H2O (pooled): ", (g.NEP_c_pos_GgC * 1e9 / (g.ET_c_tot_GgC * 1e9 * 1e3 / 1e3)).round(3).to_dict())
# per-city median for trees and built
for k in ["trees", "grass", "built"]:
    d = q[q.cls == k]
    print(k, "median gC/kgH2O", round((d.NEP_c_pos_GgC / d.ET_c_tot_GgC).median(), 3))
# regions of tree ratio
s = pd.read_csv(A + "results_socio_city.csv", index_col=0)
t = q[q.cls == "trees"].set_index("city_id")
t["region"] = s.region
print("\n== tree ratio by region (trees>=1%)"); print(t.groupby("region").ratio.agg(["size", "median"]).round(2))
# transitions with explicit pathway definitions
tr = pd.read_csv(A + "city_transition.csv")
w = lambda d, v: (d[v + "_mean"] * d[v + "_n"]).sum() / d[v + "_n"].sum()
same = tr[tr["from"] == tr["to"]].groupby(["city_id", "from"]).apply(lambda d: w(d, "NEP_c"), include_groups=False).rename("ref")
tc = tr[tr["from"] != tr["to"]].join(same, on=["city_id", "from"]); tc["adj"] = tc.NEP_c_mean - tc.ref
NAT = ["trees", "grass", "shrub"]
def path(f, to):
    if to == "built" and f != "built": return "urbanisation"
    if to in NAT and f in ["built", "bare", "water", "crops", "snow", "flooded"]: return "greening"
    if f in NAT + ["crops", "flooded"] and to == "bare": return "clearing (veg->bare)"
    if f in NAT and to == "crops": return "agricultural expansion"
    if f == "crops" and to in NAT: return "agricultural abandonment"
    if to in ["water", "flooded"] or f in ["water", "flooded"]: return "inundation/water change"
    return "other"
tc["path"] = [path(f, to) for f, to in zip(tc["from"], tc["to"])]
tc = tc[tc.NEP_c_n >= 50]
def summ(d):
    pc = d.groupby("city_id").apply(lambda e: (e.adj * e.NEP_c_n).sum() / e.NEP_c_n.sum(), include_groups=False)
    raw = d.groupby("city_id").apply(lambda e: (e.NEP_c_mean * e.NEP_c_n).sum() / e.NEP_c_n.sum(), include_groups=False)
    return pd.Series({"km2": d.km2.sum(), "n_city": pc.size, "adj_mean": (d.adj * d.NEP_c_n).sum() / d.NEP_c_n.sum(),
                      "adj_city_median": pc.median(), "share_pos": (pc > 0).mean(), "raw_mean": (d.NEP_c_mean * d.NEP_c_n).sum() / d.NEP_c_n.sum()})
print("\n== pathways (adjusted dNEP_c, g C m-2 yr-1)"); print(tc.groupby("path").apply(summ, include_groups=False).round(2))
# whole-city dNEP p2-p1
cy = pd.read_csv(A + "city_class_year.csv")
yy = cy.groupby(["city_id", "year"]).apply(lambda d: d.NEP_c_tot_GgC.sum() * 1e9 / (d.km2.sum() * 1e6), include_groups=False).unstack()
dn = yy[[2021, 2022, 2023, 2024, 2025]].mean(1) - yy[[2016, 2017, 2018, 2019, 2020]].mean(1)
print("\nwhole-city dNEP_c p2-p1: median %.1f IQR %.1f..%.1f, positive %d/254" % (dn.median(), dn.quantile(.25), dn.quantile(.75), (dn > 0).sum()))
# changed area fraction
ch = tr[tr["from"] != tr["to"]].groupby("city_id").km2.sum() / tr.groupby("city_id").km2.sum()
print("changed area share median %.1f%%" % (100 * ch.median()))
print("\ncity area km2 total %.0f, median %.0f, range %.0f-%.0f" % (c.km2.sum() if 'km2' in c else np.nan, c.km2.median() if 'km2' in c else np.nan, c.km2.min() if 'km2' in c else np.nan, c.km2.max() if 'km2' in c else np.nan))
ss = s
print("cities by KG:", c.KG.value_counts().to_dict(), " regions:", ss.region.value_counts().to_dict())
print("net source NEP_c cities", (c.NEP_c_gCm2 < 0).sum(), c[c.NEP_c_gCm2 < 0].KG.value_counts().to_dict())
print("green frac median", round(100 * ss.green_frac.median(), 1), "tree frac median", round(100 * ss.tree_frac.median(), 1))
print("pop total 2025 M", round(ss.pop_2025.sum() / 1e6), "ghsl", round(ss.ghsl_pop_2025.sum() / 1e6))
