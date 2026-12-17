"""Supplementary Fig. 5 (analytical framework), illustrated version; v14: "models trained without PFT" (was v12, step 38).

Illustrations (satellite, model pipe, isometric city block) are cropped from the authors' earlier conceptual
figure (manuscript_git/Figures/Conceptual_framework.png) with all old text removed (assets/); every label,
number and the city map are drawn here from the v12 methods and data/v4/cities_254.gpkg.
Output: manuscript_git/Figures/v14/ed5_framework.{png,pdf}
"""
from pathlib import Path
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Ellipse
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from PIL import Image

import sys
# usage from a review package: python code/38b_framework_figure_v14.py source_data OUT_DIR  (assets in code/assets)
ROOT = Path(r'D:\publications\urban_sust')
A = Path(__file__).parent / 'assets'
GPKG = Path(sys.argv[1]) / 'cities_254.gpkg' if len(sys.argv) > 1 else ROOT / 'data' / 'v4' / 'cities_254.gpkg'
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'manuscript_git' / 'Figures' / 'v14'
OUT.mkdir(parents=True, exist_ok=True)
KGC = {"A": "#009E73", "B": "#E69F00", "C": "#0072B2", "D": "#CC79A7", "E": "#999999"}
KGN = {"A": "Tropical", "B": "Arid", "C": "Temperate", "D": "Continental", "E": "Polar"}
INK = '#10263a'
TEAL = '#1f8a70'

plt.rcParams.update({'font.family': 'Arial', 'font.size': 9})
fig = plt.figure(figsize=(18, 8.4))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
ax.set_zorder(10); ax.patch.set_alpha(0)
bg = fig.add_axes([0, 0, 1, 1]); bg.set_xlim(0, 1); bg.set_ylim(0, 1); bg.axis('off'); bg.set_zorder(-1)
R = 8.4 / 18  # height/width ratio, for round shapes


def img(path, x0, y0, w, crop=None):
    im = Image.open(path)
    if crop: im = im.crop(crop)
    h = w * im.size[1] / im.size[0] / R
    a = fig.add_axes([x0, y0, w, h]); a.imshow(np.asarray(im)); a.axis('off')
    return h


def box(x, y, w, h, fc, ec=INK, lw=1.2, r=0.012, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw,
                                zorder=z, mutation_aspect=1 / R))


def arrow(p0, p1, c=INK, lw=1.6, ms=14, z=5, cs='arc3'):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=ms, color=c, lw=lw, zorder=z,
                                 connectionstyle=cs))


def dot(x, y, r, col, z=3):
    ax.add_patch(Ellipse((x, y), 2 * r, 2 * r / R, fc=col, ec='none', zorder=z))


def head(x, y, n, t):
    dot(x, y, 0.013, INK)
    ax.text(x, y - 0.002, str(n), color='white', ha='center', va='center', fontsize=12, fontweight='bold', zorder=4)
    ax.text(x + 0.02, y, t, ha='left', va='center', fontsize=15, fontweight='bold', color=INK)


def chip(x, y, w, h, title, sub, fc):
    box(x, y, w, h, fc, lw=1.0, r=0.008)
    ax.text(x + 0.008, y + h - 0.017, title, fontsize=10.5, fontweight='bold', va='top', color=INK)
    ax.text(x + 0.008, y + h - 0.047, sub, fontsize=9, va='top', color='#22313f', linespacing=1.3)


# ---------------------------------------------------------------- 1 Inputs
head(0.020, 0.955, 1, 'Inputs, 2016–2025')
img(A / 'satellite.png', 0.012, 0.775, 0.062)
ax.text(0.092, 0.885, 'Harmonized Landsat–Sentinel-2', fontsize=10.5, fontweight='bold', color=INK)
ax.text(0.092, 0.855, '30 m, monthly EVI2, harmonised\nto MODIS MCD43C4 EVI2', fontsize=9, va='top', color='#22313f')

# world map of the 254 cities
c = gpd.read_file(GPKG)
cen = c.to_crs('+proj=eqearth').geometry.centroid.to_crs(4326)
m = fig.add_axes([0.008, 0.455, 0.255, 0.27], projection=ccrs.Robinson())
m.set_global(); m.add_feature(cfeature.LAND, fc='#e8eef0', ec='none'); m.add_feature(cfeature.OCEAN, fc='white')
m.spines['geo'].set_edgecolor('#9aa8b2'); m.spines['geo'].set_linewidth(0.6)
for k in 'ABCDE':
    s = c.KG == k
    if s.any():
        m.scatter(cen.x[s], cen.y[s], s=9, color=KGC[k], ec='white', lw=0.25, transform=ccrs.PlateCarree(),
                  zorder=3, label=f'{KGN[k]} ({s.sum()})')
m.legend(loc='lower left', bbox_to_anchor=(0.0, -0.17), ncol=5, fontsize=7.2, frameon=False, handletextpad=0.1,
         columnspacing=0.6, markerscale=1.4)
ax.text(0.135, 0.738, '254 GHS-UCDB urban centres, ≥2 million people', ha='center', fontsize=10.5,
        fontweight='bold', color=INK)

chip(0.012, 0.300, 0.122, 0.105, 'Dynamic World', 'annual modal land\ncover (trees, grass, crops,\nshrub, built, …)', '#eaf4e4')
chip(0.141, 0.300, 0.122, 0.105, 'Meteorology', 'ERA5-Land, GLEAM v4.3a\n(0.05° grid)\nIMERG V07 rainfall (0.1°)', '#e6eef6')

# model pipe
for xx in (0.05, 0.11, 0.17, 0.23):
    arrow((xx, 0.292), (xx, 0.235), c='#2f6f8f', lw=1.3, ms=10)
