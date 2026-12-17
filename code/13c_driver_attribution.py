"""v4 step 13c: predictor importance for urban NEP and Rw (= ET/P), redoing v5 Methods 'Predictor importance and
efficiency-ratio ablation' on the v4 data, plus an across-city version.

Within city (pixel samples of 13b, up to 20000 x 30 m per city), separately for y in {NEP_c, Rw}:
  set 'apparent'    (v5 X_core): EVI, T, Patm, P, VPD, Rn, LC, LUE, WUE      (LUE, WUE contain GPP -> shared-term)
  set 'theoretical' (GPP-free):  EVI, T, Patm, P, VPD, Rn, LC, LUE_th, IWUE_th
  LC group = DW mode class (one-hot) + lucc flag (p1 mode != p2 mode); permuted / summed as one group.
  Ridge: standardised, RidgeCV (5-fold), importance |beta| summed per group / total.
  XGBoost: 67/33 split, permutation importance on the test set (5 repeats, groups permuted jointly), drop in R2
           clipped >= 0 and normalised to 1.
Across cities (254 city means): y = NEP_c (g C m-2 yr-1) or Rw (ET_c/P); X = EVI, tree, built, lucc shares, T, VPD, P, Rn,
  SM, Patm, LUE_th, IWUE_th; 5-fold CV x 20 repeats for XGB R2 and permutation importance, Ridge, Spearman.
Outputs data/v4/analysis/driver_within_city.csv, driver_across_city.csv, driver_print.txt
"""
import warnings
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import train_test_split, KFold
from sklearn.metrics import r2_score
from xgboost import XGBRegressor

warnings.filterwarnings("ignore")
D_V4 = Path(r"D:\publications\urban_sust\data\v4"); A = D_V4 / "analysis"
CLIM = ["T", "Patm", "P", "VPD", "Rn"]
SETS = {"apparent": ["EVI"] + CLIM + ["LUE", "WUE"], "theoretical": ["EVI"] + CLIM + ["LUE_th", "IWUE_th"]}
GROUPS_ORDER = ["EVI", "T", "Patm", "P", "VPD", "Rn", "LC", "LUE|LUE_th", "WUE|IWUE_th"]
XGB = dict(n_estimators=300, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, n_jobs=4, verbosity=0)
RNG = np.random.default_rng(0)


def design(d, cols):
    X = d[cols].astype(float).copy()
    oh = pd.get_dummies(d.cls.clip(lower=0), prefix="cls").astype(float)
    X = pd.concat([X, oh, d[["lucc"]].astype(float)], axis=1)
    groups = {c: [c] for c in cols}; groups["LC"] = list(oh.columns) + ["lucc"]
    return X, groups


def gname(g):
    return {"LUE": "LUE|LUE_th", "LUE_th": "LUE|LUE_th", "WUE": "WUE|IWUE_th", "IWUE_th": "WUE|IWUE_th"}.get(g, g)


def perm_imp(model, X, y, groups, n_rep=5):
    base = r2_score(y, model.predict(X)); out = {}
    for g, cols in groups.items():
        drops = []
        for _ in range(n_rep):
            Xp = X.copy(); p = RNG.permutation(len(X))
            Xp[cols] = X[cols].to_numpy()[p]
            drops.append(base - r2_score(y, model.predict(Xp)))
        out[g] = max(np.mean(drops), 0)
    return base, out


def norm(dct):
    s = sum(dct.values())
    return {gname(k): (v / s if s > 0 else np.nan) for k, v in dct.items()}


def within():
    rows = []
    files = sorted((D_V4 / "drivers").glob("*.parquet"))
    for i, f in enumerate(files, 1):
        d0 = pd.read_parquet(f); cid = d0.city_id.iloc[0]
        ncell = d0.groupby(["T", "P"]).ngroups
        for target in ["NEP_c", "Rw"]:
            for sname, cols in SETS.items():
                d = d0.replace([np.inf, -np.inf], np.nan).dropna(subset=cols + [target])
                if len(d) < 500:
                    continue
                X, groups = design(d, cols); y = d[target].to_numpy()
                sd = X.std().replace(0, 1); Xs = (X - X.mean()) / sd
                rg = RidgeCV(alphas=np.logspace(-3, 3, 13), cv=5).fit(Xs, y)
                r2_ridge = rg.score(Xs, y)
                beta = pd.Series(np.abs(rg.coef_), index=X.columns)
                ridge_imp = norm({g: beta[c].sum() for g, c in groups.items()})
                Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.33, random_state=0)
                m = XGBRegressor(**XGB).fit(Xtr, ytr)
                r2_xgb, pi = perm_imp(m, Xte, yte, groups)
                xgb_imp = norm(pi)
                base = dict(city_id=cid, target=target, set=sname, n=len(d), n_cells=ncell,
                            r2_ridge=r2_ridge, r2_xgb=r2_xgb)
                rows.append({**base, **{f"ridge_{k}": v for k, v in ridge_imp.items()},
                             **{f"xgb_{k}": v for k, v in xgb_imp.items()}})
        if i % 25 == 0:
            print("within", i, flush=True)
    w = pd.DataFrame(rows); w.to_csv(A / "driver_within_city.csv", index=False)
    return w


