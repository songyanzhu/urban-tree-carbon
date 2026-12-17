"""v4 step 1: select all GHS-UCDB R2024A urban centres with 2025 population >= 2 M.
Writes data/v4/cities_254.gpkg (EPSG:4326 polygons + attributes) and cities_254.csv."""
import os, re, unicodedata
import numpy as np, pandas as pd, geopandas as gpd, pyogrio

D = r'D:\publications\urban_sust\data'
G = os.path.join(D, 'GHSL', 'UCDB', 'GHS_UCDB_GLOBE_R2024A.gpkg')
OUT = os.path.join(D, 'v4'); os.makedirs(OUT, exist_ok=True)
POP_MIN = 2e6

gen = gpd.read_file(G, layer='GHSL_UCDB_THEME_GENERAL_CHARACTERISTICS_GLOBE_R2024A', engine='pyogrio')
cli = pyogrio.read_dataframe(G, layer='GHSL_UCDB_THEME_CLIMATE_GLOBE_R2024A',
                             columns=['ID_UC_G0', 'CL_KOP_CUR_2025'], read_geometry=False)
u = gen.merge(cli, on='ID_UC_G0')
s = u[u.GC_POP_TOT_2025 >= POP_MIN].copy()
# numeric Koppen code -> main group (1-3 A, 4-7 B, 8-16 C, 17-28 D, 29-30 E)
s['KG'] = pd.cut(s.CL_KOP_CUR_2025, [0, 3, 7, 16, 28, 30], labels=list('ABCDE')).astype(str)

def slug(name, cnt):
    t = unicodedata.normalize('NFKD', f'{name}_{cnt}').encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '_', t).strip('_')
s['city_id'] = [slug(n, c) for n, c in zip(s.GC_UCN_MAI_2025, s.GC_CNT_ISO_2025 if 'GC_CNT_ISO_2025' in s else s.GC_CNT_GAD_2025)]
assert s.city_id.is_unique, s.city_id[s.city_id.duplicated()].tolist()

s = s.to_crs(4326)
b = s.geometry.bounds
s['bbox_km2'] = (b.maxx - b.minx) * 111.32 * np.cos(np.radians((b.miny + b.maxy) / 2)) * (b.maxy - b.miny) * 110.57
keep = ['city_id', 'ID_UC_G0', 'GC_UCN_MAI_2025', 'GC_CNT_GAD_2025', 'GC_DEV_USR_2025', 'GC_POP_TOT_2025',
        'GC_UCA_KM2_2025', 'CL_KOP_CUR_2025', 'KG', 'bbox_km2']
s = s[keep + ['geometry']].sort_values('GC_POP_TOT_2025', ascending=False)
s.to_file(os.path.join(OUT, 'cities_254.gpkg'), driver='GPKG')
s.drop(columns='geometry').to_csv(os.path.join(OUT, 'cities_254.csv'), index=False)
print(len(s), 'cities | UC km2', round(s.GC_UCA_KM2_2025.sum()), '| bbox km2', round(s.bbox_km2.sum()))
print(s.KG.value_counts().to_dict()); print(s.GC_DEV_USR_2025.value_counts().to_dict())
print(s[['city_id', 'GC_POP_TOT_2025', 'GC_UCA_KM2_2025', 'KG']].head(8).to_string(index=False))
