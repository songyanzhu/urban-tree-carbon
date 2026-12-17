"""v4 step 4: UFLUX v3.8 non-EVI2 features for every 0.05 deg cell that touches a city, 2016-01 .. 2025-12.

All UFLUX v3.8 drivers except EVI2 and land cover are >= 0.05 deg (ERA5-Land 0.1, GLEAM 0.1, Koppen 1/12, DEM 1/6,
SoilGrids 0.1), so at 30 m they are constant inside a 0.05 deg cell. This step reads each global month once and
stores per-city tables (cell x month x feature); the 30 m prediction then only adds pixel EVI2 and IGBP.
Feature code is copied from UFLUX_model_dev-v3.8.ipynb cells C1-C7 (read-only source; formulas must stay identical).

Output: data/v4/met/<city_id>.parquet  (columns: row05, col05, year, month, <features>) + MCD12Q1 IGBP per cell-year.
"""
import os, json, time
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio

ROOT = Path(r"D:\workspace\UFLUX")                    # read only
GRID = ROOT / "0_Data" / "Grid"
FEAT_DIR = GRID / "_uflux_monthly_features"
ERA_DIR = GRID / "ERA5_Land_monthly_01deg_2001_2025"
SL_DIR = GRID / "ERA5_Land_monthly_soil_layers_2_4_01deg_2001_2025"
HV_DIR = GRID / "ERA5_Land_monthly_heat_vpd_pet_01deg_2001_2025"
LC_DIR = GRID / "MODIS_LC_Type1_005deg_2001_2025"
KOPPEN_TIF = GRID / "Beck_KG_V1" / "Beck_KG_V1_present_0p083.tif"
DEM_TIF = GRID / "WORLD_DEM-UCDAVIS" / "wc2.1_10m_elev.tif"
SOIL_DIR = GRID / "SoilGrids_2_0_global_01deg"
OUT = Path(r"D:\publications\urban_sust\data\v4\met"); OUT.mkdir(parents=True, exist_ok=True)
CITIES = r"D:\publications\urban_sust\data\v4\cities_254.gpkg"

MONTHS = pd.period_range("2001-01", "2025-12", freq="M")         # index space of the precomputed water features
NM = len(MONTHS)
DAYS_IN_MONTH = MONTHS.days_in_month.to_numpy().astype(np.float32)
MID_DOY = (MONTHS.start_time + pd.to_timedelta((DAYS_IN_MONTH - 1) / 2, unit="D")).dayofyear.to_numpy()
USE = [t for t, p in enumerate(MONTHS) if p.year >= 2016]
LC_LAST_FULL = 2024

ERA_NAMES = [b["name"] for b in json.loads((ERA_DIR / "variables.json").read_text())["bands"]]
ERA_IDX = {n: i + 1 for i, n in enumerate(ERA_NAMES)}
HV_BANDS = ["tmax_days_gt30", "tmax_days_gt35", "tmax_month_max_C", "vpd_days_gt20", "vpd_days_gt30",
            "vpd_month_max_hPa", "vpdmax_month_mean_hPa", "pet_mm_day"]
ERA_FEATS = ["SM1_rel", "SM2_rel", "SM3_rel", "SM4_rel", "SMrz_anom"]
GLEAM_FEATS = ["GLEAM_SMrz_rel", "GLEAM_S_rel", "GLEAM_S_anom"]


def era_path(y, m): return ERA_DIR / str(y) / f"{m:02d}" / f"ERA5_Land_{y}_{m:02d}_GLOBAL_01deg_dailyStats_monthMean.tif"
def hv_path(y, m): return HV_DIR / str(y) / f"ERA5_Land_{y}_{m:02d}_GLOBAL_01deg_heat_vpd_pet.tif"
def lc_path(y): y = min(y, LC_LAST_FULL); return LC_DIR / str(y) / f"MODIS_LC_Type1_{y}_GLOBAL_005deg.tif"


def read_bands(path, idx, nodata_extra=(-9999,)):
    with rasterio.open(path) as src:
        a = src.read(idx).astype(np.float32); nod = src.nodata
    if nod is not None: a[a == nod] = np.nan
    for v in nodata_extra: a[a == v] = np.nan
    return a


