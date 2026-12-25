#!/usr/bin/env python3
"""Layout, item-mirror and style gates for every collection.

1. Each collection holds one GeoParquet file, so it MUST expose it as a
   collection-level `data` asset with no items (PORTO-CORE-017, rashid
   PTL-COL-001). A collection that gains item links MUST also publish an
   `items.parquet` stac-geoparquet mirror with role `collection-mirror`
   (PORTO-FMT-040, PORTO-FMT-041); the test fails if one is missing.
2. Each collection has a PMTiles link with layers, exactly one default style,
   a thumbnail, a source asset and the metadata XLSX asset, and every asset
   carries file:size and file:checksum.
3. The style assets are exactly the styles in tools/wri.py, with the default
   role where it says so. Each fill is a `step` on the style's column with
   the class limits tools/build_data.py recorded, the column is in the
   PMTiles, and every class holds at least one country (the legend rule).

    python3 tests/test_layout.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import wri  # noqa: E402

failures = []


def fail(msg: str) -> None:
    failures.append(msg)
    print(f"FAIL  {msg}")


report = json.loads((ROOT / "tools" / "build_report.json").read_text())
root = json.loads((ROOT / "catalog" / "catalog.json").read_text())
children = [(ROOT / "catalog" / link["href"]).resolve()
            for link in root["links"] if link["rel"] == "child"]
expected = [(ROOT / "catalog" / cid / "collection.json").resolve() for cid in wri.COLLECTIONS]
if sorted(children) != sorted(expected) or len(set(children)) != len(children):
    fail(f"root child links {children} are not exactly {expected}")
if not any(link["rel"] == "related" and "global-drought-hazard" in link["href"]
           for link in root["links"]):
    fail("root: no related link to global-drought-hazard")

for cid in wri.COLLECTIONS:
    path = next((c for c in children if c.parent.name == cid), None)
    if path is None or not path.exists():
        fail(f"{cid}: no collection.json reachable from the root catalog")
        continue
    coll = json.loads(path.read_text())
    if coll.get("id") != cid:
        fail(f"{path}: id {coll.get('id')!r}, expected {cid!r}")
    assets = coll["assets"]
    items = [link for link in coll["links"] if link["rel"] == "item"]
    data = [k for k, a in assets.items() if "data" in a.get("roles", [])]
    if items:
        mirror = [a for a in assets.values() if "collection-mirror" in a.get("roles", [])
                  and a["href"].endswith("items.parquet")]
        if not mirror:
            fail(f"{cid}: has {len(items)} items but no items.parquet collection-mirror asset")
    elif data != ["data"]:
        fail(f"{cid}: single-file collection needs exactly one collection-level data asset, has {data}")
    for sub in (ROOT / "catalog" / cid).iterdir():
        if sub.is_dir() and sub.name != "styles" and any(sub.glob("*.json")):
            fail(f"{cid}: unexpected item directory {sub.name}")
    for key, a in assets.items():
        if "file:size" not in a or "file:checksum" not in a:
            fail(f"{cid}/{key}: no file:size or file:checksum")
    for key in ("source", "indicator-metadata", "thumbnail", "pmtiles"):
        if key not in assets:
            fail(f"{cid}: no {key} asset")

    pm = [link for link in coll["links"] if link["rel"] == "pmtiles"]
    if len(pm) != 1 or pm[0].get("pmtiles:layers") != [cid]:
        fail(f"{cid}: needs one pmtiles link with pmtiles:layers [{cid}]")
    defaults = [k for k, a in assets.items() if {"style", "default"} <= set(a.get("roles", []))]
    if len(defaults) != 1:
        fail(f"{cid}: {len(defaults)} default styles")

    rep = report[cid]
    styles = {k: a for k, a in assets.items() if "style" in a.get("roles", [])}
    want = {f"style-{st['id']}" for st in wri.STYLES[cid]}
    if set(styles) != want:
        fail(f"{cid}: style assets {sorted(styles)}, expected {sorted(want)}")
    for st in wri.STYLES[cid]:
        asset = styles.get(f"style-{st['id']}")
        if asset is None:
            continue
        if asset["href"] != f"./styles/{st['id']}.json":
            fail(f"{cid}/{st['id']}: style asset href {asset['href']}")
        if ("default" in asset["roles"]) != bool(st["default"]):
            fail(f"{cid}/{st['id']}: default role does not match tools/wri.py")
        style = json.loads((path.parent / asset["href"]).read_text())
        fill = next(layer for layer in style["layers"] if layer["type"] == "fill")
        expr = fill["paint"]["fill-color"]
        measured = rep["styles"][st["id"]]
        if expr[:2] != ["step", ["get", st["column"]]]:
            fail(f"{cid}/{st['id']}: fill-color is not a step on {st['column']}")
            continue
        if expr[3::2] != measured["breaks"]:
            fail(f"{cid}/{st['id']}: step limits {expr[3::2]} differ from the build report "
                 f"{measured['breaks']}")
        if len(measured["counts"]) != len(expr[2::2]) or not all(measured["counts"]):
            fail(f"{cid}/{st['id']}: a legend class holds no country {measured['counts']}")
        if st["column"] not in rep["tile_columns"]:
            fail(f"{cid}/{st['id']}: {st['column']} is not in the PMTiles")
        if style["sources"][cid]["url"] != f"pmtiles://../{cid}.pmtiles":
            fail(f"{cid}/{st['id']}: source url {style['sources'][cid]['url']}")
        if fill.get("source-layer") != cid:
            fail(f"{cid}/{st['id']}: source-layer {fill.get('source-layer')}")
    print(f"ok    {cid}")

if failures:
    raise SystemExit(1)
print("layout, item-mirror and style gates passed")
