r"""v4 step 40: independent evaluation at tree-dominated urban and peri-urban eddy-covariance towers (v15).

The 20 urban towers of step 11 are turfgrass, cropland or mixed urban fabric. Here the 30-m pipeline is run at the
FLUXNET Shuttle forest towers that lie inside, or within 10 km of, one of the 254 urban-centre polygons and have
flux data in 2016-2025:
  JP-Fmt  Field Museum Tama Hills (Tokyo, inside the urban centre), MF  - not in the training table
  JP-Yms  Yamashiro (7.8 km from the Osaka urban centre), DBF          - not in the training table
  CN-BeO  Beijing Olympic Forest Park (inside the Beijing urban centre), MF - in training -> held out here
  KR-Kw1  Gwangneung coniferous (2.8 km from Seoul), ENF              - in training -> held out here
  KR-Kw2  Gwangneung deciduous (2.6 km from Seoul), DBF               - in training -> held out here
(HK-MPM, a mangrove, and the wetland/cropland sites near Vancouver, San Francisco, Washington, Osaka and Shijiazhuang
are not tree-dominated urban vegetation and are not used.)

The GPP, NEE and LE models are refitted exactly as in steps 07/07b (same table, features, monotone constraints and
XGBoost settings) without the three training towers, so all five towers are outside the training data. Observed monthly
NEE and ET come from the same Shuttle daily file and quality rules as the training table (NEE_JOINTUNC < 3; LE QC >= 0.8;
>= 20 days per month); JP-Fmt has no LE_CORR, so LE_F_MDS is used there.

  python 40_tree_towers.py train     -> data/v4/models/holdout_trees/
  python 40_tree_towers.py run       -> H:/publications/urban_sust/data_v4/towers_trees/{hls,flux,et}/<id>/  (resumable)
  python 40_tree_towers.py validate  -> data/v4/analysis/v15/tree_tower_{monthly,metrics,sites}.csv + print
"""
import importlib.util, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, joblib, rasterio
from shapely.geometry import box

CODE = Path(__file__).parent
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
MD = D_V4 / "models" / "holdout_trees"; MD.mkdir(parents=True, exist_ok=True)
T_ROOT = Path(r"H:\publications\urban_sust\data_v4\towers_trees")
OUT = D_V4 / "analysis" / "v15"; OUT.mkdir(parents=True, exist_ok=True)
DAILY = Path(r"D:\workspace\UFLUX\0_Data\EC\fluxnet_shuttle_daily_all.csv.gz")      # read only
YEARS = list(range(2016, 2026))
HALF = 0.01
HOLD = ["CN-BeO", "KR-Kw1", "KR-Kw2"]
SITES = pd.DataFrame([
    ("JP-Fmt", "Field Museum Tama Hills", "Tokyo", "MF", 35.638744, 139.37975, "inside"),
    ("JP-Yms", "Yamashiro", "Osaka", "DBF", 34.79028, 135.84094, "7.8 km"),
    ("CN-BeO", "Beijing Olympic Forest Park", "Beijing", "MF", 40.02621, 116.39143, "inside"),
    ("KR-Kw1", "Gwangneung coniferous", "Seoul", "ENF", 37.74843, 127.16261, "2.8 km"),
    ("KR-Kw2", "Gwangneung deciduous", "Seoul", "DBF", 37.74869, 127.14888, "2.6 km")],
    columns=["site", "name", "city", "igbp", "latitude", "longitude", "urban_centre"])
LE2ET = 86400 / 2.45e6


def load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, CODE / name)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


