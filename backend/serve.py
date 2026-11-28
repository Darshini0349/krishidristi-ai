"""
Start KrishiDrishti on a server (Render, or any Docker host).

On a server there is no browser to run `earthengine authenticate`, so Earth Engine logs in with a Google Cloud
service-account key. Give it in ONE of these ways (never put the key in GitHub):
  * a secret file  /etc/secrets/ee-key.json      (Render: Environment > Secret Files, name it ee-key.json)
  * an environment variable EE_SERVICE_ACCOUNT_KEY holding the whole JSON text
On your own PC keep using `uvicorn api.main:app --port 8000` - this file is not needed there.
"""
import json
import os
from pathlib import Path

import uvicorn

from api import live
from api.main import app


def _key_text():
    if os.environ.get("EE_SERVICE_ACCOUNT_KEY"):
        return os.environ["EE_SERVICE_ACCOUNT_KEY"]
    path = Path(os.environ.get("EE_KEY_FILE", "/etc/secrets/ee-key.json"))
    return path.read_text() if path.exists() else None


key = _key_text()
if key:
    try:
        import ee
        info = json.loads(key)
        creds = ee.ServiceAccountCredentials(info["client_email"], key_data=key)
        ee.Initialize(creds, project=info.get("project_id") or live.EE_PROJECT)
        live._state["ee"] = ee
        print("Earth Engine: logged in as", info["client_email"])
    except Exception as exc:  # noqa: BLE001 - keep serving; live mode will report the problem
        print("Earth Engine login failed:", exc)
else:
    print("No Earth Engine key found - live mode will not work (see the top of serve.py)")

uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