def across():
    parts = []
    for f in sorted((D_V4 / "drivers").glob("*.parquet")):
        d = pd.read_parquet(f).replace([np.inf, -np.inf], np.nan)
        parts.append({"city_id": d.city_id.iloc[0], "EVI": d.EVI.mean(), "tree": (d.cls == 1).mean(),
                      "built": (d.cls == 6).mean(), "lucc": d.lucc.mean(),
                      **{k: d[k].mean() for k in ["T", "VPD", "P", "Rn", "SM", "Patm", "LUE_th", "IWUE_th"]}})
    c = pd.DataFrame(parts).set_index("city_id")
    rc = pd.read_csv(A / "results_city.csv").set_index("city_id")
    c["NEP_c"] = rc.NEP_c_gCm2; c["Rw"] = rc.ET_c_P
    feats = ["EVI", "tree", "built", "lucc", "T", "VPD", "P", "Rn", "SM", "Patm", "LUE_th", "IWUE_th"]
    rows = []
    for target in ["NEP_c", "Rw"]:
        d = c.dropna(subset=feats + [target]); X, y = d[feats], d[target].to_numpy()
        if target == "Rw":
            y = np.log(y)
        r2s, imps = [], []
        for rep in range(20):
            pred = np.zeros(len(y))
            for tr, te in KFold(5, shuffle=True, random_state=rep).split(X):
                m = XGBRegressor(**{**XGB, "n_estimators": 200, "max_depth": 3}).fit(X.iloc[tr], y[tr])
                pred[te] = m.predict(X.iloc[te])
                _, pi = perm_imp(m, X.iloc[te], y[te], {k: [k] for k in feats}, n_rep=3)
                imps.append(pi)
            r2s.append(r2_score(y, pred))
        imp = pd.DataFrame(imps).mean(); imp = imp / imp.sum()
        Xs = (X - X.mean()) / X.std()
        rg = RidgeCV(alphas=np.logspace(-3, 3, 13), cv=5).fit(Xs, y)
        rimp = pd.Series(np.abs(rg.coef_), index=feats); rimp /= rimp.sum()
        for k in feats:
            rows.append({"target": target, "feature": k, "xgb_imp": imp[k], "ridge_imp": rimp[k],
                         "ridge_beta": rg.coef_[feats.index(k)], "spearman": stats.spearmanr(X[k], y)[0],
                         "r2_xgb_cv": np.mean(r2s), "r2_ridge": rg.score(Xs, y), "n": len(y)})
    a = pd.DataFrame(rows); a.to_csv(A / "driver_across_city.csv", index=False)
    return a


def report(w, a):
    out = []; P = lambda *x: out.append(" ".join(str(i) for i in x))
    P("== WITHIN CITY (pixel samples); cities:", w.city_id.nunique(), " median 0.05-deg cells per city:",
      w.groupby("city_id").n_cells.first().median())
    for target in ["NEP_c", "Rw"]:
        for s in ["apparent", "theoretical"]:
            q = w[(w.target == target) & (w.set == s)]
            P(f"\n-- y={target}, set={s}: n cities {len(q)}; R2 ridge median {q.r2_ridge.median():.2f}, "
              f"XGB test median {q.r2_xgb.median():.2f}; XGB>Ridge in {(q.r2_xgb > q.r2_ridge).sum()}; "
              f"'linear explainable' (R2 ridge>0.7) {(q.r2_ridge > .7).sum()}")
            tab = pd.DataFrame({m: {g: q[f"{m}_{g}"].mean() for g in GROUPS_ORDER} for m in ["ridge", "xgb"]})
            tab["xgb_top_n"] = [(q[[f"xgb_{g}" for g in GROUPS_ORDER]].idxmax(axis=1) == f"xgb_{g}").sum() for g in GROUPS_ORDER]
            tab["ridge_top_n"] = [(q[[f"ridge_{g}" for g in GROUPS_ORDER]].idxmax(axis=1) == f"ridge_{g}").sum() for g in GROUPS_ORDER]
            P(tab.round(3).to_string())
    P("\n== ACROSS CITIES (city means)")
    for target in ["NEP_c", "Rw"]:
        q = a[a.target == target].sort_values("xgb_imp", ascending=False)
        P(f"\n-- y={target} (Rw log-transformed): n {q.n.iloc[0]}, XGB 5-fold CV R2 {q.r2_xgb_cv.iloc[0]:.2f}, Ridge R2 {q.r2_ridge.iloc[0]:.2f}")
        P(q[["feature", "xgb_imp", "ridge_imp", "ridge_beta", "spearman"]].round(3).to_string(index=False))
    txt = "\n".join(out); print(txt); (A / "driver_print.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    w = within(); a = across(); report(w, a)