# ------------------------------------------------------------------ train (07/07b settings, HOLD sites removed)
def train():
    import xgboost as xgb
    mon = pd.read_parquet(D_V4 / "site_training" / "fluxnet_monthly_features_v35rules.parquet")
    ids = mon.index.get_level_values("ID").astype(str)
    print("site-months removed:", {s: int((ids == s).sum()) for s in HOLD})
    mon = mon[~ids.isin(HOLD)]
    P = dict(n_estimators=500, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
             tree_method="hist", random_state=42, device="cuda:0")
    mono = {"EVI2": 1, "shortwave_radiation_W_m2": 1, "net_shortwave_radiation_W_m2": 1,
            **{k: 1 for k in ["SM1_rel", "SM2_rel", "SM3_rel", "SM4_rel", "SMrz_rel", "SMrz_anom", "GLEAM_SMrz_rel",
                              "GLEAM_SMrz_anom", "GLEAM_S_rel", "GLEAM_S_anom", "GLEAM_S_min_rel", "GLEAM_SMrz_min_rel"]}}
    m38 = json.loads(Path(r"D:\workspace\UFLUX\2_Monthly\UFLUX_monthly_final_meta.json").read_text(encoding="utf-8"))
    f_nee = json.loads((D_V4 / "models" / "UFLUX_monthly_NEE_meta.json").read_text(encoding="utf-8"))["features"]
    f_le = json.loads((D_V4 / "models" / "UFLUX_monthly_LE_meta.json").read_text(encoding="utf-8"))["features"]
    specs = {"GPP": ("GPP_NT", m38["final_sets"]["GPP_NT"]["features"], mono), "NEE": ("NEE", f_nee, None),
             "LE": ("LE_obs", f_le, None)}
    for name, (target, feats, mo) in specs.items():
        kw = {"monotone_constraints": "(" + ",".join(str(mo.get(c, 0)) for c in feats) + ")"} if mo else {}
        y = mon[target].to_numpy(np.float32); ok = np.isfinite(y)
        X = mon[["EVI2_station" if c == "EVI2" else c for c in feats]].to_numpy(np.float32)
        joblib.dump(xgb.XGBRegressor(**P, **kw).fit(X[ok], y[ok]), MD / f"{name}.joblib")
        (MD / f"{name}.json").write_text(json.dumps({"target": target, "features": feats, "n": int(ok.sum()),
                                                     "held_out": HOLD}, indent=1), encoding="utf-8")
        print(name, "fitted on", int(ok.sum()), "site-months", flush=True)


# ------------------------------------------------------------------ pull, met, predict
def towers():
    t = SITES.copy(); t["city_id"] = "TT_" + t.site.str.replace("-", "_")
    return gpd.GeoDataFrame(t, geometry=[box(x - HALF / np.cos(np.radians(y)), y - HALF, x + HALF / np.cos(np.radians(y)),
                                             y + HALF) for x, y in zip(t.longitude, t.latitude)], crs="EPSG:4326")


class ETModel:
    def __init__(self, m): self.m = m
    def predict(self, X): return self.m.predict(X) * LE2ET


