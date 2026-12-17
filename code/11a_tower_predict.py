r"""v4 step 11a: run the same 30 m pipeline (02 pull -> 04 met -> 05 GPP/Reco/NEE + 09b ET) on a 2 km box around each
urban eddy-covariance tower, so the towers can validate the city maps (11b).

Towers (local data, nothing downloaded): INFLUX Indianapolis (Horne et al. 2025), ICOS Cities Paris/Munich/Zurich,
ICOS DE-BeR Berlin, AmeriFlux US-MWS/US-MWU (Michigan), Muenster DEHsb/DEStr.
EVI2 harmonisation: the coefficient of the 254-city run if the tower lies in a city bbox, else the median of all cities
(a 2 km box has too few 0.05 deg cells to fit its own). Outputs on H: data_v4/towers/{hls,flux,et}/<tower>/...
"""
import importlib.util, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import box

CODE = Path(__file__).parent
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
T_ROOT = Path(r"H:\publications\urban_sust\data_v4\towers")
YEARS = list(range(2016, 2026))
HALF = 0.01                                                   # box half-width in degrees (~1.1 km N-S)


def load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, CODE / name)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def towers():
    c = pd.read_csv(r"D:\workspace\UFLUX\0_Data\Urban EC HH\site_coordinates.csv")
    c = c[~c.site.isin(["US-INF", "US-IND-SPLIT"])][["network", "site", "latitude", "longitude"]]
    extra = pd.DataFrame([
        ("ICOS", "DE-BeR", 52.4572, 13.3156),                 # Berlin Rothenburgstrasse (ICOS ETC station page)
        ("AmeriFlux", "US-MWS", 42.7293, -84.4737), ("AmeriFlux", "US-MWU", 42.3228, -85.1871),   # BIF files
        # the two Muenster towers (operator-supplied) were appended here; their coordinates are not distributed
        ],
        columns=c.columns)
    t = pd.concat([c, extra], ignore_index=True)
    t["city_id"] = t.site.str.replace("-", "_")
    g = gpd.GeoDataFrame(t, geometry=[box(x - HALF / np.cos(np.radians(y)), y - HALF, x + HALF / np.cos(np.radians(y)), y + HALF)
                                      for x, y in zip(t.longitude, t.latitude)], crs="EPSG:4326")
    return g


def main():
    g = towers()
    T_ROOT.mkdir(parents=True, exist_ok=True)
    gp = D_V4 / "towers.gpkg"; g.to_file(gp, driver="GPKG")
    # harmonisation coefficient
    st = pd.read_csv(D_V4 / "batch_status.csv").drop_duplicates("city_id", keep="last")
    cities = gpd.read_file(D_V4 / "cities_254.gpkg")
    med = (st.a.median(), st.b.median())
    coef = {}
    for r in g.itertuples():
        hit = cities[cities.geometry.contains(r.geometry.centroid)]
        if len(hit) and hit.city_id.iloc[0] in set(st.city_id):
            s = st.set_index("city_id").loc[hit.city_id.iloc[0]]; coef[r.city_id] = (s.a, s.b, hit.city_id.iloc[0])
        else:
            coef[r.city_id] = (*med, "median_of_cities")
    pd.DataFrame([(k, *v) for k, v in coef.items()], columns=["tower", "a", "b", "source"]).to_csv(D_V4 / "towers_harmonisation.csv", index=False)
    print(pd.read_csv(D_V4 / "towers_harmonisation.csv").to_string())
    # 1) pull
    pull = load("02_pull_hls_evi2.py", "pull")
    with ThreadPoolExecutor(pull.N_WORKERS) as pool:
        for r in g.itertuples():
            for y in YEARS:
                pull.pull_city_year(r, y, str(T_ROOT / "hls"), pool)
            print("pulled", r.city_id, flush=True)
    # 2) met (04 with the tower boxes instead of the cities)
    met = load("04_city_met_features.py", "met")
    met.CITIES = str(gp); met.OUT = D_V4 / "met_towers"; met.OUT.mkdir(exist_ok=True)
    if not all((met.OUT / f"{c}.parquet").exists() for c in g.city_id):
        met.main()
    # 3) predict GPP/Reco/NEE and ET
    b09 = load("09b_batch_et.py", "b09")                       # its pred instance is patched to ET only
    b09.PULL_DIR = T_ROOT / "hls"
    full = load("05_predict_city.py", "full")
    for P in (full, b09.pred):
        P.MET_DIR = met.OUT
    for r in g.itertuples():
        cid = r.city_id; cf = coef[cid][:2]
        clim = b09.climatology(cid)
        for y in YEARS:
            full.predict_city_year(str(T_ROOT / "hls"), str(T_ROOT / "flux"), cid, y, cf, clim)
            out = T_ROOT / "et" / cid / f"{cid}_{y}_et.tif"
            if not out.exists():
                p, _ = b09.pred.predict_city_year(str(T_ROOT / "hls"), str(T_ROOT / "et"), cid, y, cf, clim)
                p.replace(out)
        print("predicted", cid, flush=True)


if __name__ == "__main__":
    main()
