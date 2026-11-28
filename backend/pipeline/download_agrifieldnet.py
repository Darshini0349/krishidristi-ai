"""
Download the AgriFieldNet crop labels (train_labels only, ~2,400 small GeoTIFFs) from the public
Azure copy used by torchgeo. Needs nothing but Python.

    python run_pipeline.py agrifieldnet
"""
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed

import config

ACCOUNT = "https://radiantearth.blob.core.windows.net/mlhub"
PREFIX = "ref_agrifieldnet_competition_v1/train_labels/"


def _get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as exc:
            if k == tries - 1:
                raise
            print(f"  retry ({exc})")
            time.sleep(2 * (k + 1))


def list_blobs(prefix):
    names, marker = [], ""
    while True:
        q = {"restype": "container", "comp": "list", "prefix": prefix, "maxresults": "5000"}
        if marker:
            q["marker"] = marker
        root = ET.fromstring(_get(f"{ACCOUNT}?{urllib.parse.urlencode(q)}"))
        names += [b.findtext("Name") for b in root.iter("Blob")]
        marker = root.findtext("NextMarker") or ""
        if not marker:
            return names


def download(workers=8):
    out = config.LABELS_DIR / "agrifieldnet" / "train_labels"
    out.mkdir(parents=True, exist_ok=True)
    print(f"  listing {ACCOUNT}/{PREFIX} ...")
    try:
        names = [n for n in list_blobs(PREFIX) if n.lower().endswith(".tif")]
    except Exception as exc:
        raise SystemExit(f"Could not list the AgriFieldNet files ({exc}). Check your internet connection.")
    if not names:
        top = sorted({n.split("/")[1] for n in list_blobs("ref_agrifieldnet_competition_v1/") if n.count("/") > 1})
        raise SystemExit(f"No label files under {PREFIX}. Folders found: {top}")
    todo = [n for n in names if not (out / n.split("/")[-1]).exists()]
    print(f"  {len(names)} label files, {len(names) - len(todo)} already downloaded, fetching {len(todo)}")

    def fetch(name):
        data = _get(f"{ACCOUNT}/{urllib.parse.quote(name)}")
        (out / name.split("/")[-1]).write_bytes(data)

    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for f in as_completed([ex.submit(fetch, n) for n in todo]):
            f.result()
            done += 1
            if done % 200 == 0 or done == len(todo):
                print(f"  {done}/{len(todo)}")
    print(f"  saved to {out}")