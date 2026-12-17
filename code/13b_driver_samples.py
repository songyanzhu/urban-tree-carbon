"""v4 step 13b: pixel samples for the driver (predictor-importance) analysis, as v5 Methods 'Predictor importance
and efficiency-ratio ablation', on the v4 data.

Per city: up to N_SAMPLE random 30 m pixels with a valid 2016-2025 NEP_c (summary raster of 10_city_summary).
Columns
  targets   NEP_c, NEP_ml (g C m-2 yr-1, 2016-2025 mean), Rw = ET_c / P_imerg
  biophys   EVI (mean of valid monthly HLS EVI2 2016-2025), EVImax (mean annual max), cls (DW mode all years),
            cls_p1, cls_p2, lucc (1 if p1 mode != p2 mode)
  climate   (2016-2025 mean of the 0.05 deg cell) T (C), Tsoil, VPD (hPa), SW (W m-2), Rn (Rn_fao), SM (SM1_rel),
            P (IMERG mm yr-1), Patm (Pa, from DEM), LUE_th (g C mol-1 photon), IWUE_th (umol mol-1), both GPP-free
            P-model (Wang et al. 2017; C3, ca = 415 ppm)
  apparent  GPP, ET_c, WUE = GPP / ET_c (g C mm-1, clipped 0-10), LUE = GPP / PAR (g C MJ-1, PAR = 0.45 SW)
Output data/v4/drivers/<city>.parquet. Resumable; status data/v4/driver_status.csv.
"""
import sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, rasterio

H_ROOT = Path(r"H:\publications\urban_sust\data_v4")
D_V4 = Path(r"D:\publications\urban_sust\data\v4")
OUT = D_V4 / "drivers"; OUT.mkdir(exist_ok=True)
STATUS = D_V4 / "driver_status.csv"
YEARS = list(range(2016, 2026))
NODATA = -32768
N_SAMPLE = 20000
N_WORKERS = 3


def pmodel(T, vpd_hpa, patm):
    """GPP-free theoretical C3 LUE (g C mol-1) and IWUE (umol mol-1) after Wang et al. 2017 / Stocker et al. 2020"""
    R, Tk, T0 = 8.3145, T + 273.15, 298.15
    arr = lambda Ha: np.exp(Ha * (Tk - T0) / (T0 * R * Tk))
    gs = 4.332 * patm / 101325 * arr(37830)
    K = 39.97 * arr(79430) * (1 + 0.209476 * patm / (27480 * arr(36380)))
    vis = lambda t: np.exp(-3.7188 + 578.919 / (-137.546 + t))
    eta = vis(Tk) / vis(T0)
    ca = 415e-6 * patm
    D = np.maximum(vpd_hpa * 100, 1.0)
    xi = np.sqrt(146 * (K + gs) / (1.6 * eta))
    chi = gs / ca + (1 - gs / ca) * xi / (xi + np.sqrt(D))
    ci = chi * ca
    m = (ci - gs) / (ci + 2 * gs)
    phi0 = 0.081785 * np.clip(0.352 + 0.022 * T - 0.00034 * T ** 2, 0, None)
    lue = phi0 * m * np.sqrt(np.clip(1 - (0.41 / m) ** (2 / 3), 0, None)) * 12.0107
    iwue = ca * (1 - chi) / 1.6 / patm * 1e6
    return lue, iwue


