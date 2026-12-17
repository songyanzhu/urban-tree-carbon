"""v4 step 7: direct monthly NEE model vs UFLUX v3.8 'Reco - GPP', same sites, features, folds and XGB settings.

Training table: data/v4/site_training/fluxnet_monthly_features_v35rules.parquet (06_site_training_table.py).
Tools/feature sets copied from v3.8 cells B7/B8/B15 (5-fold GroupKFold by site, XGB 500 trees depth 6, lr 0.05).
Training EVI2 = EVI2_station (tower MCD43A4), as in v3.8 B15. Evaluated two ways:
  'station' : held-out sites also use tower EVI2
  'product' : held-out sites use gridded MCD43C4 EVI2 (what the 0.05 deg / 30 m application sees)
Candidates for NEE:
  diff_v38   : Reco(M_SOIL) - GPP(M_HEAT, monotone without VPD)   = what the v3 paper did with GPP-RECO
  NEE_M_HEAT : XGB on NEE with the GPP feature set (no monotone constraints)
  NEE_M_SOIL : XGB on NEE with the Reco feature set
Metrics: monthly R2/RMSE/MBE, anomaly R2, across-site R2 of site-mean NEE, and mean NEE by IGBP (bias per class).
Then the best direct model is refit on all site-months and saved to data/v4/models/.
"""
import json, time
from pathlib import Path
import numpy as np, pandas as pd, joblib
import xgboost as xgb
from sklearn.model_selection import GroupKFold

