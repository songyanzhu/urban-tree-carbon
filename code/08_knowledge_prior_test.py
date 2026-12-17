"""v4 step 8: knowledge-constrained NEP, tested with the same leave-site-out CV as 07.

Idea: the direct NEE model has ~no skill for the site-mean NEE (across-site R2 ~0.04), so its long-term level is
the weak part, while its seasonal/interannual dynamics are skilful. Hybrid:
    NEP_hybrid(site, month) = r_prior * mean_GPP_pred(site)  +  [NEP_ml(site, month) - mean NEP_ml(site)]
r_prior = NEP/GPP ratio from independent knowledge, not from the towers:
    forests (IGBP 1-5, 8): ForC v? plots with both NEP and GPP, median by Koppen main group (A/B/C/D)
    other classes: kept as ML (no independent prior)
Also reports the towers' own NEP/GPP by group, to show where towers and ForC disagree (tropics).
Writes data/v4/models/knowledge_prior_test.csv and forc_nep_gpp_ratio.csv.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import xgboost as xgb
from sklearn.model_selection import GroupKFold

D = Path(r"D:\publications\urban_sust\data\v4")
FORC = Path(r"D:\workspace\UFLUX_DALEC\data\ground\forc")          # read only
mon = pd.read_parquet(D / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
meta38 = json.loads(Path(r"D:\workspace\UFLUX\2_Monthly\UFLUX_monthly_final_meta.json").read_text(encoding="utf-8"))
F_GPP = meta38["final_sets"]["GPP_NT"]["features"]
MONO = {k: 1 for k in ["EVI2", "shortwave_radiation_W_m2", "net_shortwave_radiation_W_m2", "SM1_rel", "SM2_rel",
                       "SM3_rel", "SM4_rel", "SMrz_anom", "GLEAM_SMrz_rel", "GLEAM_S_rel", "GLEAM_S_anom"]}
P = dict(n_estimators=500, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
         tree_method="hist", random_state=42, device="cuda:0")
FOREST = [1, 2, 3, 4, 5, 8]


def kg(code):
    return np.select([code <= 3, code <= 7, code <= 16, code <= 28], list("ABCD"), "E")


# ---------- ForC prior ----------
m = pd.read_csv(FORC / "ForC_measurements.csv", low_memory=False, encoding="latin1")
s = pd.read_csv(FORC / "ForC_sites.csv", low_memory=False, encoding="latin1")[["sites.sitename", "Koeppen"]]
m = m.merge(s, on="sites.sitename", how="left")
m["mean"] = pd.to_numeric(m["mean"], errors="coerce")
m["KG"] = m.Koeppen.astype(str).str[0]
nep = m[m["variable.name"] == "NEP_C"].groupby(["sites.sitename", "KG"])["mean"].median()
gpp = m[m["variable.name"] == "GPP_C"].groupby(["sites.sitename", "KG"])["mean"].median()
r = pd.concat([nep.rename("NEP"), gpp.rename("GPP")], axis=1, join="inner")
r["ratio"] = r.NEP / r.GPP
prior = r.groupby("KG").ratio.agg(["count", "median", lambda x: x.quantile(.25), lambda x: x.quantile(.75)])
prior.columns = ["n_sites", "median", "q25", "q75"]
prior.to_csv(D / "models" / "forc_nep_gpp_ratio.csv")
print("ForC forest NEP/GPP by Koppen group\n", prior.round(3))
R_PRIOR = prior["median"].to_dict()
R_PRIOR.setdefault("B", R_PRIOR.get("C"))                        # B has 1 ForC site -> use C
R_PRIOR["B"] = R_PRIOR["C"] if prior.loc["B", "n_sites"] < 5 else R_PRIOR["B"]

# ---------- leave-site-out CV (same folds as 07) ----------
ids = mon.index.get_level_values("ID").astype(str).to_numpy()
U = np.array(sorted(pd.unique(ids)))
fold_of = {s_: k for k, (_, te) in enumerate(GroupKFold(5).split(U, groups=U)) for s_ in U[te]}
FOLD = np.array([fold_of[x] for x in ids])


def cv(target, mono=None):
    y = mon[target].to_numpy(np.float32); ok = np.isfinite(y)
    Xs = mon[["EVI2_station" if c == "EVI2" else c for c in F_GPP]].to_numpy(np.float32)
    Xg = mon[F_GPP].to_numpy(np.float32)
    kw = {"monotone_constraints": "(" + ",".join(str(mono.get(c, 0)) for c in F_GPP) + ")"} if mono else {}
    out = np.full(len(mon), np.nan)
    for k in range(5):
        tr = ok & (FOLD != k)
        out[FOLD == k] = xgb.XGBRegressor(**P, **kw).fit(Xs[tr], y[tr]).predict(Xg[FOLD == k])
    return out


gpp_p = cv("GPP_NT", MONO)
nee_p = cv("NEE")
d = pd.DataFrame({"id": ids, "IGBP": mon["IGBP"].to_numpy(), "KG": kg(mon["KOPPEN_code"].to_numpy()),
                  "obs": -mon["NEE"].to_numpy() * 365, "gpp_obs": mon["GPP_NT"].to_numpy() * 365,
                  "ml": -nee_p * 365, "gpp": gpp_p * 365})
d = d[np.isfinite(d.obs)]
site = d.groupby("id").agg(IGBP=("IGBP", "first"), KG=("KG", "first"), n=("obs", "size"), obs=("obs", "mean"),
                           gpp_obs=("gpp_obs", "mean"), ml=("ml", "mean"), gpp=("gpp", "mean"))
site["forest"] = site.IGBP.isin(FOREST)
site["prior"] = np.where(site.forest, site.KG.map(R_PRIOR) * site.gpp, site.ml)
d = d.join(site[["prior", "ml"]].rename(columns={"ml": "ml_mean"}), on="id")
d["hybrid"] = d.prior + (d.ml - d.ml_mean)


def r2(o, p): return 1 - ((p - o) ** 2).sum() / ((o - o.mean()) ** 2).sum()


rows = []
for name, sel in [("all sites", site.n >= 12), ("forest sites", (site.n >= 12) & site.forest),
                  ("tropical forest (A)", (site.n >= 12) & site.forest & (site.KG == "A"))]:
    x = site[sel]; dm = d[d.id.isin(x.index)]
    rows.append({"group": name, "sites": len(x), "obs_mean_NEP": x.obs.mean(), "ml_mean_NEP": x.ml.mean(),
                 "prior_mean_NEP": x.prior.mean(), "tower_NEP_GPP": (x.obs / x.gpp_obs).median(),
                 "site_mean_R2_ml": r2(x.obs, x.ml), "site_mean_R2_prior": r2(x.obs, x.prior),
                 "site_mean_RMSE_ml": np.sqrt(((x.ml - x.obs) ** 2).mean()),
                 "site_mean_RMSE_prior": np.sqrt(((x.prior - x.obs) ** 2).mean()),
                 "monthly_R2_ml": r2(dm.obs, dm.ml), "monthly_R2_hybrid": r2(dm.obs, dm.hybrid)})
t = pd.DataFrame(rows)
t.to_csv(D / "models" / "knowledge_prior_test.csv", index=False)
pd.set_option("display.width", 250)
print("\nNEP g C m-2 yr-1 (product scenario, leave-site-out)\n", t.round(3).to_string(index=False))
tw = site[site.forest & (site.n >= 12)].assign(r=lambda x: x.obs / x.gpp_obs).groupby("KG").r.agg(["count", "median"])
print("\ntower forest NEP/GPP by Koppen group\n", tw.round(3))
