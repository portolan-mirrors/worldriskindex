#!/usr/bin/env python3
"""Behaviour of tools/build_data.py on a tiny synthetic release.

No download: the test writes a five-country trend CSV, an archive zip with a
read-me.csv, a metadata XLSX and a Natural Earth-like GeoJSON, then runs
build() without tiling. It checks the joins, the dissolve of two units with
one code, the read-me fields, the trend-archive comparison, and that each
guard stops the build: a code with no polygon, a column missing from the
dictionary, a missing archive year, a repeated country-year and an empty
style class.

    python3 tests/test_build.py
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import importlib.util

if importlib.util.find_spec("duckdb") is None or importlib.util.find_spec("openpyxl") is None:
    print("skip: duckdb or openpyxl not installed (pip install -r requirements.txt)")
    raise SystemExit(0)

import openpyxl  # noqa: E402

import build_data as bd  # noqa: E402
import wri  # noqa: E402

errors: list[str] = []


def ok(cond: bool, msg: str) -> None:
    print(("ok    " if cond else "FAIL  ") + msg)
    if not cond:
        errors.append(msg)


ISO = ["AAA", "BBB", "CCC", "DDD", "EEE"]
W = {"AAA": 1.0, "BBB": 3.0, "CCC": 5.0, "DDD": 10.0, "EEE": 20.0}  # one per W class
YEARS = [2000, 2001]
HEAD = ["WRI.Country", "ISO3.Code", "Year", "W", "E", "V", "S", "C", "A", "EI_01a_Norm",
        "EI_01a_Base"]


def row(iso: str, year: int) -> list:
    w = W[iso] + (year - 2000) * 0.01
    return [f"Country {iso}", iso, year, w, w, w, w, w, w, 50.0, 1234.5]


def csv_text(rows, head) -> str:
    return "\n".join(",".join(f'"{v}"' if isinstance(v, str) else str(v) for v in r)
                     for r in [head, *rows]) + "\n"


def write_release(d: Path, *, trend_rows=None, years=None, extra_col=False, ne_skip=None):
    trend_rows = trend_rows or [row(i, y) for y in YEARS for i in ISO]
    head = HEAD + (["XX_99_Norm"] if extra_col else [])
    if extra_col:
        trend_rows = [r + [1.0] for r in trend_rows]
    (d / "trend.csv").write_text(csv_text(trend_rows, head))
    years = years or YEARS
    with zipfile.ZipFile(d / "archive.zip", "w") as z:
        z.writestr("worldriskindex-datasets/read-me.csv", csv_text(
            [[f"WorldRiskIndex {y}", "23th September 2026", "Revision 2026",
              "Retroactive calculation"] for y in years],
            ["File.Name", "Publication.Date", "Methodology", "Notes"]))
        ahead = [h for h in head if h != "Year"]
        for y in years:
            rows = [[v for k, v in zip(head, r) if k != "Year"] for r in trend_rows if r[2] == y]
            z.writestr(f"worldriskindex-datasets/worldriskindex-{y}.csv", csv_text(rows, ahead))
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Code", "Variable", "Type", "Unit", "Latest Year", "Data Provider",
               "Data Codes", "Last Access", "URL"])
    for code, typ in (("W", "Index"), ("E", "Sphere"), ("V", "Sphere"), ("S", "Dimension"),
                      ("C", "Dimension"), ("A", "Dimension"), ("EI_01a", "Indicator")):
        ws.append([code, f"Name {code}", typ, "Number", 2026, "Own Calculations", "-", None, None])
    wb.save(d / "meta.xlsx")
    feats = []
    for k, iso in enumerate(ISO):
        if iso == ne_skip:
            continue
        x = k * 2
        feats.append({"type": "Feature", "properties": {"ISO_A3_EH": iso, "ADMIN": f"Land {iso}"},
                      "geometry": {"type": "Polygon", "coordinates": [[[x, 0], [x + 1, 0],
                                                                       [x + 1, 1], [x, 1], [x, 0]]]}})
    # A second unit with the code AAA, dissolved into one polygon.
    feats.append({"type": "Feature", "properties": {"ISO_A3_EH": "AAA", "ADMIN": "Isle of AAA"},
                  "geometry": {"type": "Polygon", "coordinates": [[[0, 5], [1, 5], [1, 6],
                                                                   [0, 6], [0, 5]]]}})
    (d / "ne.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    return {"trend_csv": d / "trend.csv", "archive_csv": d / "archive.zip",
            "meta_xlsx": d / "meta.xlsx"}, d / "ne.geojson"


def run(**kw):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        src, ne = write_release(d, **kw)
        staging = d / "staging"
        staging.mkdir()
        return bd.build(bd.connect("1GB"), src, ne, staging, tiles=False)


def stops(msg: str, **kw) -> None:
    try:
        run(**kw)
    except SystemExit as exc:
        ok("guard failed" in str(exc), f"{msg} stops the build ({str(exc)[:70]})")
        return
    ok(False, f"{msg} stops the build")


saved = (wri.COUNTRIES, copy.deepcopy(wri.STYLES))
wri.COUNTRIES = len(ISO)
wri.STYLES = {"trend": [s for s in saved[1]["trend"] if s["id"] == "worldriskindex"],
              "archive": [s for s in saved[1]["archive"] if s["id"] == "worldriskindex-2000"]}
try:
    rep = run()
    ok(rep["trend"]["rows"] == 10 and rep["archive"]["rows"] == 10, "ten rows in each collection")
    ok(rep["trend"]["years"] == [2000, 2001], "years from the data")
    ok(rep["archive"]["rows_differing_from_trend"] == 0, "the archive matches the trend")
    ok(rep["_countries"]["multi_unit"] == [["AAA", "Isle of AAA; Land AAA"]],
       "two units with one code are dissolved and reported")
    ok(rep["archive"]["readme"]["2000"]["methodology"] == "Revision 2026", "read-me fields kept")
    cols = [c for c, _ in rep["archive"]["columns"]]
    ok(cols[:7] == ["country", "iso3", "year", "source_file", "publication_date",
                    "methodology", "notes"], "archive column order")
    ok([c for c, _ in rep["trend"]["columns"]][:3] == ["country", "iso3", "year"],
       "identifier columns renamed")
    ok(rep["trend"]["styles"]["worldriskindex"]["counts"] == [1, 1, 1, 1, 1],
       "one country per W class")
    ok("W_2001" in rep["archive"]["tile_columns"], "archive tiles hold W per year")
    ok("W_change_2000" in rep["trend"]["tile_columns"], "trend tiles hold the change since 2000")
    stops("a code with no polygon", ne_skip="CCC")
    stops("a column missing from the dictionary", extra_col=True)
    stops("a missing archive year", years=[2000])
    stops("a repeated country-year",
          trend_rows=[row(i, y) for y in YEARS for i in ISO] + [row("AAA", 2000)])
    flat = [row(i, y) for y in YEARS for i in ISO]
    for r in flat:
        r[3] = 1.0
    stops("an empty style class", trend_rows=flat)
finally:
    wri.COUNTRIES, wri.STYLES = saved

if errors:
    raise SystemExit(1)
print("build tests passed")