D = Path(r"D:\publications\urban_sust\data\v4")
OUT = D / "models"; OUT.mkdir(parents=True, exist_ok=True)
mon = pd.read_parquet(D / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
N_FOLDS = 5
XGB_PARAMS = dict(n_estimators=500, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                  tree_method="hist", random_state=42, device="cuda:0")
MONO_GPP = {"EVI2": 1, "shortwave_radiation_W_m2": 1, "net_shortwave_radiation_W_m2": 1, "VPD_hPa": -1,
            **{k: 1 for k in ["SM1_rel", "SM2_rel", "SM3_rel", "SM4_rel", "SMrz_rel", "SMrz_anom",
                              "GLEAM_SMrz_rel", "GLEAM_SMrz_anom", "GLEAM_S_rel", "GLEAM_S_anom",
                              "GLEAM_S_min_rel", "GLEAM_SMrz_min_rel"]}}
MONO_GPP_FINAL = {k: v for k, v in MONO_GPP.items() if k != "VPD_hPa"}
meta38 = json.loads(Path(r"D:\workspace\UFLUX\2_Monthly\UFLUX_monthly_final_meta.json").read_text(encoding="utf-8"))
F_GPP = meta38["final_sets"]["GPP_NT"]["features"]          # M_HEAT
F_RECO = meta38["final_sets"]["Reco_NT"]["features"]        # M_SOIL

ids = mon.index.get_level_values("ID").astype(str).to_numpy()
CAL = mon.index.get_level_values("month").month.to_numpy()
U = np.array(sorted(pd.unique(ids)))
FOLD_OF = {s: k for k, (_, te) in enumerate(GroupKFold(n_splits=N_FOLDS).split(U, groups=U)) for s in U[te]}
FOLD = np.array([FOLD_OF[s] for s in ids])


def fit(X, y, feats, mono=None):
    kw = {}
    if mono:
        kw["monotone_constraints"] = "(" + ",".join(str(mono.get(c, 0)) for c in feats) + ")"
    return xgb.XGBRegressor(**XGB_PARAMS, **kw).fit(X, y)


def mat(feats, evi2_col):
    return mon[[evi2_col if c == "EVI2" else c for c in feats]].to_numpy(np.float32)


def cv(target, feats, mono=None):
    """train on tower EVI2; return held-out predictions with tower EVI2 and with gridded EVI2"""
    y = mon[target].to_numpy(np.float32); m = np.isfinite(y)
    Xs, Xg = mat(feats, "EVI2_station"), mat(feats, "EVI2")
    ps, pg = np.full(len(mon), np.nan), np.full(len(mon), np.nan)
    for k in range(N_FOLDS):
        tr, te = m & (FOLD != k), FOLD == k
        mdl = fit(Xs[tr], y[tr], feats, mono)
        ps[te], pg[te] = mdl.predict(Xs[te]), mdl.predict(Xg[te])
    return ps, pg


def metr(o, p):
    ok = np.isfinite(o) & np.isfinite(p); o, p = o[ok], p[ok]; e = p - o
    d = pd.DataFrame({"o": o, "p": p, "id": ids[ok], "m": CAL[ok]})
    site = d.groupby("id")[["o", "p"]].mean()
    site = site[d.groupby("id").size() >= 12]
    g = d.groupby(["id", "m"]); d = d[g["o"].transform("size") >= 3]
    oa = d.o - d.groupby(["id", "m"]).o.transform("mean"); pa = d.p - d.groupby(["id", "m"]).p.transform("mean")
    return pd.Series({"n": ok.sum(), "R2": 1 - (e ** 2).sum() / ((o - o.mean()) ** 2).sum(),
                      "RMSE": np.sqrt((e ** 2).mean()), "MBE": e.mean(),
                      "R2_anom": 1 - ((pa - oa) ** 2).sum() / (oa ** 2).sum(),
                      "R2_site_mean": 1 - ((site.p - site.o) ** 2).sum() / ((site.o - site.o.mean()) ** 2).sum(),
                      "site_mean_RMSE": np.sqrt(((site.p - site.o) ** 2).mean())})


t0 = time.time()
gpp_s, gpp_g = cv("GPP_NT", F_GPP, MONO_GPP_FINAL)
reco_s, reco_g = cv("Reco_NT", F_RECO)
P = {"diff_v38": (reco_s - gpp_s, reco_g - gpp_g)}
for name, feats in [("NEE_M_HEAT", F_GPP), ("NEE_M_SOIL", F_RECO)]:
    P[name] = cv("NEE", feats)
print(f"CV done in {(time.time() - t0) / 60:.1f} min")

obs = mon["NEE"].to_numpy(float)
rows = []
for name, (ps, pg) in P.items():
    for scen, p in [("station", ps), ("product", pg)]:
        rows.append(metr(obs, p).rename(f"{name} | {scen}"))
tab = pd.DataFrame(rows)
print("\nNEE (g C m-2 d-1), 5-fold leave-site-out, monthly\n", tab.round(3).to_string())
tab.to_csv(OUT / "nee_cv_comparison.csv")

# bias by IGBP (annual NEP = -NEE x 365, product scenario), the Kuala Lumpur forest check
ig = mon["IGBP"].to_numpy()
b = pd.DataFrame({"IGBP": ig, "obs_NEP": -obs * 365, **{f"{k}_NEP": -v[1] * 365 for k, v in P.items()}})
b = b[np.isfinite(b.obs_NEP)]
bt = b.groupby("IGBP").agg(['mean']).round(0); bt.columns = [c[0] for c in bt.columns]
bt["n"] = b.groupby("IGBP").size()
print("\nmean NEP by IGBP (g C m-2 yr-1, product scenario)\n", bt.to_string())
bt.to_csv(OUT / "nee_cv_nep_by_igbp.csv")

best = tab.loc[[i for i in tab.index if i.startswith("NEE_") and i.endswith("product")], "R2"].idxmax().split(" |")[0]
feats = F_GPP if best == "NEE_M_HEAT" else F_RECO
y = mon["NEE"].to_numpy(np.float32); m = np.isfinite(y)
mdl = fit(mat(feats, "EVI2_station")[m], y[m], feats)
fn = f"UFLUX_monthly_NEE_{best[4:]}_xgb.joblib"
joblib.dump(mdl, OUT / fn)
(OUT / "UFLUX_monthly_NEE_meta.json").write_text(json.dumps({
    "target": "NEE (g C m-2 d-1, monthly mean of QC days)", "features": feats, "model_file": fn,
    "train_evi2": "EVI2_station (tower MCD43A4), as v3.8 B15", "xgb_params": {k: str(v) for k, v in XGB_PARAMS.items()},
    "n_site_months": int(m.sum()), "n_sites": int(len(U)), "chosen_by": "highest product-scenario CV R2 among direct NEE models",
}, indent=2), encoding="utf-8")
print(f"\nsaved {fn} ({best}), {m.sum()} site-months")
