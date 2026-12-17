"""v4 step 14: sensitivity of the class contrasts to land cover as a model input (internal review item 1).

The v4 maps feed each pixel's Dynamic World class to the GPP, NEE and LE models as an IGBP code. Here the three models
are retrained WITHOUT IGBP_code (same site table, feature sets otherwise identical, same XGB settings and folds),
cross-validated leave-site-out, and used to re-predict a climate-stratified subset of cities (all 10 years, same EVI2
harmonisation and gap filling). Water, bare and snow pixels are still not predicted (that is a domain choice, not a
model input). Reco keeps the v3.8 model (not used by NEP_ml = -NEE, only reported).

  python 14_noLC_sensitivity.py train          -> data/v4/models/noLC/ (+ noLC_cv.csv)
  python 14_noLC_sensitivity.py predict        -> H:/publications/urban_sust/data_v4_noLC/{flux,et}/<city>/ (resumable)
  python 14_noLC_sensitivity.py summary        -> data/v4/analysis/noLC/ (10_city_summary tables for the subset)
  python 14_noLC_sensitivity.py compare        -> data/v4/analysis/noLC/compare_city.csv + compare_print.txt
"""
import importlib.util, json, os, sys, time, traceback, subprocess
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, joblib

CODE = Path(__file__).parent
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
MD = D_V4 / "models" / "noLC"; MD.mkdir(parents=True, exist_ok=True)
H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
NO = Path(r"H:\publications\urban_sust\data_v4_noLC")
OUTA = D_V4 / "analysis" / "noLC"; OUTA.mkdir(parents=True, exist_ok=True)
YEARS = list(range(2016, 2026))
N_SUB = {"A": 13, "B": 9, "C": 15, "D": 3}          # ~proportional to the 254-city climate mix (E: 1 city, skipped)
LE2ET = 86400 / 2.45e6


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace(".py", "").lstrip("0123456789_"), CODE / name)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def subset():
    f = OUTA / "subset.csv"
    if f.exists():
        return pd.read_csv(f).city_id.tolist()
    c = pd.read_csv(D_V4 / "cities_254.csv")
    rng = np.random.default_rng(2026)
    ids = []
    for kg, n in N_SUB.items():
        pool = c[c.KG == kg].city_id.to_numpy()
        ids += list(rng.choice(pool, n, replace=False))
    pd.DataFrame({"city_id": ids}).to_csv(f, index=False)
    return ids


