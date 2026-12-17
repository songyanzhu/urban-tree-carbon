"""v4 step 7b: direct monthly LE (-> ET) model, the water side of the paper (Fig. 3: ET shares, ET/P, carbon per water).

UFLUX v3.8 has no LE model, so we follow 07_train_nee.py exactly: same site table, folds, XGB settings, tower EVI2 for
training and both 'station' and 'product' (gridded MCD43C4 EVI2) evaluation. Candidates: the GPP (M_HEAT) and Reco
(M_SOIL) feature sets. Target LE_obs (W m-2, monthly mean); ET mm d-1 = LE * 86400 / 2.45e6.
Saves the best (product-scenario R2) model refit on all site-months to data/v4/models/UFLUX_monthly_LE_*.
"""
import json, time
from pathlib import Path
import numpy as np, pandas as pd, joblib
import xgboost as xgb
from sklearn.model_selection import GroupKFold

D = Path(r"D:\publications\urban_sust\data\v4")
OUT = D / "models"
mon = pd.read_parquet(D / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
N_FOLDS = 5
XGB_PARAMS = dict(n_estimators=500, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                  tree_method="hist", random_state=42, device="cuda:0", n_jobs=16)
meta38 = json.loads(Path(r"D:\workspace\UFLUX\2_Monthly\UFLUX_monthly_final_meta.json").read_text(encoding="utf-8"))
FEATS = {"LE_M_HEAT": meta38["final_sets"]["GPP_NT"]["features"], "LE_M_SOIL": meta38["final_sets"]["Reco_NT"]["features"]}
ids = mon.index.get_level_values("ID").astype(str).to_numpy()
CAL = mon.index.get_level_values("month").month.to_numpy()
U = np.array(sorted(pd.unique(ids)))
FOLD_OF = {s: k for k, (_, te) in enumerate(GroupKFold(n_splits=N_FOLDS).split(U, groups=U)) for s in U[te]}
FOLD = np.array([FOLD_OF[s] for s in ids])
y_all = mon["LE_obs"].to_numpy(np.float32)
print("LE_obs site-months:", np.isfinite(y_all).sum(), "sites:", pd.unique(ids[np.isfinite(y_all)]).size)


def mat(feats, evi2_col):
    return mon[[evi2_col if c == "EVI2" else c for c in feats]].to_numpy(np.float32)


def metr(o, p):
    ok = np.isfinite(o) & np.isfinite(p); o, p = o[ok], p[ok]; e = p - o
    d = pd.DataFrame({"o": o, "p": p, "id": ids[ok], "m": CAL[ok]})
    site = d.groupby("id")[["o", "p"]].mean()[d.groupby("id").size() >= 12]
    d = d[d.groupby(["id", "m"])["o"].transform("size") >= 3]
    oa = d.o - d.groupby(["id", "m"]).o.transform("mean"); pa = d.p - d.groupby(["id", "m"]).p.transform("mean")
    return pd.Series({"n": ok.sum(), "R2": 1 - (e ** 2).sum() / ((o - o.mean()) ** 2).sum(),
                      "RMSE": np.sqrt((e ** 2).mean()), "MBE": e.mean(),
                      "R2_anom": 1 - ((pa - oa) ** 2).sum() / (oa ** 2).sum(),
                      "R2_site_mean": 1 - ((site.p - site.o) ** 2).sum() / ((site.o - site.o.mean()) ** 2).sum()})


t0 = time.time(); rows = []; m = np.isfinite(y_all)
for name, feats in FEATS.items():
    Xs, Xg = mat(feats, "EVI2_station"), mat(feats, "EVI2")
    ps, pg = np.full(len(mon), np.nan), np.full(len(mon), np.nan)
    for k in range(N_FOLDS):
        tr, te = m & (FOLD != k), FOLD == k
        mdl = xgb.XGBRegressor(**XGB_PARAMS).fit(Xs[tr], y_all[tr])
        ps[te], pg[te] = mdl.predict(Xs[te]), mdl.predict(Xg[te])
    rows += [metr(y_all, ps).rename(f"{name} | station"), metr(y_all, pg).rename(f"{name} | product")]
tab = pd.DataFrame(rows)
print(f"CV {(time.time() - t0) / 60:.1f} min\nLE (W m-2), 5-fold leave-site-out, monthly\n", tab.round(3).to_string())
tab.to_csv(OUT / "le_cv_comparison.csv")

best = tab.loc[[i for i in tab.index if i.endswith("product")], "R2"].idxmax().split(" |")[0]
feats = FEATS[best]
mdl = xgb.XGBRegressor(**XGB_PARAMS).fit(mat(feats, "EVI2_station")[m], y_all[m])
fn = f"UFLUX_monthly_LE_{best[3:]}_xgb.joblib"
joblib.dump(mdl, OUT / fn)
(OUT / "UFLUX_monthly_LE_meta.json").write_text(json.dumps({
    "target": "LE (W m-2, monthly mean)", "features": feats, "model_file": fn,
    "et_mm_day": "LE * 86400 / 2.45e6", "train_evi2": "EVI2_station (tower MCD43A4)",
    "n_site_months": int(m.sum()), "chosen_by": "highest product-scenario CV R2"}, indent=2), encoding="utf-8")
print("saved", fn)
