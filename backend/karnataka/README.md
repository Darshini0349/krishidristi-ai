# Karnataka crop model (add-on)

A second crop model, only for Karnataka, trained on the government Karnataka Crop Survey.
The original model (north India) and all other files stay as they were.

## How the app uses it
- Only for a field **in Karnataka**, only when the original model **cannot** name the crop, and only if a
  Karnataka model has been trained. Otherwise the app behaves exactly as before.
- One model per season (kharif from 1 June, rabi from 16 October, summer from 1 February).
  It is asked once about 4 months of the season are visible.
- Mandya and Mysuru: all their plots are used, they count double in training, and they get their own test score.
- Turn it off without deleting anything: set `KD_KARNATAKA=off` before starting the server
  (PowerShell: `$env:KD_KARNATAKA="off"`).

## Steps (in the `backend` folder, venv on)
1. Download the crop survey CSV files from karnataka.data.gov.in (search "Crop Survey Mandya", "Crop Survey Mysore",
   then a few other districts) and put them in `datasets/karnataka/raw/`.
2. `python -m karnataka labels`: cleans them and prints how many plots per crop and season.
3. `python -m karnataka extract --focus`: satellite data for the Mandya / Mysuru plots first (Earth Engine).
   Then `python -m karnataka extract` for the rest. You can stop it and start it again; it continues where it stopped.
4. `python -m karnataka check`: makes sure the numbers match what the app itself reads.
5. `python -m karnataka train`: trains and tests. Results: `outputs/karnataka/metrics_<season>.json` and the
   Accuracy page.
6. Restart the server.

`python -m karnataka status` shows what is done so far.