def one(cid):
    t0 = time.time()
    with rasterio.open(H_ROOT / "summary" / f"{cid}_summary.tif") as s:
        tr = s.transform; H, W = s.height, s.width
        sm = {n: s.read(i + 1) for i, n in enumerate(s.descriptions)}
    ok = np.flatnonzero(sm["NEP_c_all"].ravel() != NODATA)
    rng = np.random.default_rng(abs(hash(cid)) % 2 ** 32)
    idx = np.sort(rng.choice(ok, min(N_SAMPLE, ok.size), replace=False))
    r, c = np.unravel_index(idx, (H, W))
    f = lambda k: np.where(sm[k].ravel()[idx] == NODATA, np.nan, sm[k].ravel()[idx]).astype(np.float32)
    d = pd.DataFrame({"row": r, "col": c, "NEP_c": f("NEP_c_all"), "NEP_ml": f("NEP_ml_all"), "GPP": f("GPP_all"),
                      "ET_c": f("ET_c_all"), "cls_p1": sm["DW_mode_p1"].ravel()[idx], "cls_p2": sm["DW_mode_p2"].ravel()[idx]})
    del sm
    ev_sum = np.zeros(idx.size); ev_n = np.zeros(idx.size); mx_sum = np.zeros(idx.size); mx_n = np.zeros(idx.size)
    labs = []
    for y in YEARS:
        with rasterio.open(H_ROOT / "hls" / cid / f"{cid}_{y}.tif") as s:
            ymax = np.full(idx.size, np.nan)
            for b in range(1, 13):
                v = s.read(b).ravel()[idx].astype(np.float64); v[v == NODATA] = np.nan; v /= 1e4
                g = np.isfinite(v); ev_sum[g] += v[g]; ev_n[g] += 1
                ymax = np.fmax(ymax, v)
            labs.append(s.read(13).ravel()[idx])
        g = np.isfinite(ymax); mx_sum[g] += ymax[g]; mx_n[g] += 1
    with np.errstate(all="ignore"):
        d["EVI"] = ev_sum / ev_n; d["EVImax"] = mx_sum / mx_n
    lab = np.stack(labs)
    cnt = np.stack([(lab == k).sum(0) for k in range(9)])
    d["cls"] = np.where(cnt.max(0) > 0, cnt.argmax(0), -1)
    d["lucc"] = ((d.cls_p1 != d.cls_p2) & (d.cls_p1 != NODATA) & (d.cls_p2 != NODATA)).astype(int)
    # climate of the 0.05 deg cell
    met = pd.read_parquet(D_V4 / "met" / f"{cid}.parquet")
    cm = met.groupby(["row05", "col05"]).agg(T=("temperature_2m_C", "mean"), Tsoil=("soil_temperature_level_1_C", "mean"),
                                             VPD=("VPD_hPa", "mean"), SW=("shortwave_radiation_W_m2", "mean"),
                                             Rn=("Rn_fao", "mean"), SM=("SM1_rel", "mean"), DEM=("DEM_m", "mean"))
    im = pd.read_parquet(D_V4 / "met_imerg" / f"{cid}.parquet")
    cm["P"] = im.groupby(["year", "row05", "col05"]).P_mm.sum().groupby(["row05", "col05"]).mean()
    cm["Patm"] = 101325 * (1 - 0.0065 * cm.DEM.clip(lower=0) / 288.15) ** 5.2559
    # P-model on monthly values, then GPP-free LUE/IWUE weighted by growing-season months (T > 0)
    mm = met[["row05", "col05", "temperature_2m_C", "VPD_hPa", "DEM_m"]].copy()
    pa = 101325 * (1 - 0.0065 * mm.DEM_m.clip(lower=0) / 288.15) ** 5.2559
    mm["LUE_th"], mm["IWUE_th"] = pmodel(mm.temperature_2m_C.clip(lower=-30).to_numpy(), mm.VPD_hPa.to_numpy(), pa.to_numpy())
    mm = mm[mm.temperature_2m_C > 0]
    cm = cm.join(mm.groupby(["row05", "col05"])[["LUE_th", "IWUE_th"]].mean())
    g_r0 = int(round((90 - tr.f) * 3600)); g_c0 = int(round((tr.c + 180) * 3600))
    key = pd.MultiIndex.from_arrays([(g_r0 + d.row) // 180, (g_c0 + d.col) // 180], names=["row05", "col05"])
    cmr = cm.reindex(key)
    for k in ["T", "Tsoil", "VPD", "SW", "Rn", "SM", "P", "Patm", "LUE_th", "IWUE_th"]:
        d[k] = cmr[k].to_numpy(np.float32)
    with np.errstate(all="ignore"):
        d["Rw"] = d.ET_c / d.P
        d["WUE"] = (d.GPP / d.ET_c).clip(0, 10)
        d["LUE"] = d.GPP / (0.45 * d.SW * 86400 * 365 / 1e6)
    d.insert(0, "city_id", cid)
    d.to_parquet(OUT / f"{cid}.parquet", index=False)
    return cid, "ok", time.time() - t0


def main():
    cities = pd.read_csv(D_V4 / "analysis" / "summary_status.csv").query("status == 'ok'").city_id.unique().tolist()
    if sys.argv[1:]:
        cities = [c for c in cities if c in sys.argv[1:]]
    done = set(pd.read_csv(STATUS).query("status == 'ok'").city_id) if STATUS.exists() else set()
    todo = [c for c in cities if c not in done]

    def safe(c):
        try:
            return one(c)
        except Exception:                                   # noqa: BLE001
            return c, "error: " + traceback.format_exc().strip().splitlines()[-1][:200], 0

    with ThreadPoolExecutor(N_WORKERS) as pool:
        for i, (cid, status, sec) in enumerate(pool.map(safe, todo), 1):
            pd.DataFrame([{"city_id": cid, "status": status, "seconds": round(sec)}]).to_csv(
                STATUS, mode="a", header=not STATUS.exists(), index=False)
            print(f"[{i}/{len(todo)}] {cid}: {status} {sec:.0f}s", flush=True)


if __name__ == "__main__":
    main()