def run():
    g = towers(); T_ROOT.mkdir(parents=True, exist_ok=True)
    gp = D_V4 / "towers_trees.gpkg"; g.to_file(gp, driver="GPKG")
    st = pd.read_csv(D_V4 / "batch_status.csv").drop_duplicates("city_id", keep="last")
    cities = gpd.read_file(D_V4 / "cities_254.gpkg")
    coef = {}
    for r in g.itertuples():                                       # harmonisation as in 11a
        hit = cities[cities.geometry.contains(r.geometry.centroid)]
        if len(hit) and hit.city_id.iloc[0] in set(st.city_id):
            s = st.set_index("city_id").loc[hit.city_id.iloc[0]]; coef[r.city_id] = (s.a, s.b, hit.city_id.iloc[0])
        else:
            coef[r.city_id] = (st.a.median(), st.b.median(), "median_of_cities")
    pd.DataFrame([(k, *v) for k, v in coef.items()], columns=["tower", "a", "b", "source"]).to_csv(
        OUT / "tree_tower_harmonisation.csv", index=False)
    pull = load("02_pull_hls_evi2.py", "pull")
    with ThreadPoolExecutor(pull.N_WORKERS) as pool:
        for r in g.itertuples():
            for y in YEARS:
                if not (T_ROOT / "hls" / r.city_id / f"{r.city_id}_{y}.tif").exists():
                    pull.pull_city_year(r, y, str(T_ROOT / "hls"), pool)
            print("pulled", r.city_id, flush=True)
    met = load("04_city_met_features.py", "met")
    met.CITIES = str(gp); met.OUT = D_V4 / "met_towers_trees"; met.OUT.mkdir(exist_ok=True)
    if not all((met.OUT / f"{c}.parquet").exists() for c in g.city_id):
        met.main()
    b09 = load("09b_batch_et.py", "b09"); b09.PULL_DIR = T_ROOT / "hls"
    pred = load("05_predict_city.py", "full"); pred.MET_DIR = met.OUT
    mdl = lambda n: (lambda m: (m.set_params(device="cuda", n_jobs=16), m)[1])(joblib.load(MD / f"{n}.joblib"))
    feats = lambda n: json.loads((MD / f"{n}.json").read_text(encoding="utf-8"))["features"]
    flux_models = {"GPP": (mdl("GPP"), feats("GPP")), "Reco": pred.MODELS["Reco"], "NEE": (mdl("NEE"), feats("NEE"))}
    et_models = {"ET": (ETModel(mdl("LE")), feats("LE"))}
    for r in g.itertuples():
        cid = r.city_id; cf = coef[cid][:2]; clim = b09.climatology(cid)
        for y in YEARS:
            if not (T_ROOT / "flux" / cid / f"{cid}_{y}_flux.tif").exists():
                pred.MODELS, pred.NB = flux_models, 36
                pred.predict_city_year(str(T_ROOT / "hls"), str(T_ROOT / "flux"), cid, y, cf, clim)
            out = T_ROOT / "et" / cid / f"{cid}_{y}_et.tif"
            if not out.exists():
                pred.MODELS, pred.NB = et_models, 12
                p, _ = pred.predict_city_year(str(T_ROOT / "hls"), str(T_ROOT / "et"), cid, y, cf, clim)
                p.replace(out)
        print("predicted", cid, flush=True)


# ------------------------------------------------------------------ validate
def obs_monthly():
    cols = ["ID", "time", "NEE", "NEE_JOINTUNC", "GPP_NT", "GPP_DT", "LE_CORR", "LE_F_MDS", "LE_F_MDS_QC"]
    d = pd.read_csv(DAILY, usecols=cols, parse_dates=["time"])
    d = d[d.ID.isin(SITES.site) & (d.time >= "2016-01-01")].copy()
    d["month"] = d.time.dt.to_period("M")
    nee = d.NEE.where(d.NEE_JOINTUNC < 3)
    le = d.LE_CORR.where(d.LE_F_MDS_QC >= 0.8)
    le = le.where(d.ID != "JP-Fmt", d.LE_F_MDS.where(d.LE_F_MDS_QC >= 0.8))
    gpp = d.GPP_NT.where(d.GPP_NT.notna(), d.GPP_DT).where(d.NEE_JOINTUNC < 3)
    out = []
    for name, s in [("NEE", nee), ("ET", le * LE2ET), ("GPP", gpp)]:
        g = s.groupby([d.ID, d.month])
        out.append(g.mean().where(g.count() >= 20).rename(name))
    return pd.concat(out, axis=1).dropna(how="all")