def rowcol(transform, lats, lons, shape):
    inv = ~transform
    cols = np.floor(inv.a * lons + inv.c).astype(np.int64)
    rows = np.floor(inv.e * lats + inv.f).astype(np.int64)
    return np.clip(rows, 0, shape[0] - 1), np.clip(cols, 0, shape[1] - 1)


def sat_vp_hpa(t): return 6.1078 * np.exp(17.27 * t / (t + 237.3))


def rn_fao56(nsw, sw, tmax, tmin, tdew, lat_deg, doy, z):        # identical to v3.8 C2
    sigma = 4.903e-9
    ea = 0.6108 * np.exp(17.27 * tdew / (tdew + 237.3))
    phi = np.radians(lat_deg)
    dr = 1 + 0.033 * np.cos(2 * np.pi * doy / 365)
    dec = 0.409 * np.sin(2 * np.pi * doy / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(dec), -1, 1))
    Ra = 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(phi) * np.sin(dec) + np.cos(phi) * np.cos(dec) * np.sin(ws))
    Rso = (0.75 + 2e-5 * np.nan_to_num(z)) * Ra
    ratio = np.where(Rso > 0.1, np.clip(sw * 0.0864 / np.where(Rso > 0.1, Rso, 1), 0.3, 1.0), 0.5)
    Rnl = sigma * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2 \
        * (0.34 - 0.14 * np.sqrt(np.clip(ea, 0, None))) * (1.35 * ratio - 0.35)
    return nsw - Rnl / 0.0864


