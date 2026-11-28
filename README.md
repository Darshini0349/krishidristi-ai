# KrishiDrishti: satellite crop, water-stress and irrigation advice for any field in India

![KrishiDrishti](docs/cover.png)

KrishiDrishti turns Sentinel-1 radar and Sentinel-2 optical satellite data into simple advice a farmer can act on:
what stage the crop is in, whether it is short of water, when to irrigate and how many litres, and what to grow
next, in 6 Indian languages. It runs on real data only.

## How it works
![How it works](docs/how_it_works.png)

1. The farmer picks their **state and district** (or uses GPS) and **taps the corners of their field**.
   The app shows the village name and field size in acres.
2. **Google Earth Engine** fetches the last ~6 months for that exact field in 8-day steps: Sentinel-2
   (cloud-masked with Cloud Score+) and Sentinel-1 (Lee-filtered VV/VH, GLCM texture). **Open-Meteo** adds
   rain, temperature and the forecast.
3. The report gives the **growth stage**, **stage-aware water stress**, **irrigation advice in litres for the whole
   field**, and the **best next crop for the district**, and can read everything aloud.

## Crop-type models
Trained on 5,453 labelled fields (236 features: spectral indices, radar backscatter, texture, phenology),
evaluated on a **spatially grouped** hold-out so test fields come from unseen areas.

| Model | Overall accuracy | Cohen's kappa | Macro-F1 |
|---|---|---|---|
| **XGBoost** (used) | **72.9%** | **0.63** | **0.45** |
| Random Forest | 72.1% | 0.61 | 0.33 |
| LSTM | 53.3% | | |
| TempCNN | 44.8% | | |

With a few thousand fields, engineered features + gradient boosting beat the deep sequence models.

## It doesn't blindly trust anyone
![Cross-checks](docs/cross_checks.png)

- **Farmland check:** Google Dynamic World class probabilities over the season; buildings, water and trees are flagged.
- **Crop cross-check:** the farmer's crop is checked against the greenness curve, the growing season, the model and
  the land cover (bushes, grass or bare land are flagged).
- **District knowledge:** government district crop statistics (Area, Production, Yield; Ministry of Agriculture &
  Farmers Welfare, 740 districts) show what is really grown there and steer the next-crop advice.
- **Honest answers:** where the model cannot tell crops apart, the app says "not confirmed" instead of guessing.
- **Rain forecast:** if enough rain is coming in the next 3 days, the app says "wait before watering" (never for
  urgent cases) and warns before heavy rain.

## Known limits
- Crop identification is strongest near the north-India training regions (rabi season); elsewhere the farmer picks
  the crop and the app cross-checks it. Confirmed crops are saved as new labels for retraining.
- Macro-F1 of 0.45: rare crops are still weak. Training labels are from 2021-22.
- Plantations (coconut, arecanut, banana, mango, coffee) and pond crops (singhara, makhana) are supported for
  farmland checks and water advice, but the satellite cannot tell which tree or pond crop it is, and crop-health
  scores are only given for seasonal field crops.

## Other features
- **Map area mode:** for an exported region, crop, stage, stress and irrigation maps for every 20 m pixel,
  plus an officer dashboard with area and water-demand tables, accuracy and the confusion matrix.
- **Water balance:** Hargreaves ET0 × Kc(stage) (FAO-56), effective rain and a soil store; advice levels
  not needed / within 3 days / now / urgent.
- **Installable phone app** (PWA) with big icons, voice output and fields saved on the phone.

## Folder structure
```
krishidrishti-ai/
├── gee/krishidrishti_export.js     Earth Engine export (Sentinel-2, Sentinel-1, MODIS ET, CHIRPS, ERA5-Land)
├── datasets/                       YOUR data (see datasets/README.md)
├── backend/
│   ├── config.py                   seasons, thresholds, model list
│   ├── run_pipeline.py             labels | imd | train | map | all
│   ├── core/                       crops+Kc, series, phenology, stress, water balance, rotation, advice
│   ├── ml/                         RF / XGBoost / TempCNN / LSTM training + evaluation
│   ├── pipeline/                   label readers, GEE readers, IMD, training, mapping
│   ├── api/                        FastAPI, live mode (Earth Engine), place names, SQLite feedback
│   └── outputs/                    created by the pipeline: models, maps, metrics
├── frontend/                       React farmer app + officer dashboard
├── deploy/                         prepare_render.py (Dockerfile for free hosting), app icons
└── start_dev.bat
```

## Run (Windows Command Prompt)
```bat
cd krishidrishti-ai\backend
python -m venv venv
venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

python run_pipeline.py labels      :: after putting labels in datasets\labels
:: upload datasets\processed\labels_for_gee.csv to Earth Engine, run gee\krishidrishti_export.js,
:: put the exported files in datasets\gee, set TRAIN_SEASON / CURRENT_SEASON in config.py
python run_pipeline.py all         :: train + maps
uvicorn api.main:app --reload --port 8000
```
Second window:
```bat
cd krishidrishti-ai\frontend
npm install
npm run dev
```
Farmer app: http://localhost:5173. Officer dashboard: http://localhost:5173/officer.
On a phone on the same Wi-Fi, open `http://<your-PC-IP>:5173`. GPS on phones needs HTTPS or localhost, so use "Choose
field on map" when testing over Wi-Fi.

One-server mode: `npm run build` in `frontend`, then `uvicorn api.main:app --port 8000` serves everything on :8000.

## Live mode (any field in India)

Inside the exported map area the app answers from the maps. Anywhere else in India it fetches that one field
on demand: Sentinel-2 + Sentinel-1 from Google Earth Engine (last ~6 months, 8-day periods) and daily rain /
temperature from Open-Meteo, then runs the same stage, stress and water-balance chain.
The crop model is only used where and when it was trained (near the label fields, from mid-February in rabi);
elsewhere the farmer taps the crop, and that answer is saved as a new label (`/api/feedback/export`).

One-time setup (backend folder, venv active):

```
pip install earthengine-api requests
earthengine authenticate
```

The first look-up of a field takes 10-60 s; repeats are cached in `backend/outputs/live_cache`.

## District crop statistics (one time)
Download the "Area, Production, Yield (APY)" CSV from India Data Portal, save it as `datasets/raw/apy_district.csv`,
then in `backend`: `python prepare_districts.py`.

## Put it online (Render, free)
In `backend` with the venv on: `python ..\deploy\prepare_render.py` (writes the Dockerfile), push to GitHub,
create a Render **Web Service** from the repo (Docker), and add the Earth Engine service-account key as a
**Secret File** named `ee-key.json`. Never commit the key.

## Notes
- Voice uses the phone's text-to-speech. Android with Google TTS speaks all six languages.
- Have a native speaker review the translations in `frontend/src/i18n/strings.js` before field use.
- Kc values follow FAO-56 Table 12. Irrigation thresholds, application efficiency and stress weights are in `config.py`.
