"""v8 step 19: does the long-term NEP constraint improve held-out site means? (fold-calibrated priors)

Same 5-fold leave-site-out folds, features and XGB settings as 07/08 (product scenario: trained on tower EVI2,
held-out sites predicted with gridded EVI2). For every held-out site:
    ml      site mean of the direct NEE model (NEP = -NEE)
    c       clip(ml, q25 * GPP_pred, q75 * GPP_pred)            (main constraint, class IQR)
    med     r_median * GPP_pred                                 (class median)
    com     clip(ml, q25_all * GPP_pred, q75_all * GPP_pred)    (one range for all vegetation)
The FLUXNET class ranges (grass, crops, shrub, flooded, common) are recomputed inside each fold from the training
sites only ("fold"); the version used in the paper, computed once from all sites, is also scored ("full").
Forest ranges come from ForC plots by Koppen group (not refitted: no FLUXNET data). IGBP -> class:
1-5 trees, 8 trees (woody savanna), 9 grass (savanna), 10 grass, 12 crops, 6-7 shrub, 11 flooded; others skipped.
Site means use the months with observed NEE; sites with >= 12 months.
Writes data/v4/analysis/v8/fold_prior_cv_sites.csv and fold_prior_cv.csv (bias, MAE, RMSE, R2, r by group).
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
import xgboost as xgb
from sklearn.model_selection import GroupKFold

D = Path(r"D:\publications\urban_sust\data\v4")
OUT = D / "analysis" / "v8"; OUT.mkdir(parents=True, exist_ok=True)
mon = pd.read_parquet(D / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
meta38 = json.loads(Path(r"D:\workspace\UFLUX\2_Monthly\UFLUX_monthly_final_meta.json").read_text(encoding="utf-8"))
F_GPP = meta38["final_sets"]["GPP_NT"]["features"]
MONO = {"EVI2": 1, "shortwave_radiation_W_m2": 1, "net_shortwave_radiation_W_m2": 1,
        **{k: 1 for k in ["SM1_rel", "SM2_rel", "SM3_rel", "SM4_rel", "SMrz_rel", "SMrz_anom",
                          "GLEAM_SMrz_rel", "GLEAM_SMrz_anom", "GLEAM_S_rel", "GLEAM_S_anom",
                          "GLEAM_S_min_rel", "GLEAM_SMrz_min_rel"]}}       # = MONO_GPP_FINAL of 07
P = dict(n_estimators=500, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
         tree_method="hist", random_state=42, device="cuda:1")
CLS = {1: "trees", 2: "trees", 3: "trees", 4: "trees", 5: "trees", 8: "trees", 9: "grass", 10: "grass",
       12: "crops", 6: "shrub", 7: "shrub", 11: "flooded"}
FL = {"grass": [10], "crops": [12], "shrub": [6, 7], "flooded": [11]}       # FLUXNET class ranges (as 10_city_summary)

ids = mon.index.get_level_values("ID").astype(str).to_numpy()
U = np.array(sorted(pd.unique(ids)))
fold_of = {s: k for k, (_, te) in enumerate(GroupKFold(5).split(U, groups=U)) for s in U[te]}
FOLD = np.array([fold_of[x] for x in ids])
Xs = mon[["EVI2_station" if c == "EVI2" else c for c in F_GPP]].to_numpy(np.float32)
Xg = mon[F_GPP].to_numpy(np.float32)


def cv(target, mono=None):
    y = mon[target].to_numpy(np.float32); ok = np.isfinite(y)
    kw = {"monotone_constraints": "(" + ",".join(str(mono.get(c, 0)) for c in F_GPP) + ")"} if mono else {}
    out = np.full(len(mon), np.nan)
    for k in range(5):
        tr = ok & (FOLD != k)
        out[FOLD == k] = xgb.XGBRegressor(**P, **kw).fit(Xs[tr], y[tr]).predict(Xg[FOLD == k])
    return out


gpp_p, nee_p = cv("GPP_NT", MONO), cv("NEE")
d = pd.DataFrame({"id": ids, "fold": FOLD, "IGBP": mon["IGBP"].to_numpy(), "KOP": mon["KOPPEN_code"].to_numpy(),
                  "nee": mon["NEE"].to_numpy(), "gpp_obs": mon["GPP_NT"].to_numpy(),
                  "ml": -nee_p, "gpp": gpp_p}).dropna(subset=["nee"])
site = d.groupby("id").agg(fold=("fold", "first"), IGBP=("IGBP", "first"), KOP=("KOP", "first"), n=("nee", "size"),
                           obs=("nee", lambda x: -x.mean() * 365), gpp_obs=("gpp_obs", "mean"),
                           ml=("ml", "mean"), gpp=("gpp", "mean"))
site[["ml", "gpp"]] *= 365
site["cls"] = site.IGBP.map(CLS)
site = site[(site.n >= 12) & site.cls.notna()].copy()
kgc = np.select([site.KOP <= 3, site.KOP <= 7, site.KOP <= 16, site.KOP <= 28], list("ABCD"), "E")
site["KG"] = kgc

forc = pd.read_csv(D / "models" / "forc_nep_gpp_ratio.csv").set_index("KG")
TREE = {k: tuple(forc.loc[v, ["q25", "median", "q75"]]) for k, v in {"A": "A", "B": "C", "C": "C", "D": "D", "E": "D"}.items()}


def fl_ranges(train_ids):
    """FLUXNET class ranges from the given training sites (same rules as 10_city_summary.priors)."""
    m = mon[np.isin(ids, train_ids)]
    x = pd.DataFrame({"id": m.index.get_level_values("ID").astype(str), "IGBP": m.IGBP.values,
                      "nep": -m.NEE.values, "gpp": m.GPP_NT.values}).dropna()
    s = x.groupby("id").agg(IGBP=("IGBP", "first"), n=("nep", "size"), nep=("nep", "mean"), gpp=("gpp", "mean"))
    s = s[(s.n >= 12) & (s.gpp > 0.3)]; s["r"] = s.nep / s.gpp
    pr = {c: (s[s.IGBP.isin(ig)].r.quantile(.25), s[s.IGBP.isin(ig)].r.median(), s[s.IGBP.isin(ig)].r.quantile(.75))
          for c, ig in FL.items()}
    veg = s[s.IGBP.isin([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])].r
    pr["common"] = (veg.quantile(.25), veg.median(), veg.quantile(.75))
    return pr


full = fl_ranges(U)
fold = {k: fl_ranges(U[[fold_of[s] != k for s in U]]) for k in range(5)}
rows = []
for sid, r in site.iterrows():
    for tag, pr in [("full", full), ("fold", fold[r.fold])]:
        lo, me, hi = TREE[r.KG] if r.cls == "trees" else pr[r.cls]
        clo, cme, chi = pr["common"]
        rows.append({"id": sid, "prior": tag, "c": np.clip(r.ml, lo * r.gpp, hi * r.gpp), "med": me * r.gpp,
                     "com": np.clip(r.ml, clo * r.gpp, chi * r.gpp)})
pc = pd.DataFrame(rows).pivot(index="id", columns="prior")
pc.columns = [f"{a}_{b}" for a, b in pc.columns]
site = site.join(pc)
site.to_csv(OUT / "fold_prior_cv_sites.csv")


def score(o, p):
    e = p - o
    return {"n_sites": len(o), "bias": e.mean(), "MAE": e.abs().mean(), "RMSE": np.sqrt((e ** 2).mean()),
            "R2": 1 - (e ** 2).sum() / ((o - o.mean()) ** 2).sum(), "r": np.corrcoef(o, p)[0, 1]}


res = []
for g, sel in [("all vegetated", site.index == site.index)] + [(c, site.cls == c) for c in ["trees", "grass", "crops", "shrub", "flooded"]]:
    x = site[sel]
    for v in ["ml", "c_fold", "c_full", "med_fold", "med_full", "com_fold", "com_full"]:
        res.append({"group": g, "variant": v, "obs_mean": x.obs.mean(), **score(x.obs, x[v])})
res = pd.DataFrame(res)
res.to_csv(OUT / "fold_prior_cv.csv", index=False)
pd.set_option("display.width", 200)
print(res.round(3).to_string(index=False))
print("\nfold ranges (common q25/med/q75):", {k: np.round(v["common"], 3) for k, v in fold.items()})
