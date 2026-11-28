"""Passes the land-cover result into the crop cross-check. Run once from the backend folder: python update_check.py"""
from pathlib import Path

EDITS = {
    "api/store.py": [
        ('        periods = self.meta["periods"]\n        if not force:',
         '        periods = self.meta["periods"]\n        lc = None\n        if not force:'),
        ('model_valid=True, area_m2=shape["area_m2"] if shape else None)',
         'model_valid=True, area_m2=shape["area_m2"] if shape else None, landcover=lc)'),
        ('sown_now=False, area_m2=None):', 'sown_now=False, area_m2=None, landcover=None):'),
        ('top3, model_valid, sown_now)', 'top3, model_valid, sown_now, landcover)'),
    ],
    "api/live.py": [
        ('sown_now=sown_now, area_m2=shape["area_m2"] if shape else None)',
         'sown_now=sown_now, area_m2=shape["area_m2"] if shape else None, landcover=lc)'),
    ],
}

for name, edits in EDITS.items():
    f = Path(name)
    text = f.read_text(encoding="utf-8")
    for old, new in edits:
        if new in text:
            print(f"{name}: already updated")
        elif text.count(old) == 1:
            text = text.replace(old, new)
            print(f"{name}: updated")
        else:
            print(f"{name}: PROBLEM - could not find the line to change, send this to Claude")
    f.write_text(text, encoding="utf-8")