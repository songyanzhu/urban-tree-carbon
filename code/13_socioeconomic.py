"""v4 step 13: socio-economic analysis (population, night-time lights) for the 254 cities, 2016-2025.

Inputs on the VIIRS 15 arc-second grid (1/240 deg): ntl/<city>_ntl.tif (04d), pop/<city>_pop.tif (04e),
ntl_grid/<city>_grid.tif (13a); city tables city_year_ntl.csv, city_year_pop.csv, city_class_period.csv, results_city.csv;
national 2024 PPP GDP per capita (data/country_GDP_2024.xlsx, as v5).
Per city (pixels = NTL pixels whose centre is inside the UCDB polygon):
  per-capita NEP_c  = sum(NEP_c_all x area) / mean population   (kg C person-1 yr-1)       [recommended metric]
  v5-style popnorm  = median over populated pixels (pop >= 1) of NEP_c_all / pop_pixel   (t C km-2 yr-1 person-1)
  coupling r        = mean over pixels of Pearson r(dNTL, dNEP) of first differences 2016-2025 (v5 definition);
                      dNEP_c == dNEP_ml. Null: the same random permutation of the 9 dNTL years applied to every pixel
                      (keeps spatial structure), 500 permutations -> two-sided p
  city-level r      = Pearson r of city-mean annual dNTL vs dNEP (9 points)
  within-city rho   = Spearman across pixels of NTL (2016-2025 mean) vs NEP_c_all, pop density vs NEP_c_all, NTL vs veg fraction
  changes           = NTL 2025/2016, pop 2025/2016, veg fraction p2-p1, NEP p2-p1
Outputs: data/v4/analysis/results_socio_city.csv, results_socio_print.txt
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from scipy import stats

H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
D_V4 = Path(r"D:\publications\urban_sust\data\v4"); A = D_V4 / "analysis"
YEARS = list(range(2016, 2026))
G = ["trees", "grass", "crops", "shrub"]
N_PERM = 500
RNG = np.random.default_rng(42)
PERMS = np.array([RNG.permutation(9) for _ in range(N_PERM)])
REGION = {**dict.fromkeys(["Algeria", "Angola", "Benin", "Burkina Faso", "Cameroon", "Côte d'Ivoire",
                           "Democratic Republic of the Congo", "Egypt", "Ethiopia", "Ghana", "Guinea", "Kenya", "Liberia",
                           "Madagascar", "Mali", "Morocco", "Mozambique", "Nigeria", "Republic of the Congo", "Senegal",
                           "Sierra Leone", "Somalia", "South Africa", "Sudan", "Tanzania", "Togo", "Tunisia", "Uganda",
                           "Zambia", "Zimbabwe"], "Africa"),
          **dict.fromkeys(["Argentina", "Bolivia", "Brazil", "Canada", "Chile", "Colombia", "Costa Rica",
                           "Dominican Republic", "Ecuador", "Guatemala", "México", "Peru", "United States", "Venezuela"],
                          "Americas"),
          **dict.fromkeys(["Afghanistan", "Bangladesh", "Cambodia", "China", "India", "Indonesia", "Japan", "Kazakhstan",
                           "Malaysia", "Myanmar", "Nepal", "North Korea", "Pakistan", "Philippines", "Singapore",
                           "South Korea", "Sri Lanka", "Taiwan", "Thailand", "Uzbekistan", "Vietnam"], "Asia"),
          **dict.fromkeys(["Austria", "Belarus", "France", "Germany", "Greece", "Italy", "Netherlands", "Russia", "Spain",
                           "Turkey", "Ukraine", "United Kingdom"], "Europe"),
          **dict.fromkeys(["Iran", "Iraq", "Israel", "Jordan", "Kuwait", "Saudi Arabia", "Syria", "United Arab Emirates",
                           "Yemen"], "Middle East"),
          "Australia": "Oceania"}
GDP_NAME = {"Democratic Republic of the Congo": "DR Congo", "México": "Mexico", "Republic of the Congo": "Congo"}


def fix(s):
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def city(cid, row):
    rd = lambda f: rasterio.open(H_ROOT / f)
    with rd(f"ntl/{cid}_ntl.tif") as s:
        n = s.read(); tr = s.transform; dn = list(s.descriptions)
    with rasterio.open(H_ROOT / f"pop/{cid}_pop.tif") as s:
        p = s.read()
    with rasterio.open(H_ROOT / f"ntl_grid/{cid}_grid.tif") as s:
        g = s.read(); gn = list(s.descriptions)
    ins = n[-1] > 0
    H, W = ins.shape
    lat = tr.f + (np.arange(H) + .5) * tr.e
    area = np.broadcast_to(((np.radians(tr.a) * 6371.0088) ** 2 * np.cos(np.radians(lat)))[:, None], (H, W))  # km2
    ntl = np.stack([n[dn.index(f"avg_{y}")] for y in YEARS])[:, ins]                 # (10, N)
    pop = p[:10][:, ins]
    nep = np.stack([g[gn.index(f"NEP_ml_{y}")] for y in YEARS])[:, ins]
    G_ = lambda k: g[gn.index(k)][ins]
    nepc, veg1, veg2 = G_("NEP_c_all"), G_("veg_frac_p1"), G_("veg_frac_p2")
    a = area[ins]
    r = {"city_id": cid}
    ok = np.isfinite(nepc)
    pm = pop.mean(0)
    r["pop_mean"] = float(pm.sum()); r["pop_2016"] = float(pop[0].sum()); r["pop_2025"] = float(pop[-1].sum())
    r["NEPc_GgC"] = float((nepc[ok] * a[ok]).sum() / 1e3)                              # g m-2 x km2 = t -> /1e3 Gg
    r["NEPc_kgC_cap"] = r["NEPc_GgC"] * 1e6 / r["pop_mean"] if r["pop_mean"] > 0 else np.nan
    pp = ok & (pm >= 1)
    r["popnorm_v5"] = float(np.median(nepc[pp] / pm[pp])) if pp.any() else np.nan
    r["ntl_mean"] = float(np.average(np.nanmean(ntl, 0), weights=a))
    # coupling
    v = np.isfinite(ntl).all(0) & np.isfinite(nep).all(0)
    dx, dy = np.diff(ntl[:, v], axis=0), np.diff(nep[:, v], axis=0)
    sx, sy = dx.std(0), dy.std(0); k = (sx > 0) & (sy > 0)
    dx, dy = dx[:, k], dy[:, k]
    zx, zy = (dx - dx.mean(0)) / dx.std(0), (dy - dy.mean(0)) / dy.std(0)
    rp = (zx * zy).mean(0)
    r["n_pix_coupling"] = int(k.sum())
    r["coupling_r"] = float(rp.mean()) if k.any() else np.nan
    r["coupling_r_median"] = float(np.median(rp)) if k.any() else np.nan
    if k.sum() >= 10:
        null = np.array([(zx[pi] * zy).mean(0).mean() for pi in PERMS])
        r["coupling_p"] = float(((np.abs(null) >= abs(r["coupling_r"])).sum() + 1) / (N_PERM + 1))
        aw = a[v][k]
        cx, cy = (dx * aw).sum(1) / aw.sum(), (dy * aw).sum(1) / aw.sum()
        r["city_r_dNTL_dNEP"] = float(stats.pearsonr(cx, cy)[0])
    # within-city cross-section
    m = ok & np.isfinite(ntl).all(0)
    if m.sum() >= 20:
        r["rho_ntl_nep"] = stats.spearmanr(np.nanmean(ntl, 0)[m], nepc[m])[0]
        r["rho_popdens_nep"] = stats.spearmanr((pm / a)[m], nepc[m])[0]
        mv = m & np.isfinite(veg2)
        r["rho_ntl_veg"] = stats.spearmanr(np.nanmean(ntl, 0)[mv], veg2[mv])[0]
        r["rho_popdens_veg"] = stats.spearmanr((pm / a)[mv], veg2[mv])[0]
    fv = np.isfinite(veg1) & np.isfinite(veg2)
    r["veg_p1"] = float(np.average(veg1[fv], weights=a[fv])); r["veg_p2"] = float(np.average(veg2[fv], weights=a[fv]))
    fn = np.isfinite(nep[:5]).all(0) & np.isfinite(nep[5:]).all(0)
    r["dNEP_p2p1"] = float(np.average(nep[5:, fn].mean(0) - nep[:5, fn].mean(0), weights=a[fn]))
    return r


def main():
    cities = gpd.read_file(D_V4 / "cities_254.gpkg")
    cities["country"] = cities.GC_CNT_GAD_2025.map(fix)
    rows = []
    for i, row in enumerate(cities.itertuples(), 1):
        rows.append(city(row.city_id, row))
        if i % 25 == 0:
            print(i, flush=True)
    d = pd.DataFrame(rows).set_index("city_id")
    c = cities.set_index("city_id")
    d["country"] = c.country; d["region"] = d.country.map(REGION); d["KG"] = c.KG
    d["ghsl_pop_2025"] = c.GC_POP_TOT_2025; d["km2"] = c.GC_UCA_KM2_2025
    gdp = pd.read_excel(D_V4.parent.parent / "data" / "country_GDP_2024.xlsx", sheet_name="PPP")
    gdp = gdp.set_index("Country")["GDP (PPP) per Capita"].map(lambda x: int(str(x).replace("$", "").replace(",", "")))
    d["gdp_ppp_cap"] = d.country.map(lambda s: gdp.get(GDP_NAME.get(s, s), np.nan))
    cp = pd.read_csv(A / "city_class_period.csv").query("period == 'all'")
    d["green_frac"] = cp[cp.cls.isin(G)].groupby("city_id").km2.sum() / cp.groupby("city_id").km2.sum()
    d["tree_frac"] = cp[cp.cls == "trees"].groupby("city_id").km2.sum() / cp.groupby("city_id").km2.sum()
    d["tree_frac"] = d.tree_frac.fillna(0)
    rc = pd.read_csv(A / "results_city.csv").set_index("city_id")
    d["NEP_c_gCm2"] = rc.NEP_c_gCm2
    d["P_imerg"] = rc.P_imerg
    nt = pd.read_csv(A / "city_year_ntl.csv").pivot(index="city_id", columns="year", values="ntl_avg_mean")
    d["ntl_ratio"] = nt[2025] / nt[2016]
    d["pop_ratio"] = d.pop_2025 / d.pop_2016
    d["density"] = d.pop_mean / d.km2
    d["dveg_pp"] = 100 * (d.veg_p2 - d.veg_p1)
    d.to_csv(A / "results_socio_city.csv")
    report(d)


def report(d):
    out = []
    P = lambda *x: out.append(" ".join(str(i) for i in x))
    sp = lambda a, b: stats.spearmanr(d[a], d[b], nan_policy="omit")
    P("cities", len(d), "regions", d.region.value_counts().to_dict(), "missing GDP", d[d.gdp_ppp_cap.isna()].country.unique().tolist())
    P("\n== population check: WorldPop 2025 / GHSL 2025 in UCDB: median %.2f IQR %.2f-%.2f" % tuple(
        (d.pop_2025 / d.ghsl_pop_2025).quantile([.5, .25, .75])))
    P((d.pop_2025 / d.ghsl_pop_2025).sort_values().iloc[[0, 1, 2, -3, -2, -1]].round(2).to_string())
    P("pop growth 2025/2016 median %.3f; NTL 2025/2016 median %.3f" % (d.pop_ratio.median(), d.ntl_ratio.median()))
    P("\n== per-capita NEP_c (kg C person-1 yr-1): median %.1f IQR %.1f..%.1f, range %.0f..%.0f, negative %d" % (
        d.NEPc_kgC_cap.median(), *d.NEPc_kgC_cap.quantile([.25, .75]), d.NEPc_kgC_cap.min(), d.NEPc_kgC_cap.max(),
        (d.NEPc_kgC_cap < 0).sum()))
    s = d.NEPc_kgC_cap.sort_values()
    P("lowest:", s.head(8).round(1).to_dict()); P("highest:", s.tail(8).round(1).to_dict())
    P("rho(per-capita, v5 popnorm) %.2f" % sp("NEPc_kgC_cap", "popnorm_v5")[0])
    rk = d.NEPc_kgC_cap.rank(pct=True)
    for nm in ["Montevideo", "Singapore", "Sydney", "Manila", "Mumbai", "Jakarta", "Bogot"]:
        hit = [i for i in d.index if i.startswith(nm)]
        P("  %s: %s" % (nm, {h: (round(d.NEPc_kgC_cap[h], 1), round(rk[h], 2)) for h in hit} or "not in 254"))
    P("by region median kgC/cap:", d.groupby("region").NEPc_kgC_cap.median().round(1).to_dict())
    P("rho(per-capita, density) %.2f, (per-capita, green) %.2f, (per-capita, GDP) %.2f" % (
        sp("NEPc_kgC_cap", "density")[0], sp("NEPc_kgC_cap", "green_frac")[0], sp("NEPc_kgC_cap", "gdp_ppp_cap")[0]))
    P("\n== dNTL-dNEP coupling (v5 definition, mean pixel r): median %.3f IQR %.3f..%.3f range %.2f..%.2f" % (
        d.coupling_r.median(), *d.coupling_r.quantile([.25, .75]), d.coupling_r.min(), d.coupling_r.max()))
    P("  positive %d / negative %d; permutation p<0.05: %d (pos %d, neg %d); expected by chance ~%d" % (
        (d.coupling_r > 0).sum(), (d.coupling_r < 0).sum(), (d.coupling_p < .05).sum(),
        ((d.coupling_p < .05) & (d.coupling_r > 0)).sum(), ((d.coupling_p < .05) & (d.coupling_r < 0)).sum(), round(.05 * len(d))))
    P("  |r| > 0.2 in %d cities; city-level r(dNTL,dNEP) median %.2f" % ((d.coupling_r.abs() > .2).sum(), d.city_r_dNTL_dNEP.median()))
    for nm in ["Bogot", "Karachi", "Seoul", "Lisbon", "Nairobi", "Vancouver", "Jakarta", "Mumbai"]:
        hit = [i for i in d.index if i.startswith(nm)]
        P("  %s: %s" % (nm, {h: (round(d.coupling_r[h], 3), round(d.coupling_p[h], 3)) for h in hit} or "not in 254"))
    P("  rho(coupling, P_imerg) %.2f, (coupling, ntl_ratio) %.2f, (coupling, KG) by group:" % (
        sp("coupling_r", "P_imerg")[0], sp("coupling_r", "ntl_ratio")[0]), d.groupby("KG").coupling_r.median().round(3).to_dict())
    P("\n== within-city cross-section (Spearman across 460 m pixels), median over cities [share < 0]")
    for k in ["rho_ntl_nep", "rho_popdens_nep", "rho_ntl_veg", "rho_popdens_veg"]:
        P("  %s: %.2f [%d/%d negative]" % (k, d[k].median(), (d[k] < 0).sum(), d[k].notna().sum()))
    P("\n== across cities (Spearman)")
    for a, b in [("density", "green_frac"), ("density", "NEP_c_gCm2"), ("gdp_ppp_cap", "green_frac"),
                 ("gdp_ppp_cap", "NEP_c_gCm2"), ("ntl_ratio", "dNEP_p2p1"), ("ntl_ratio", "dveg_pp"),
                 ("pop_ratio", "dveg_pp"), ("pop_ratio", "dNEP_p2p1"), ("ntl_mean", "NEP_c_gCm2")]:
        r_, p_ = sp(a, b); P("  %s vs %s: rho %.2f p %.3g" % (a, b, r_, p_))
    P("\n== density x green by region (median density, green %, n)")
    P(d.groupby("region").agg(n=("density", "size"), density=("density", "median"), green=("green_frac", "median"),
                              gdp=("gdp_ppp_cap", "median")).round(2).to_string())
    for nm in ["Jakarta", "Colombo", "Manila", "Singapore", "Hong Kong", "Doha", "Riyadh"]:
        hit = [i for i in d.index if i.startswith(nm)]
        P("  %s: %s" % (nm, {h: (round(d.density[h]), round(100 * d.green_frac[h], 1)) for h in hit} or "not in 254"))
    txt = "\n".join(out); print(txt)
    (A / "results_socio_print.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        report(pd.read_csv(A / "results_socio_city.csv", index_col=0))
    else:
        main()
