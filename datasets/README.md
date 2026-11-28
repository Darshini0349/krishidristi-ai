# datasets/ – put your downloaded data here

Nothing in this folder ships with the code. Every file below comes from a real source you download.

```
datasets/
├── labels/
│   ├── agrifieldnet/train_labels/...        Option A – AgriFieldNet label chips (as downloaded)
│   └── my_fields.csv                        Option B – your own field survey (lat, lon, crop, date)
├── gee/                                     files exported by gee/krishidrishti_export.js
│   ├── kd_periods_<season>.csv
│   ├── kd_fields_<season>.csv               training season (with crop labels)
│   ├── kd_area_<season>*.tif                current season image stack (one or more tiles)
│   ├── kd_area_bands_<season>.csv
│   ├── kd_weather_<season>.tif
│   └── kd_weather_bands_<season>.csv
├── imd/                                     optional – IMD gridded data (rain/, tmax/, tmin/ yearly .grd)
├── boundaries/command_area.geojson          optional – command-area polygon (also upload to GEE)
└── processed/                               written by the pipeline (labels_clean.csv, labels_for_gee.csv)
```

## 1. Crop labels (pick one)

**A. AgriFieldNet (north India, rabi 2021-22, 13 classes)**
```bat
aws s3 sync s3://radiantearth/agrifieldnet-competition/train_labels datasets\labels\agrifieldnet\train_labels --endpoint-url https://data.source.coop --no-sign-request
```
Browser alternative: https://source.coop/radiantearth/agrifieldnet-competition

**B. Your own survey** – `datasets/labels/my_fields.csv`:
```
lat,lon,crop,date
12.5231,76.8954,rice,2026-08-14
12.5198,76.9012,sugarcane,2026-08-14
```
At least 40 fields per crop, points near the field centre, fields of 1 acre or more.
Crop names can be English or common Indian names (paddy, ragi, jowar, tur, moong, chana, sarson...).

Then run `python run_pipeline.py labels` (from `backend/`). It writes `datasets/processed/labels_for_gee.csv`.

## 2. Upload the labels to Earth Engine
code.earthengine.google.com → Assets → NEW → CSV file → `datasets/processed/labels_for_gee.csv`
(X column `longitude`, Y column `latitude`). Name it `kd_labels`.
Optional: upload `command_area.geojson` (converted to a shapefile zip) as `kd_command_area`, or draw the area on the map.

## 3. Run the export script
Open `gee/krishidrishti_export.js`, edit the block at the top, Run, then start each task in the **Tasks** tab.
1. Training season: `RUN_FIELDS = true`, `RUN_AREA = false`, dates of the labelled season.
2. Current season: same season length, `RUN_FIELDS = false`, `RUN_AREA = true`, your command area.

Download the files from Google Drive (`krishidrishti/` folder) into `datasets/gee/`.

## 4. IMD weather (optional, replaces CHIRPS/ERA5 rain and temperature)
`python run_pipeline.py imd --years 2021 2022` downloads IMD 0.25° rain and 1° Tmax/Tmin into `datasets/imd/`.
Manual download: https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_Bin.html,
https://imdpune.gov.in/cmpg/Griddata/Max_1_Bin.html, https://www.imdpune.gov.in/cmpg/Griddata/Min_1_Bin.html

## 5. Optional Indian satellite data
- LISS-III / AWiFS, EOS-04 SAR and EOS-04 soil moisture: https://bhoonidhi.nrsc.gov.in (Open Data)
- Command-area boundaries and canal network: https://indiawris.gov.in
