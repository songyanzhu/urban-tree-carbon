r"""v4 step 2: pull monthly 30 m EVI2 (HLS L30 + S30) and annual Dynamic World for each city, directly from GEE.

One GeoTIFF per city-year, 14 int16 bands on a 1/3600 deg grid (aligned to the global 0.05/0.1 deg grids):
  bands 1-12  EVI2 monthly median x 1e4 (Fmask cloud/shadow/adjacent/snow/water removed), nodata -32768
  band 13     Dynamic World annual mode label (0 water,1 trees,2 grass,3 flooded veg,4 crops,5 shrub,6 built,7 bare,8 snow)
  band 14     Dynamic World annual mean 'built' probability x 100
Pixels outside the UCDB polygon are nodata (smaller files). Requests are 512x512 tiles (1024 exceeded GEE user memory for London) via ee.data.computePixels.

usage: python 02_pull_hls_evi2.py OUT_DIR YEARS CITY_ID [CITY_ID ...]      e.g. ... D:\...\pilot 2020 Kuala_Lumpur_Malaysia
       YEARS like 2020 or 2016-2025.  Concurrency is capped (N_WORKERS) to leave workstation headroom.
"""
import os, sys, time, json, math, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, geopandas as gpd, rasterio, ee
from rasterio.transform import from_origin

ee.Initialize(project=os.environ.get('EE_PROJECT', 'YOUR_GEE_PROJECT'), opt_url='https://earthengine-highvolume.googleapis.com')
RES = 1 / 3600
TILE = 512
N_WORKERS = 12                 # GEE high-volume endpoint; local CPU load is tiny
NODATA = -32768
CITIES = r'D:\publications\urban_sust\data\v4\cities_254.gpkg'


def hls_evi2(col_id, nir, geom, start, end):
    # filter BEFORE map: the computed EVI2 image loses system:time_start / footprint, so filtering after map
    # silently returns nothing (pilot runs 1-2 gave all-nodata EVI2)
    def f(img):
        fm = img.select('Fmask')
        bad = fm.bitwiseAnd(0b111110).neq(0)               # bits 1 cloud, 2 adjacent, 3 shadow, 4 snow/ice, 5 water
        # aerosol bits 6-7 are NOT used: over tropical/urban cities they flag nearly every pixel 'high' (Kuala Lumpur 2020)
        r, n = img.select('B4'), img.select(nir)
        evi2 = n.subtract(r).multiply(2.5).divide(n.add(r.multiply(2.4)).add(1))
        e = evi2.updateMask(bad.Not()).updateMask(evi2.gt(-0.2).And(evi2.lt(1))).rename('EVI2')
        return e.copyProperties(img, ['system:time_start'])
    return ee.ImageCollection(col_id).filterBounds(geom).filterDate(start, end).map(f)


def year_image(year, geom):
    empty = ee.ImageCollection([ee.Image.constant(0).rename('EVI2').toFloat().updateMask(0)])
    bands = []
    for m in range(1, 13):
        s = ee.Date.fromYMD(year, m, 1); e = s.advance(1, 'month')
        mon = hls_evi2('NASA/HLS/HLSL30/v002', 'B5', geom, s, e) \
            .merge(hls_evi2('NASA/HLS/HLSS30/v002', 'B8A', geom, s, e)).merge(empty)   # no scenes -> fully masked
        bands.append(mon.median().multiply(1e4).round().rename(f'EVI2_{m:02d}'))
    dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(geom) \
        .filterDate(f'{year}-01-01', f'{year + 1}-01-01')
    bands.append(dw.select('label').mode().rename('DW_label'))
    bands.append(dw.select('built').mean().multiply(100).round().rename('DW_built'))
    img = ee.Image.cat(bands).clip(geom).unmask(NODATA, False).toInt16()
    return img


