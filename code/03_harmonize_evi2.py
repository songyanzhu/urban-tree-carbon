"""v4 step 3: compare HLS 30 m EVI2 with the MCD43C4 0.05 deg EVI2 that UFLUX v3.8 uses, per city.

HLS pixels (1/3600 deg) are averaged to the 0.05 deg grid (180 x 180 pixels per cell; a cell counts only when
>= 50 % of its pixels are valid) and paired with MCD43C4 EVI2 of the same month (source band = 1, i.e. not gap-filled).
Fits MCD43C4 = a + b * HLS by OLS and reports r, bias, RMSE. Output: harmonize_<city>.csv (pairs) + summary line.

usage: python 03_harmonize_evi2.py PULL_DIR CITY_ID [CITY_ID ...]
"""
import os, sys, glob
import numpy as np, pandas as pd, rasterio
from rasterio.windows import from_bounds

MCD = r'D:\workspace\UFLUX\0_Data\Grid\MODIS_MCD43C4_NBAR_monthly_005deg_2001_2025'
K = 180                      # 0.05 deg / (1/3600 deg)
NODATA = -32768


def block_mean(a, valid):
    H, W = a.shape
    h, w = H // K * K, W // K * K
    a, valid = a[:h, :w], valid[:h, :w]
    s = np.where(valid, a, 0).reshape(h // K, K, w // K, K).sum((1, 3))
    n = valid.reshape(h // K, K, w // K, K).sum((1, 3))
    with np.errstate(invalid='ignore', divide='ignore'):
        return s / n, n / K ** 2


def city_pairs(pull_dir, cid):
    rows = []
    for f in sorted(glob.glob(os.path.join(pull_dir, cid, f'{cid}_*.tif'))):
        yr = int(f[-8:-4])
        with rasterio.open(f) as s:
            tr = s.transform
            # first full 0.05 deg cell inside the tile
            c0 = int(np.ceil(round((tr.c + 180) / 0.05, 6))); r0 = int(np.ceil(round((90 - tr.f) / 0.05, 6)))
            off_x = int(round((c0 * 0.05 - 180 - tr.c) * 3600)); off_y = int(round((tr.f - (90 - r0 * 0.05)) * 3600))
            for m in range(1, 13):
                a = s.read(m)[off_y:, off_x:].astype(np.float32)
                hm, frac = block_mean(a, a != NODATA)
                p = os.path.join(MCD, str(yr), f'{m:02d}', f'EVI2_MCD43C4_filled_{yr}_{m:02d}_GLOBAL_005deg_int16.tif')
                with rasterio.open(p) as g:
                    win = rasterio.windows.Window(c0, r0, hm.shape[1], hm.shape[0])
                    ev, src = g.read([1, 2], window=win)
                ok = (frac >= 0.5) & (ev != NODATA) & (src == 1)
                rr, cc = np.nonzero(ok)
                rows += [dict(city_id=cid, year=yr, month=m, row=r0 + i, col=c0 + j, hls=hm[i, j] * 1e-4,
                              mcd=ev[i, j] * 1e-4, frac=frac[i, j]) for i, j in zip(rr, cc)]
    return pd.DataFrame(rows)


def main():
    pull_dir = sys.argv[1]
    out = []
    for cid in sys.argv[2:]:
        d = city_pairs(pull_dir, cid)
        d.to_csv(os.path.join(pull_dir, f'harmonize_{cid}.csv'), index=False)
        if len(d) < 10:
            print(cid, 'too few pairs', len(d)); continue
        b, a = np.polyfit(d.hls, d.mcd, 1)
        r = np.corrcoef(d.hls, d.mcd)[0, 1]
        out.append(dict(city_id=cid, n=len(d), r=round(r, 3), bias=round((d.hls - d.mcd).mean(), 4),
                        rmse=round(np.sqrt(((d.hls - d.mcd) ** 2).mean()), 4), a=round(a, 4), b=round(b, 3),
                        months_with_pairs=d.groupby(['year', 'month']).ngroups))
    s = pd.DataFrame(out)
    p = os.path.join(pull_dir, 'harmonize_summary.csv')
    if os.path.exists(p):
        old = pd.read_csv(p)
        s = pd.concat([old[~old.city_id.isin(s.city_id)], s], ignore_index=True)
    s.to_csv(p, index=False)
    print(s.to_string(index=False))


if __name__ == '__main__':
    main()