def main():
    t0 = time.time()
    # 0.05 deg grid: global, origin (-180, 90)
    SHAPE05 = (3600, 7200)
    cities = gpd.read_file(CITIES)
    cells = []                                           # (city_id, row05, col05) for every cell touching the bbox
    for r in cities.itertuples():
        minx, miny, maxx, maxy = r.geometry.bounds
        c0, c1 = int(np.floor((minx + 180) / 0.05)), int(np.floor((maxx + 180) / 0.05))
        r0, r1 = int(np.floor((90 - maxy) / 0.05)), int(np.floor((90 - miny) / 0.05))
        rr, cc = np.meshgrid(np.arange(r0, r1 + 1), np.arange(c0, c1 + 1), indexing="ij")
        cells.append(pd.DataFrame({"city_id": r.city_id, "row05": rr.ravel(), "col05": cc.ravel()}))
    cells = pd.concat(cells, ignore_index=True)
    iy, ix = cells.row05.to_numpy(), cells.col05.to_numpy()
    lat = 90 - 0.05 * (iy + 0.5); lon = -180 + 0.05 * (ix + 0.5)
    print(f"{len(cities)} cities, {len(cells):,} cells")

    with rasterio.open(era_path(2018, 1)) as s: T01, SH01 = s.transform, (s.height, s.width)
    er, ec = rowcol(T01, lat, lon, SH01)
    g = json.loads((FEAT_DIR / "gleam_grid.json").read_text())
    TG = rasterio.transform.from_origin(g["lon0"] - g["res"] / 2, g["lat0"] + g["res"] / 2, g["res"], g["res"])
    gr, gc = rowcol(TG, lat, lon, tuple(g["shape"]))
    with rasterio.open(KOPPEN_TIF) as s:
        k = s.read(1).astype(np.float32); r_, c_ = rowcol(s.transform, lat, lon, k.shape)
    kop = k[r_, c_]; kop[~(kop > 0)] = np.nan
    with rasterio.open(DEM_TIF) as s:
        d = s.read(1).astype(np.float32)
        if s.nodata is not None: d[d == s.nodata] = np.nan
        r_, c_ = rowcol(s.transform, lat, lon, d.shape)
    d[d < -1000] = np.nan; dem = d[r_, c_]
    SOIL_W = np.array([5, 10, 15, 30, 40, 0], np.float32)
    soil = {}
    for v in ["sand", "clay"]:
        a = read_bands(SOIL_DIR / f"soilgrids_2_0_{v}_mean_global_01deg.tif", list(range(1, 7)))
        soil[f"{v}_0_100cm"] = (np.tensordot(SOIL_W, a, axes=1) / SOIL_W.sum())[er, ec]
    del k, d, a
    era_feat = np.load(FEAT_DIR / "ERA5_water_features.npy", mmap_mode="r")
    gleam_feat = np.load(FEAT_DIR / "GLEAM_water_features.npy", mmap_mode="r")

    bands = {"temperature_2m": "T", "temperature_2m_min": "Tmin", "temperature_2m_max": "Tmax",
             "dewpoint_temperature_2m": "Td", "soil_temperature_level_1": "Ts", "total_precipitation_sum": "P",
             "surface_solar_radiation_downwards_sum": "SW", "surface_net_solar_radiation_sum": "NSW"}
    parts, lc = [], {}
    for t in USE:
        y, m = MONTHS[t].year, MONTHS[t].month
        if y not in lc:
            lc[y] = read_bands(lc_path(y), [1], nodata_extra=(255,))[0][iy, ix]
        e = read_bands(era_path(y, m), [ERA_IDX[b] for b in bands])
        E = {kk: e[i][er, ec] for i, kk in enumerate(bands.values())}
        F = {"year": np.full(len(iy), y, np.int16), "month": np.full(len(iy), m, np.int8)}
        F["temperature_2m_C"] = E["T"] - 273.15
        F["temperature_2m_min_C"] = E["Tmin"] - 273.15
        F["temperature_2m_max_C"] = E["Tmax"] - 273.15
        td = E["Td"] - 273.15
        F["soil_temperature_level_1_C"] = E["Ts"] - 273.15
        F["precipitation_mm_day"] = E["P"] * 1000.0
        F["shortwave_radiation_W_m2"] = E["SW"] / 86400.0
        F["net_shortwave_radiation_W_m2"] = E["NSW"] / 86400.0
        F["VPD_hPa"] = np.clip(sat_vp_hpa(F["temperature_2m_C"]) - sat_vp_hpa(td), 0, None)
        F["DEM_m"] = dem
        F["Rn_fao"] = rn_fao56(F["net_shortwave_radiation_W_m2"], F["shortwave_radiation_W_m2"],
                               F["temperature_2m_max_C"], F["temperature_2m_min_C"], td, lat, MID_DOY[t], dem)
        h = read_bands(hv_path(y, m), list(range(1, len(HV_BANDS) + 1)))
        for i, b in enumerate(HV_BANDS): F[b] = h[i][er, ec]
        ef = np.asarray(era_feat[t], np.float32)
        for i, name in enumerate(ERA_FEATS): F[name] = ef[er, ec, i]
        gf = np.asarray(gleam_feat[t], np.float32)
        for i, name in enumerate(GLEAM_FEATS): F[name] = gf[gr, gc, i]
        F["KOPPEN_code"] = kop
        F.update(soil)
        F["month_sin"] = np.full(len(iy), np.sin(2 * np.pi * (m - 0.5) / 12), np.float32)
        F["month_cos"] = np.full(len(iy), np.cos(2 * np.pi * (m - 0.5) / 12), np.float32)
        F["IGBP_modis"] = lc[y]
        df = pd.DataFrame({kk: (v.astype(np.float32) if v.dtype.kind == "f" else v) for kk, v in F.items()})
        df.insert(0, "col05", ix.astype(np.int32)); df.insert(0, "row05", iy.astype(np.int32))
        df.insert(0, "city_id", cells.city_id.to_numpy())
        parts.append(df)
        del e, E, h, ef, gf
        print(f"{y}-{m:02d} done, {time.time() - t0:.0f}s", flush=True)
    allm = pd.concat(parts, ignore_index=True)
    for cid, d in allm.groupby("city_id", sort=False):
        d.drop(columns="city_id").to_parquet(OUT / f"{cid}.parquet", index=False)
    print(f"wrote {allm.city_id.nunique()} city tables, {len(allm):,} rows, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