def fetch(img, x0, y0, w, h, tries=6):
    req = {'expression': img, 'fileFormat': 'NUMPY_NDARRAY',
           'grid': {'dimensions': {'width': w, 'height': h},
                    'affineTransform': {'scaleX': RES, 'shearX': 0, 'translateX': x0,
                                        'shearY': 0, 'scaleY': -RES, 'translateY': y0},
                    'crsCode': 'EPSG:4326'}}
    for k in range(tries):
        try:
            a = ee.data.computePixels(req)
            return np.stack([a[n] for n in a.dtype.names], 0)
        except Exception as e:                       # noqa: BLE001  (quota / transient errors -> back off)
            msg = str(e).lower()
            transient = any(s in msg for s in ('quota', 'too many', 'rate', 'timeout', 'timed out', 'deadline',
                                               '429', '500', '502', '503', '504', 'unavailable', 'connection'))
            if k == tries - 1 or not transient:
                raise
            time.sleep(min(60, 4 * 2 ** k))


def pull_city_year(row, year, out_dir, pool):
    out = os.path.join(out_dir, row.city_id, f'{row.city_id}_{year}.tif')
    if os.path.exists(out):
        return out, 0, 0.0
    os.makedirs(os.path.dirname(out), exist_ok=True)
    g = row.geometry.simplify(0.0005)
    geom = ee.Geometry(g.__geo_interface__)
    minx, miny, maxx, maxy = row.geometry.bounds
    x0 = math.floor(minx / RES) * RES; y0 = math.ceil(maxy / RES) * RES
    W = int(math.ceil((maxx - x0) / RES)); H = int(math.ceil((y0 - miny) / RES))
    img = year_image(year, geom)
    arr = np.full((14, H, W), NODATA, np.int16)
    jobs = {}
    t0 = time.time()
    for r in range(0, H, TILE):
        for c in range(0, W, TILE):
            w, h = min(TILE, W - c), min(TILE, H - r)
            jobs[pool.submit(fetch, img, x0 + c * RES, y0 - r * RES, w, h)] = (r, c, h, w)
    for f in as_completed(jobs):
        r, c, h, w = jobs[f]
        arr[:, r:r + h, c:c + w] = f.result()
    prof = dict(driver='GTiff', height=H, width=W, count=14, dtype='int16', crs='EPSG:4326', nodata=NODATA,
                transform=from_origin(x0, y0, RES, RES), compress='deflate', predictor=2, zlevel=6,
                tiled=True, blockxsize=512, blockysize=512, BIGTIFF='IF_SAFER')
    tmp = out + '.part'
    with rasterio.open(tmp, 'w', **prof) as dst:
        dst.write(arr)
        dst.descriptions = tuple([f'EVI2_{m:02d}' for m in range(1, 13)] + ['DW_label', 'DW_built'])
    os.replace(tmp, out)
    return out, len(jobs), time.time() - t0


def main():
    out_dir, years = sys.argv[1], sys.argv[2]
    y = [int(v) for v in years.split('-')]
    years = list(range(y[0], y[-1] + 1))
    cities = gpd.read_file(CITIES).set_index('city_id', drop=False)
    log = os.path.join(out_dir, 'pull_log.csv')
    os.makedirs(out_dir, exist_ok=True)
    new = not os.path.exists(log)
    with ThreadPoolExecutor(N_WORKERS) as pool, open(log, 'a', encoding='utf-8') as L:
        if new:
            L.write('city_id,year,tiles,seconds,MB,valid_pix_frac_by_month\n')
        for cid in sys.argv[3:]:
            row = cities.loc[cid]
            for yr in years:
                p, nt, sec = pull_city_year(row, yr, out_dir, pool)
                with rasterio.open(p) as s:
                    inside = s.read(13) != NODATA
                    frac = [round(float((s.read(b)[inside] != NODATA).mean()), 3) if inside.any() else 0
                            for b in range(1, 13)]
                mb = os.path.getsize(p) / 1e6
                L.write(f'{cid},{yr},{nt},{sec:.0f},{mb:.1f},"{frac}"\n'); L.flush()
                print(f'{cid} {yr}: {nt} tiles, {sec:.0f}s, {mb:.1f} MB, valid by month {frac}', flush=True)


if __name__ == '__main__':
    main()
