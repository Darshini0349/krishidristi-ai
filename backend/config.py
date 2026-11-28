"""KrishiDrishti settings. Edit the SEASON block to match the files you exported from Earth Engine."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
DATA_DIR = ROOT / "datasets"
LABELS_DIR = DATA_DIR / "labels"
GEE_DIR = DATA_DIR / "gee"
IMD_DIR = DATA_DIR / "imd"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUT_DIR = BASE_DIR / "outputs"          # trained models, maps, metrics
MODEL_DIR = OUTPUT_DIR / "models"
DB_PATH = OUTPUT_DIR / "krishidrishti.db"

# ------------------------------------------------------------------ seasons
# Names must match SEASON in gee/krishidrishti_export.js
TRAIN_SEASON = "rabi_2021_22"     # season with crop labels  -> kd_fields_<TRAIN_SEASON>.csv
CURRENT_SEASON = "rabi_2021_22"   # season to map            -> kd_area_<CURRENT_SEASON>*.tif
CURRENT_SEASON_TYPE = "rabi"      # kharif | rabi | summer (used for next-crop advice)

# Date of the advisory inside the current season ("latest" = last 8-day period with data)
ADVISORY_PERIOD = "latest"

# ------------------------------------------------------------------ features (must match the GEE script)
OPT_BANDS = ["ndvi", "evi", "ndwi", "ndre", "swir1"]
SAR_BANDS = ["vv", "vh", "vhvv"]
WX_BANDS = ["rain", "tmax", "tmin", "et", "pet"]
TEXTURE_BANDS = ["glcm_contrast", "glcm_ent", "glcm_idm", "glcm_savg"]
SCALE_FACTORS = {"ndvi": 10000, "evi": 10000, "ndwi": 10000, "ndre": 10000, "swir1": 10000,
                 "vv": 100, "vh": 100, "vhvv": 100,
                 "glcm_contrast": 1, "glcm_ent": 1000, "glcm_idm": 10000, "glcm_savg": 100}
NODATA_INT16 = -32768
NODATA_WEATHER = -9999

# ------------------------------------------------------------------ labels
MIN_SAMPLES_PER_CLASS = 15        # crops with fewer labelled fields are dropped from training
MAX_SAMPLES_PER_CLASS = 3000      # cap very common crops to limit imbalance
AGRIFIELDNET_MIN_PIXELS = 4       # ignore tiny label fields

# ------------------------------------------------------------------ models
TEST_FRACTION = 0.25
RANDOM_STATE = 42
MODELS = ["random_forest", "xgboost", "tempcnn", "lstm"]   # all are trained; best kappa is used for maps
TEMPCNN = {"epochs": 60, "batch_size": 64, "lr": 1e-3, "patience": 10}
MIN_CONFIDENCE = 0.40             # below this the farmer app says "not sure"

# ------------------------------------------------------------------ stress
STRESS_THRESHOLDS = {"mild": 0.35, "moderate": 0.55, "severe": 0.75}   # on the 0-1 stress score
STAGE_SENSITIVITY = {"initial": 0.7, "development": 0.85, "mid": 1.0, "late": 0.6}

# ------------------------------------------------------------------ irrigation
APPLICATION_EFFICIENCY = 0.60     # canal / flood irrigation (use 0.75 sprinkler, 0.90 drip)
IRRIGATION_CLASSES_MM = {"soon": 10.0, "now": 25.0, "urgent": 45.0}   # 8-day deficit thresholds
LITRES_PER_MM_PER_ACRE = 4046.86

# ------------------------------------------------------------------ app
LANGUAGES = ["en", "hi", "kn", "te", "ta", "mr"]
