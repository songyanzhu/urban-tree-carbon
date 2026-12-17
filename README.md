# Urban tree carbon uptake and water use across 254 cities

Code for "Trees on 8% of urban land supply over a quarter of city carbon uptake" (Zhu et al.).

The pipeline maps monthly net ecosystem production (NEP), gross primary production and evapotranspiration at
1 arc-second (~30 m) for the 254 urban centres of GHS-UCDB R2024A with more than 2 million inhabitants in 2025,
using UFLUX models trained on eddy-covariance data and Harmonized Landsat Sentinel-2 EVI2, and then analyses the
contribution of trees and other land-cover classes to city carbon uptake and water use.

## Data
Analysis tables, Source Data and city summary rasters: Zenodo, https://doi.org/10.5281/zenodo.25298666 (all versions; v1.1 = https://doi.org/10.5281/zenodo.25321723, CC BY 4.0).

Flux-tower and site-level data are not distributed. FLUXNET, AmeriFlux, ICOS and TERN data are available from their
providers; the two Muenster urban tower records were supplied by the tower operators and have no public release.

## Code
`code/` holds the pipeline as numbered steps (01-53, Python):

| Steps | Purpose |
|---|---|
| 01-05 | city list, HLS EVI2, EVI2 harmonisation, meteorology, precipitation, night lights, population, city prediction |
| 06-09 | site training table, NEE and LE models, knowledge-prior test, batch runs over cities |
| 10-14 | city summaries, tower prediction and validation, results, socioeconomic drivers, land-cover-free sensitivity |
| 15-53 | figures, checks, sensitivity analyses (fold-prior cross-validation, dry cities, calendar, carbon-water), tree-tower evaluation, Source Data export and manuscript tables |

Steps that read only the analysis tables (figures, Source Data tables and text numbers: 12, 15, 17, 18, 23, 28, 30, 32,
33, 36, 37) run from the Zenodo `source_data/` folder. The other steps need the 30-m input rasters, Google Earth Engine
access or flux-tower data. Input and output paths are set at the top of each script and must be edited for a new
machine.

Main dependencies: Python 3, numpy, pandas, scipy, geopandas, shapely, rasterio, xgboost, scikit-learn, statsmodels,
matplotlib, cartopy, earthengine-api. Earth Engine steps (02, 04c, 04d) read the project name from the `EE_PROJECT`
environment variable. Step 11b reads the urban tower files through a local loader (`urban_ec`) that is not distributed
with the tower data.

## Licence
Code: MIT (see LICENSE). Data on Zenodo: CC BY 4.0.

## Citation
Please cite the paper and the Zenodo record (https://doi.org/10.5281/zenodo.25298666).