img(A / 'pipe.png', 0.018, 0.135, 0.205, crop=(14, 16, 795, 196))
ax.text(0.115, 0.175, 'UFLUX', fontsize=14, fontweight='bold', color=INK, ha='center', va='center', zorder=6)
ax.text(0.125, 0.100, 'XGBoost models trained at 598 eddy-covariance sites\n'
        '→ monthly 30-m GPP, respiration, NEE and ET', ha='center', va='top', fontsize=9.5, color='#22313f')
arrow((0.228, 0.175), (0.300, 0.30), c='#2f6f8f', lw=2.4, ms=20, cs='arc3,rad=0.25')

# ---------------------------------------------------------------- 2 City block
head(0.300, 0.955, 2, 'Monthly fluxes across each city, 2016–2025')
bx, by, bw = 0.290, 0.175, 0.420
# centre / periphery bands behind the block
bg.add_patch(plt.Rectangle((bx, 0.14), bw * 0.40, 0.76, fc='#fbe3dc', ec='none', alpha=0.55, zorder=0))
bg.add_patch(plt.Rectangle((bx + bw * 0.40, 0.14), bw * 0.60, 0.76, fc='#e3f0ea', ec='none', alpha=0.55, zorder=0))
bg.plot([bx + bw * 0.40] * 2, [0.14, 0.90], ls='--', lw=0.8, color='#8a9aa6', zorder=0)
img(A / 'block.png', bx, by, bw)
ax.text(bx + bw * 0.20, 0.155, 'Centre\n(30% of pixels nearest the centroid)', ha='center', va='center',
        fontsize=10, fontweight='bold', color='#8c3b2a')
ax.text(bx + bw * 0.70, 0.155, 'Periphery', ha='center', va='center', fontsize=10, fontweight='bold',
        color='#1d5f4a')
ax.text(bx + bw * 0.80, 0.885, 'CO$_2$ uptake (NEP)', fontsize=12, fontweight='bold', color=TEAL, ha='center')
ax.text(bx + bw * 0.48, 0.885, 'ET', fontsize=12, fontweight='bold', color='#3d6f86', ha='center')
# constraint card
box(0.300, 0.800, 0.170, 0.110, 'white', ec=TEAL, lw=1.4, r=0.008, z=6)
ax.text(0.308, 0.893, 'Constraints on the long-term level', fontsize=10.5, fontweight='bold', color=TEAL,
        va='top', zorder=7)
ax.text(0.308, 0.862, 'Vegetation: NEP/GPP within ForC\n(trees) and FLUXNET ranges\n'
        'Non-vegetated fraction: ET ≤ precipitation', fontsize=9, va='top', color='#22313f', zorder=7, linespacing=1.3)
# evaluation tower glyph
tx, ty = 0.688, 0.16
for dx in (-0.006, 0.006):
    ax.plot([tx + dx * 0.3, tx + dx], [ty + 0.16, ty], color=INK, lw=1.4, zorder=6)
for k in range(1, 6):
    yy = ty + 0.16 * k / 6; ww = 0.006 * (1 - k / 6)
    ax.plot([tx - ww, tx + ww], [yy, yy], color=INK, lw=0.9, zorder=6)
ax.plot([tx, tx + 0.016], [ty + 0.16, ty + 0.16], color=INK, lw=1.4, zorder=6)
dot(tx + 0.018, ty + 0.16, 0.003, '#e0a030', z=7)
box(0.612, 0.035, 0.115, 0.085, 'white', ec=INK, lw=1.0, r=0.008, z=6)
ax.text(0.619, 0.107, 'Evaluation', fontsize=10.5, fontweight='bold', va='top', color=INK, zorder=7)
ax.text(0.619, 0.080, '20 urban and peri-urban\nEC towers, not in training', fontsize=9, va='top',
        color='#22313f', zorder=7)

# ---------------------------------------------------------------- 3 Analyses
head(0.735, 0.955, 3, 'Analyses')
items = [
    ('City NEP and totals', 'biogenic NEP of 254 cities;\nsensitivity to the long-term level', TEAL),
    ('Land-cover contribution', 'share of uptake ÷ share of area\nfor each Dynamic World class', '#3a8f3a'),
    ('Carbon and water', 'carbon per unit of water;\nET relative to precipitation', '#2f6f8f'),
    ('Land-cover transitions', '2016–2020 vs 2021–2025, with\npersistence and pre-trend checks', '#b8651b'),
    ('Centre and periphery', 'NEP by zone and class within\neach city', '#8c3b2a'),
    ('Inputs behind the maps', 'predictor importance; population\nand night-time lights; models\ntrained without PFT', '#5b5b7a'),
]
y = 0.895
for i, (t, s, col) in enumerate(items):
    h = 0.118 if i < 5 else 0.135
    box(0.732, y - h, 0.258, h - 0.012, 'white', ec=col, lw=1.3, r=0.010)
    dot(0.752, y - h / 2 - 0.004, 0.012, col)
    ax.text(0.752, y - h / 2 - 0.005, str(i + 1), color='white', ha='center', va='center', fontsize=10,
            fontweight='bold', zorder=4)
    yc = y - (h - 0.012) / 2
    nl = s.count(chr(10)) + 1
    ax.text(0.772, yc + (0.025 + 0.024 * nl) / 2 - 0.0125, t, fontsize=11, fontweight='bold', va='center', color=INK)
    ax.text(0.772, yc + (0.025 + 0.024 * nl) / 2 - 0.031, s, fontsize=9, va='top', color='#22313f', linespacing=1.25)
    y -= h
arrow((0.712, 0.55), (0.728, 0.55), lw=2.2, ms=18)

for ext in ('png', 'pdf'):
    fig.savefig(OUT / f'ed5_framework.{ext}', dpi=300, facecolor='white')
print('saved', OUT)