# ------------------------------------------------------------------ train
def train():
    tr = load("07_train_nee.py") if False else None      # 07 runs on import; reimplement the few helpers here
    import xgboost as xgb
    from sklearn.model_selection import GroupKFold
    mon = pd.read_parquet(D_V4 / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
    P = dict(n_estimators=500, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
             tree_method="hist", random_state=42, device="cuda:0")
    mono_gpp = {"EVI2": 1, "shortwave_radiation_W_m2": 1, "net_shortwave_radiation_W_m2": 1,
                **{k: 1 for k in ["SM1_rel", "SM2_rel", "SM3_rel", "SM4_rel", "SMrz_rel", "SMrz_anom", "GLEAM_SMrz_rel",
                                  "GLEAM_SMrz_anom", "GLEAM_S_rel", "GLEAM_S_anom", "GLEAM_S_min_rel", "GLEAM_SMrz_min_rel"]}}
    m38 = json.loads(Path(r"D:\workspace\UFLUX\2_Monthly\UFLUX_monthly_final_meta.json").read_text(encoding="utf-8"))
    f_le = json.loads((D_V4 / "models" / "UFLUX_monthly_LE_meta.json").read_text(encoding="utf-8"))["features"]
    drop = lambda fs: [f for f in fs if f != "IGBP_code"]
    specs = {"GPP": ("GPP_NT", drop(m38["final_sets"]["GPP_NT"]["features"]), mono_gpp),
             "NEE": ("NEE", drop(m38["final_sets"]["GPP_NT"]["features"]), None),
             "LE": ("LE_obs", drop(f_le), None)}
    ids = mon.index.get_level_values("ID").astype(str).to_numpy()
    U = np.array(sorted(pd.unique(ids)))
    fold_of = {s: k for k, (_, te) in enumerate(GroupKFold(n_splits=5).split(U, groups=U)) for s in U[te]}
    fold = np.array([fold_of[s] for s in ids])
    mat = lambda fs, ev: mon[[ev if c == "EVI2" else c for c in fs]].to_numpy(np.float32)
    rows = []
    for name, (target, feats, mono) in specs.items():
        kw = {"monotone_constraints": "(" + ",".join(str(mono.get(c, 0)) for c in feats) + ")"} if mono else {}
        y = mon[target].to_numpy(np.float32); ok = np.isfinite(y)
        Xs, Xg = mat(feats, "EVI2_station"), mat(feats, "EVI2")
        pg = np.full(len(mon), np.nan)
        for k in range(5):
            m = xgb.XGBRegressor(**P, **kw).fit(Xs[ok & (fold != k)], y[ok & (fold != k)])
            te = fold == k; pg[te] = m.predict(Xg[te])
        g = ok & np.isfinite(pg); e = pg[g] - y[g]
        d = pd.DataFrame({"o": y[g], "p": pg[g], "id": ids[g]}); s = d.groupby("id")[["o", "p"]].mean()[d.groupby("id").size() >= 12]
        rows.append({"model": name + "_noLC", "n": int(g.sum()), "R2": 1 - (e ** 2).sum() / ((y[g] - y[g].mean()) ** 2).sum(),
                     "RMSE": float(np.sqrt((e ** 2).mean())), "MBE": float(e.mean()),
                     "R2_site_mean": 1 - ((s.p - s.o) ** 2).sum() / ((s.o - s.o.mean()) ** 2).sum()})
        print(rows[-1], flush=True)
        final = xgb.XGBRegressor(**P, **kw).fit(Xs[ok], y[ok])
        joblib.dump(final, MD / f"{name}_noLC.joblib")
        (MD / f"{name}_noLC.json").write_text(json.dumps({"target": target, "features": feats}, indent=1), encoding="utf-8")
    pd.DataFrame(rows).to_csv(MD / "noLC_cv.csv", index=False)


# ------------------------------------------------------------------ predict
class ETModel:
    def __init__(self, m): self.m = m
    def predict(self, X): return self.m.predict(X) * LE2ET


def predict():
    pred = load("05_predict_city.py")
    bat = load("09b_batch_et.py")                    # for climatology(); its module-level model load is harmless
    mdl = lambda n: (lambda m: (m.set_params(device="cuda", n_jobs=16), m)[1])(joblib.load(MD / f"{n}_noLC.joblib"))
    feats = lambda n: json.loads((MD / f"{n}_noLC.json").read_text(encoding="utf-8"))["features"]
    reco = pred.MODELS["Reco"]
    flux_models = {"GPP": (mdl("GPP"), feats("GPP")), "Reco": reco, "NEE": (mdl("NEE"), feats("NEE"))}
    et_models = {"ET": (ETModel(mdl("LE")), feats("LE"))}
    st = pd.read_csv(D_V4 / "batch_status.csv").drop_duplicates("city_id", keep="last").set_index("city_id")
    (NO / "flux").mkdir(parents=True, exist_ok=True); (NO / "et").mkdir(parents=True, exist_ok=True)
    if not (NO / "hls").exists():                     # junction to the original pulls (read only use)
        subprocess.run(["cmd", "/c", "mklink", "/J", str(NO / "hls"), str(H_ROOT / "hls")], check=True)
    stf = OUTA / "predict_status.csv"
    done = set(pd.read_csv(stf).query("status == 'ok'").city_id) if stf.exists() else set()
    for i, cid in enumerate(subset(), 1):
        if cid in done:
            continue
        t0 = time.time(); status = "ok"
        try:
            coef = (st.loc[cid, "a"], st.loc[cid, "b"]); clim = bat.climatology(cid)
            for y in YEARS:
                pred.MODELS, pred.NB = flux_models, 36
                pred.predict_city_year(str(H_ROOT / "hls"), str(NO / "flux"), cid, y, coef, clim)
                out = NO / "et" / cid / f"{cid}_{y}_et.tif"
                if not out.exists():
                    pred.MODELS, pred.NB = et_models, 12
                    p, _ = pred.predict_city_year(str(H_ROOT / "hls"), str(NO / "et"), cid, y, coef, clim)
                    os.replace(p, out)
            del clim
        except Exception:                                        # noqa: BLE001
            status = "error: " + traceback.format_exc().strip().splitlines()[-1][:200]
        pd.DataFrame([{"city_id": cid, "status": status, "seconds": round(time.time() - t0)}]).to_csv(
            stf, mode="a", header=not stf.exists(), index=False)
        print(f"[{i}/{len(subset())}] {cid}: {status} {time.time() - t0:.0f}s", flush=True)


# ------------------------------------------------------------------ summary (10_city_summary on the noLC maps)
def summary():
    s10 = load("10_city_summary.py")
    s10.H_ROOT = NO; s10.RAS = NO / "summary"; s10.RAS.mkdir(exist_ok=True)
    cities = gpd.read_file(D_V4 / "cities_254.gpkg").set_index("city_id", drop=False)
    names = ["city_class_year", "city_class_period", "city_transition", "city_zone_class", "city_year_met"]
    acc = {n: [] for n in names}
    for cid in subset():
        *tabs, has_et, sec = s10.city(cid, cities.loc[cid])
        for n, r in zip(names, tabs):
            acc[n] += r
        print(cid, f"{sec:.0f}s", flush=True)
    for n in names:
        pd.DataFrame(acc[n]).to_csv(OUTA / f"{n}.csv", index=False)


# ------------------------------------------------------------------ compare
def city_metrics(p):
    a = p[p.period == "all"].copy()
    rows = []
    for cid, d in a.groupby("city_id"):
        km = d.km2.sum(); t = d[d.cls == "trees"]
        r = {"city_id": cid, "tree_area": t.km2.sum() / km}
        for v in ["NEP_ml", "NEP_c"]:
            r[f"tree_pos_{v}"] = t[f"{v}_pos_GgC"].sum() / d[f"{v}_pos_GgC"].sum()
            r[f"{v}_gCm2"] = d[f"{v}_tot_GgC"].sum() * 1e9 / (km * 1e6)
        r["tree_ET"] = t.ET_c_tot_GgC.sum() / d.ET_c_tot_GgC.sum()
        for k in ["grass", "crops", "shrub", "built"]:
            c = d[d.cls == k]
            r[f"{k}_area"] = c.km2.sum() / km
            r[f"{k}_pos_NEP_c"] = c.NEP_c_pos_GgC.sum() / d.NEP_c_pos_GgC.sum()
            r[f"{k}_NEP_c_mean"] = c.NEP_c_tot_GgC.sum() * 1e9 / max(c.km2.sum() * 1e6, 1)
        r["trees_NEP_c_mean"] = t.NEP_c_tot_GgC.sum() * 1e9 / max(t.km2.sum() * 1e6, 1)
        rows.append(r)
    m = pd.DataFrame(rows).set_index("city_id")
    for v in ["NEP_ml", "NEP_c"]:
        m[f"ratio_{v}"] = m[f"tree_pos_{v}"] / m.tree_area
    m["cw_trees"] = m.tree_pos_NEP_c / m.tree_ET
    return m


def compare():
    ids = subset()
    base = pd.read_csv(D_V4 / "analysis" / "city_class_period.csv"); base = base[base.city_id.isin(ids)]
    nolc = pd.read_csv(OUTA / "city_class_period.csv")
    b, n = city_metrics(base), city_metrics(nolc)
    from scipy import stats
    out = []; P = lambda *x: out.append(" ".join(str(i) for i in x))
    cv = pd.read_csv(MD / "noLC_cv.csv"); P("== leave-site-out CV without land cover (product EVI2)\n", cv.round(3).to_string(index=False))
    P(f"\n== {len(ids)} cities, with LC (v4) vs without LC")
    for k, lab in [("ratio_NEP_c", "tree posNEP/area ratio (NEP_c)"), ("ratio_NEP_ml", "tree posNEP/area ratio (NEP_ml)"),
                   ("cw_trees", "tree posNEP/ET share ratio"), ("NEP_c_gCm2", "city NEP_c g/m2"), ("NEP_ml_gCm2", "city NEP_ml g/m2"),
                   ("trees_NEP_c_mean", "trees mean NEP_c"), ("grass_NEP_c_mean", "grass mean NEP_c"),
                   ("crops_NEP_c_mean", "crops mean NEP_c"), ("built_NEP_c_mean", "built mean NEP_c")]:
        x, y = b[k], n[k]; ok = np.isfinite(x) & np.isfinite(y)
        extra = ""
        if k.startswith("ratio") or k == "cw_trees":
            sel = b.tree_area >= 0.01
            extra = f"; >1 with LC {(x[sel] > 1).sum()}/{sel.sum()}, without {(y[sel] > 1).sum()}/{sel.sum()}"
        P(f"{lab}: median {x.median():.2f} -> {y.median():.2f}; rank rho {stats.spearmanr(x[ok], y[ok])[0]:.2f}{extra}")
    j = b.add_suffix("_LC").join(n.add_suffix("_noLC")); j.to_csv(OUTA / "compare_city.csv")
    txt = "\n".join(out); print(txt); (OUTA / "compare_print.txt").write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    {"train": train, "predict": predict, "summary": summary, "compare": compare}[sys.argv[1]]()