def main_validate():
    b11 = load("11b_tower_validation.py", "b11")
    b11.T_ROOT = T_ROOT
    b11.D_V4 = D_V4
    ob = obs_monthly()
    g = towers()
    allm, rows = [], []
    for t in g.itertuples():
        o = ob.loc[t.site] if t.site in ob.index.get_level_values(0) else None
        if o is None:
            print(t.site, "no observations"); continue
        for R in (250, 500, 1000):
            md = b11.model_monthly(t.city_id, t.latitude, t.longitude, R)
            j = o.join(md, how="inner")
            # 11b.level_shift reads the met table from met_towers; point it at the tree-tower table
            met_dir = D_V4 / "met_towers"
            src = D_V4 / "met_towers_trees" / f"{t.city_id}.parquet"
            dst = met_dir / f"{t.city_id}.parquet"
            if not dst.exists():
                dst.write_bytes(src.read_bytes())
            shift = b11.level_shift(t.city_id, t.latitude, t.longitude, R)
            j["NEE_c_mod"] = j.NEE_mod - shift / 365
            j = j.assign(site=t.site, radius=R, shift=shift)
            allm.append(j.reset_index())
            for v in ["NEE", "ET", "GPP"]:
                vm = "NEE_c_mod" if v == "NEE" else f"{v}_mod"
                rows.append({"site": t.site, "radius": R, "var": v, **b11.metrics(j[v].to_numpy(float), j[vm].to_numpy(float)),
                             "frac_trees": j.frac_trees.mean(), "frac_built": j.frac_built.mean()})
            rows.append({"site": t.site, "radius": R, "var": "NEE_ml",
                         **b11.metrics(j.NEE.to_numpy(float), j.NEE_mod.to_numpy(float))})
        print(t.site, "months", len(o), flush=True)
    M = pd.concat(allm, ignore_index=True); M.to_csv(OUT / "tree_tower_monthly.csv", index=False)
    T = pd.DataFrame(rows); T.to_csv(OUT / "tree_tower_metrics.csv", index=False)
    # site summary at 500 m: annual NEP (g C m-2 yr-1) over matched months, plus pooled and site-mean statistics
    d = M[M.radius == 500].dropna(subset=["NEE", "NEE_c_mod"])
    s = d.groupby("site").agg(months=("NEE", "size"), obs_NEP=("NEE", "mean"), mod_NEP_c=("NEE_c_mod", "mean"),
                              mod_NEP_ml=("NEE_mod", "mean"), frac_trees=("frac_trees", "mean"),
                              frac_built=("frac_built", "mean"))
    for c in ["obs_NEP", "mod_NEP_c", "mod_NEP_ml"]:
        s[c] = -s[c] * 365
    s["bias_NEP_c"] = s.mod_NEP_c - s.obs_NEP
    s["r_monthly"] = d.groupby("site").apply(lambda x: np.corrcoef(x.NEE, x.NEE_c_mod)[0, 1])
    e = M[M.radius == 500].dropna(subset=["ET", "ET_mod"])
    s["ET_months"] = e.groupby("site").size()
    s["obs_ET"] = e.groupby("site").ET.mean() * 365; s["mod_ET"] = e.groupby("site").ET_mod.mean() * 365
    s["r_ET"] = e.groupby("site").apply(lambda x: np.corrcoef(x.ET, x.ET_mod)[0, 1])
    s = SITES.set_index("site")[["city", "igbp", "urban_centre"]].join(s)
    s.to_csv(OUT / "tree_tower_sites.csv")
    pd.set_option("display.width", 250)
    print(s.round(2).to_string())
    for R in (250, 500, 1000):
        x = M[M.radius == R].dropna(subset=["NEE", "NEE_c_mod"])
        sm = x.groupby("site")[["NEE", "NEE_c_mod"]].mean()
        an = x.NEE - x.groupby("site").NEE.transform("mean"); am = x.NEE_c_mod - x.groupby("site").NEE_c_mod.transform("mean")
        ex = M[M.radius == R].dropna(subset=["ET", "ET_mod"])
        print(f"R={R}: NEE months {len(x)}, pooled r {np.corrcoef(x.NEE, x.NEE_c_mod)[0, 1]:.2f}, within-site r "
              f"{np.corrcoef(an, am)[0, 1]:.2f}, site-mean r {np.corrcoef(sm.NEE, sm.NEE_c_mod)[0, 1]:.2f}, "
              f"median site bias {(sm.NEE_c_mod - sm.NEE).median():.2f} g C m-2 d-1; "
              f"ET months {len(ex)}, pooled r {np.corrcoef(ex.ET, ex.ET_mod)[0, 1]:.2f}, bias {(ex.ET_mod - ex.ET).mean():.2f}")


if __name__ == "__main__":
    {"train": train, "run": run, "validate": main_validate}[sys.argv[1]]()
