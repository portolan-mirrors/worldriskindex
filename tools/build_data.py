#!/usr/bin/env python3
"""Build the trend and archive collections from the WorldRiskIndex on HDX.

    python3 tools/build_data.py --work ../worldriskindex-work [--fresh]

Steps:

1. Read the HDX record (CKAN package_show) and download the three resources
   the build reads: the trend CSV, the CSV data archive zip and the metadata
   XLSX. Download the pinned Natural Earth 1:50m countries and check its
   sha256.
2. Dissolve the Natural Earth units by ISO 3166-1 alpha-3 code (field
   ISO_A3_EH), keeping the codes the WorldRiskIndex uses. Australia's three
   units (with the Indian Ocean Territories and the Ashmore and Cartier
   Islands) become one polygon; every other code has one unit.
3. trend: the longitudinal CSV, one row per country and year. archive: the
   stand-alone yearly CSVs from the zip, with the year from the file name and
   the publication date, methodology and notes from its read-me.csv. Values
   are copied unchanged. Only `WRI.Country`, `ISO3.Code` and `Year` are
   renamed (tools/wri.py RENAME).
4. Join the polygons on the ISO3 code, Hilbert-sort, add a bbox covering
   column and write GeoParquet 1.1 (OGC:CRS84). Tile the PMTiles from a
   column subset: the latest year with its scores for trend, W of every year
   as W_<year> for archive.
5. Parse the indicator dictionary (first sheet of the metadata XLSX).

Guards (the build stops on a failure): 193 countries in every year, years
contiguous from 2000, no duplicate country-year, every ISO3 code has a
polygon, every indicator column is in the dictionary, the archive has one
file per trend year with the trend's columns, and every style class holds at
least one country.

Files are built in a private staging directory and moved to
<work>/publish/<id>/<id>.{parquet,pmtiles} only when both collections
passed; then tools/build_report.json is written (rows, row hashes, bbox,
columns, years, class limits and counts, the dictionary, source checksums).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wri  # noqa: E402

import duckdb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "tools" / "build_report.json"
INCOMPLETE = ".promotion-incomplete"
SUFFIX = re.compile(r"_(Norm|Base)$")


def lit(value) -> str:
    """A SQL string literal."""
    return "'" + str(value).replace("'", "''") + "'"


def q(name: str) -> str:
    """A quoted SQL identifier."""
    return '"' + name.replace('"', '""') + '"'


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise SystemExit(f"guard failed: {msg}")


def http(url: str, timeout: int = 300):
    req = urllib.request.Request(url, headers={"User-Agent": wri.USER_AGENT})
    return urllib.request.urlopen(req, timeout=timeout)


def package_show() -> dict:
    with http(wri.PACKAGE_SHOW, 120) as r:
        body = json.load(r)
    check(body.get("success") is True, "HDX package_show did not succeed")
    return body["result"]


def resources(pkg: dict) -> dict:
    """The tracked resources by key; a missing or repeated name stops."""
    out = {}
    for key, name in wri.RESOURCES.items():
        hits = [r for r in pkg["resources"] if r.get("name") == name]
        check(len(hits) == 1, f"HDX record has {len(hits)} resources named {name!r}")
        out[key] = hits[0]
    return out


def valid_zip(path: Path) -> bool:
    try:
        with zipfile.ZipFile(path) as z:
            return z.testzip() is None
    except (zipfile.BadZipFile, OSError, zlib.error, EOFError, ValueError):
        return False


def download(url: str, dest: Path, fresh: bool, stamp: dict | None = None) -> Path:
    """Download url to dest. A cached copy is reused only when `fresh` is
    unset and it was downloaded for the same `stamp` (the HDX resource's url,
    size and last_modified), so a replaced resource is always fetched again."""
    side = dest.with_name(dest.name + ".source.json")
    want = json.dumps(stamp, sort_keys=True) if stamp is not None else None
    if dest.exists() and not fresh and (stamp is None or
                                        (side.exists() and side.read_text() == want)):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    print(f"download {url}", flush=True)
    with http(url) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    if dest.suffix in (".zip", ".xlsx") and not valid_zip(tmp):
        tmp.unlink()
        raise SystemExit(f"the download of {url} is not a valid zip container")
    tmp.replace(dest)
    if want is not None:
        side.write_text(want)
    else:
        side.unlink(missing_ok=True)
    return dest


def connect(memory: str = "8GB"):
    con = duckdb.connect()
    con.execute(f"SET memory_limit={lit(memory)}")
    con.execute("INSTALL spatial; LOAD spatial")
    con.execute("SET geometry_always_xy = true")
    return con


def table_hash(con, path: Path) -> str:
    """Order-independent hash of a built GeoParquet's rows, geometry
    normalized (automated-catalog-updates skill). tools/sync.py uses it."""
    return con.execute(f"""
        SELECT sum(hash(t)::HUGEINT)::VARCHAR || ':' || count(*)
        FROM (SELECT * EXCLUDE (bbox) REPLACE (ST_AsWKB(ST_Normalize(geometry)) AS geometry)
              FROM read_parquet({lit(path)})) t""").fetchone()[0]


# --- the indicator dictionary ---------------------------------------------------
def read_dictionary(xlsx: Path) -> list[dict]:
    """The first sheet of IFHV's metadata XLSX, one dict per code, as written."""
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h).strip() if h is not None else "" for h in rows[0]]
    want = ["Code", "Variable", "Type", "Unit", "Latest Year", "Data Provider", "Data Codes",
            "Last Access", "URL"]
    check(head[:len(want)] == want, f"metadata XLSX header is {head}, expected {want}")
    out = []
    for r in rows[1:]:
        if not r or r[0] is None:
            continue
        rec = {}
        for k, v in zip(want, r):
            if isinstance(v, (dt.datetime, dt.date)):
                v = v.strftime("%Y-%m-%d")
            elif isinstance(v, float) and v.is_integer():
                v = int(v)
            elif isinstance(v, str):
                v = v.strip()
                if v in ("", "-"):
                    v = None
            rec[k] = v
        out.append(rec)
    codes = [r["Code"] for r in out]
    check(len(codes) == len(set(codes)), "metadata XLSX repeats a code")
    return out


# --- the build --------------------------------------------------------------------
def load_countries(con, ne: Path) -> None:
    con.execute(f"""
        CREATE OR REPLACE TABLE countries AS
        SELECT {q(wri.NE_KEY)} AS iso3,
               ST_Multi(ST_CollectionExtract(ST_MakeValid(ST_Union_Agg(geom)), 3)) AS geometry,
               count(*) AS ne_units,
               string_agg(ADMIN, '; ' ORDER BY ADMIN) AS ne_names
        FROM ST_Read({lit(ne)})
        WHERE {q(wri.NE_KEY)} IN (SELECT DISTINCT iso3 FROM trend_raw)
        GROUP BY 1""")


def read_trend(con, path: Path) -> list[str]:
    con.execute(f"""CREATE OR REPLACE TABLE trend_raw AS
                    SELECT * RENAME ({', '.join(f'{q(k)} AS {q(v)}' for k, v in wri.RENAME.items())})
                    FROM read_csv({lit(path)}, header=true, sample_size=-1)""")
    return [r[0] for r in con.execute("DESCRIBE trend_raw").fetchall()]


def read_archive(con, zip_path: Path, staging: Path) -> tuple[list[str], dict]:
    """Extract the yearly CSVs and their read-me.csv; return (columns, read-me)."""
    out = staging / "archive-src"
    out.mkdir()
    readme = None
    files = {}
    with zipfile.ZipFile(zip_path) as z:
        for m in z.infolist():
            p = Path(m.filename)
            if p.is_absolute() or ".." in p.parts:
                raise SystemExit(f"unsafe member name in zip: {m.filename}")
            if m.is_dir():
                continue
            if p.name == "read-me.csv":
                readme = z.read(m).decode("utf-8-sig")
                continue
            hit = re.fullmatch(r"worldriskindex-(\d{4})\.csv", p.name)
            check(hit is not None, f"unexpected file {m.filename} in the CSV data archive")
            dest = out / p.name
            dest.write_bytes(z.read(m))
            files[int(hit[1])] = dest
    check(readme is not None, "the CSV data archive has no read-me.csv")
    meta = {}
    for r in csv.DictReader(io.StringIO(readme)):
        hit = re.fullmatch(r"WorldRiskIndex (\d{4})", r["File.Name"].strip())
        check(hit is not None, f"read-me.csv names {r['File.Name']!r}")
        meta[int(hit[1])] = {"publication_date": r["Publication.Date"].strip(),
                             "methodology": r["Methodology"].strip(),
                             "notes": r["Notes"].strip()}
    check(sorted(meta) == sorted(files), f"read-me.csv lists {sorted(meta)}, the zip holds "
          f"{sorted(files)}")
    con.execute("CREATE OR REPLACE TABLE archive_meta (year INTEGER, source_file VARCHAR, "
                "publication_date VARCHAR, methodology VARCHAR, notes VARCHAR)")
    for y, m in sorted(meta.items()):
        con.execute("INSERT INTO archive_meta VALUES (?, ?, ?, ?, ?)",
                    [y, files[y].name, m["publication_date"], m["methodology"], m["notes"]])
    ren = {k: v for k, v in wri.RENAME.items() if k != "Year"}
    glob = str(out / "worldriskindex-*.csv")
    con.execute(f"""CREATE OR REPLACE TABLE archive_raw AS
                    SELECT * EXCLUDE (filename)
                             RENAME ({', '.join(f'{q(k)} AS {q(v)}' for k, v in ren.items())}),
                           regexp_extract(filename, 'worldriskindex-(\\d{{4}})\\.csv$', 1)::INTEGER
                             AS year
                    FROM read_csv({lit(glob)}, header=true, sample_size=-1, filename=true)""")
    return [r[0] for r in con.execute("DESCRIBE archive_raw").fetchall()], meta


def guard_table(con, table: str, years: list[int]) -> None:
    n = con.execute(f"SELECT count(*), count(DISTINCT (iso3, year)) FROM {table}").fetchone()
    check(n[0] == n[1], f"{table}: {n[0] - n[1]} repeated country-year rows")
    bad = con.execute(f"""SELECT year, count(*) FROM {table} GROUP BY 1
                          HAVING count(*) != {wri.COUNTRIES} ORDER BY 1""").fetchall()
    check(not bad, f"{table}: years without {wri.COUNTRIES} countries: {bad}")
    got = [r[0] for r in con.execute(f"SELECT DISTINCT year FROM {table} ORDER BY 1").fetchall()]
    check(got == years, f"{table}: years {got[:3]}..{got[-3:]}, expected {years[0]}..{years[-1]}")
    nulls = con.execute(f"SELECT count(*) FROM {table} WHERE W IS NULL OR iso3 IS NULL").fetchone()[0]
    check(nulls == 0, f"{table}: {nulls} rows with a null W or iso3")


def write_geoparquet(con, select_sql: str, final: Path) -> None:
    ext = con.execute(f"""SELECT min(ST_XMin(geometry)), min(ST_YMin(geometry)),
                                 max(ST_XMax(geometry)), max(ST_YMax(geometry))
                          FROM ({select_sql})""").fetchone()
    gtypes = sorted({r[0] for r in con.execute(
        f"SELECT DISTINCT ST_GeometryType(geometry)::VARCHAR FROM ({select_sql})").fetchall()})
    check(gtypes == ["MULTIPOLYGON"], f"{final.name}: geometry types {gtypes}")
    geo = {"version": "1.1.0", "primary_column": "geometry",
           "columns": {"geometry": {
               "encoding": "WKB", "geometry_types": ["MultiPolygon"],
               "bbox": [float(v) for v in ext],
               "covering": {"bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}}}}}
    con.execute(f"""
        COPY (
          SELECT * EXCLUDE (geometry), ST_AsWKB(geometry) AS geometry,
                 struct_pack(xmin := ST_XMin(geometry), ymin := ST_YMin(geometry),
                             xmax := ST_XMax(geometry), ymax := ST_YMax(geometry)) AS bbox
          FROM ({select_sql})
          ORDER BY ST_Hilbert(ST_Centroid(geometry),
                              ST_Extent(ST_MakeEnvelope(-180, -90, 180, 90))), iso3, year
        ) TO {lit(final)} (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 1024,
                        GEOPARQUET_VERSION 'NONE', KV_METADATA {{geo: {lit(json.dumps(geo))}}})""")


def resolve_breaks(con, st: dict, table: str) -> list[float]:
    kind = st["breaks"]
    if kind == "change":
        return list(wri.CHANGE_BREAKS)
    if kind in wri.REPORT_CLASSES:
        return list(wri.REPORT_CLASSES[kind])
    if kind == wri.QUINTILE:
        qs = con.execute(f"SELECT quantile_cont({q(st['column'])}, [0.2, 0.4, 0.6, 0.8]) "
                         f"FROM {table}").fetchone()[0]
        return [round(float(v), 2) for v in qs]
    raise SystemExit(f"unknown breaks {kind!r}")


def class_counts(con, table: str, column: str, breaks: list[float]) -> list[int]:
    """Countries per class, with MapLibre `step` semantics (a value equal to a
    break falls in the class above it)."""
    cases = " ".join(f"WHEN {q(column)} < {b} THEN {i}" for i, b in enumerate(breaks))
    rows = dict(con.execute(f"""SELECT CASE {cases} ELSE {len(breaks)} END AS k, count(*)
                                FROM {table} WHERE {q(column)} IS NOT NULL GROUP BY 1""").fetchall())
    return [rows.get(i, 0) for i in range(len(breaks) + 1)]


def tile(con, table: str, cols: list[str], out_dir: Path, cid: str) -> None:
    fgb = out_dir / f"{cid}.fgb"
    con.execute(f"""COPY (SELECT {', '.join(q(c) for c in cols)}, geometry FROM {table})
                    TO {lit(fgb)} (FORMAT gdal, DRIVER 'FlatGeobuf', SRS 'EPSG:4326')""")
    pm = out_dir / f"{cid}.pmtiles"
    subprocess.run(["tippecanoe", "-o", str(pm), "--force", "-q", "-l", cid,
                    *wri.TIPPECANOE_ARGS, str(fgb)], check=True)
    fgb.unlink()


def build(con, src: dict, ne: Path, staging: Path, tiles: bool = True) -> dict:
    report: dict = {}
    trend_cols = read_trend(con, src["trend_csv"])
    dictionary = read_dictionary(src["meta_xlsx"])
    codes = {d["Code"] for d in dictionary}
    ind = trend_cols[3:]
    check(trend_cols[:3] == ["country", "iso3", "year"],
          f"trend CSV starts with {trend_cols[:3]}")
    missing = [c for c in ind if SUFFIX.sub("", c) not in codes]
    check(not missing, f"indicator columns not in the metadata XLSX: {missing}")
    for st in wri.STYLES["trend"]:
        base = st["column"]
        check(base in ind or base == "W_change_2000", f"style column {base} missing")
    latest = con.execute("SELECT max(year) FROM trend_raw").fetchone()[0]
    years = list(range(wri.FIRST_YEAR, latest + 1))
    guard_table(con, "trend_raw", years)

    load_countries(con, ne)
    nomatch = [r[0] for r in con.execute(
        "SELECT DISTINCT iso3 FROM trend_raw WHERE iso3 NOT IN (SELECT iso3 FROM countries) "
        "ORDER BY 1").fetchall()]
    check(not nomatch, f"ISO3 codes without a Natural Earth polygon: {nomatch}")
    multi = con.execute("SELECT iso3, ne_names FROM countries WHERE ne_units > 1 "
                        "ORDER BY 1").fetchall()

    arch_cols, readme = read_archive(con, src["archive_csv"], staging)
    check(sorted(readme) == years, f"the archive holds {sorted(readme)}, the trend {years}")
    want = [c for c in trend_cols if c != "year"] + ["year"]
    check(arch_cols == want, "the archive CSVs do not have the trend's columns")
    guard_table(con, "archive_raw", years)

    # trend and archive, with geometry
    con.execute("""CREATE OR REPLACE TABLE trend AS
                   SELECT t.*, c.geometry FROM trend_raw t JOIN countries c USING (iso3)""")
    con.execute("""CREATE OR REPLACE TABLE archive AS
                   SELECT a.country, a.iso3, a.year, m.source_file, m.publication_date,
                          m.methodology, m.notes, a.* EXCLUDE (country, iso3, year), c.geometry
                   FROM archive_raw a JOIN archive_meta m USING (year)
                   JOIN countries c USING (iso3)""")
    differing = con.execute(f"""
        SELECT count(*) FROM trend t JOIN archive a USING (iso3, year)
        WHERE {' OR '.join(f't.{q(c)} IS DISTINCT FROM a.{q(c)}' for c in ind)}""").fetchone()[0]

    # tile tables
    con.execute(f"""CREATE OR REPLACE TABLE trend_tiles AS
                    SELECT l.iso3, l.country, l.year, l.W, l.E, l.V, l.S, l.C, l.A,
                           round(l.W - f.W, 2) AS W_change_2000, l.geometry
                    FROM trend l JOIN trend f ON l.iso3 = f.iso3 AND f.year = {wri.FIRST_YEAR}
                    WHERE l.year = {latest}""")
    pivots = ", ".join(f"max(W) FILTER (WHERE year = {y}) AS W_{y}" for y in years)
    con.execute(f"""CREATE OR REPLACE TABLE archive_tiles AS
                    SELECT iso3, any_value(country) AS country, {pivots},
                           any_value(geometry) AS geometry
                    FROM archive GROUP BY iso3""")

    for cid in wri.COLLECTIONS:
        d = staging / cid
        d.mkdir()
        final = d / f"{cid}.parquet"
        write_geoparquet(con, f"SELECT * FROM {cid}", final)
        if tiles:
            subprocess.run(["gpio", "check", "all", str(final)], check=True,
                           stdout=subprocess.DEVNULL)
        styles = {}
        for st in wri.STYLES[cid]:
            check(st["column"] in [r[0] for r in con.execute(
                f"DESCRIBE {cid}_tiles").fetchall()], f"{cid}: no tile column {st['column']}")
            br = resolve_breaks(con, st, f"{cid}_tiles")
            counts = class_counts(con, f"{cid}_tiles", st["column"], br)
            check(all(counts), f"{cid}/{st['id']}: an empty class {counts} (the legend rule)")
            styles[st["id"]] = {"breaks": br, "counts": counts}
        tile_cols = [r[0] for r in con.execute(f"DESCRIBE {cid}_tiles").fetchall()
                     if r[0] != "geometry"]
        bbox = con.execute(f"""SELECT min(bbox.xmin), min(bbox.ymin), max(bbox.xmax),
                                      max(bbox.ymax) FROM read_parquet({lit(final)})""").fetchone()
        report[cid] = {
            "rows": con.execute(f"SELECT count(*) FROM read_parquet({lit(final)})").fetchone()[0],
            "countries": con.execute(f"SELECT count(DISTINCT iso3) FROM {cid}").fetchone()[0],
            "years": [years[0], years[-1]],
            "row_hash": table_hash(con, final),
            "bbox": [round(v, 6) for v in bbox],
            "columns": [[r[0], r[1]] for r in con.execute(
                f"DESCRIBE SELECT * FROM read_parquet({lit(final)})").fetchall()],
            "tile_columns": tile_cols,
            "styles": styles,
        }
        if tiles:
            tile(con, f"{cid}_tiles", tile_cols, d, cid)
        print(f"   {cid}: {report[cid]['rows']} rows, hash {report[cid]['row_hash']}", flush=True)
    report["archive"]["readme"] = {str(y): m for y, m in sorted(readme.items())}
    report["archive"]["rows_differing_from_trend"] = differing
    report["_dictionary"] = dictionary
    report["_countries"] = {"multi_unit": [[a, b] for a, b in multi]}
    report["_latest_year"] = latest
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--work", type=Path, required=True, help="work dir (src/ and publish/)")
    ap.add_argument("--fresh", action="store_true", help="download the sources again")
    ap.add_argument("--memory", default="8GB", help="DuckDB memory limit")
    args = ap.parse_args()
    work = args.work.resolve()
    pkg = package_show()
    res = resources(pkg)
    src, source = {}, {"package_metadata_modified": pkg["metadata_modified"]}
    for key in wri.BUILD_RESOURCES:
        r = res[key]
        name = Path(urllib.request.urlparse(r["url"]).path).name
        stamp = {k: r.get(k) for k in ("url", "size", "last_modified")}
        path = download(r["url"], work / "src" / name, args.fresh, stamp)
        src[key] = path
        source[key] = {"url": r["url"], "file": name, "sha256": sha256(path),
                       "size": path.stat().st_size, "last_modified": r.get("last_modified")}
    ne = download(wri.NE_URL, work / "src" / Path(wri.NE_URL).name, False)
    check(sha256(ne) == wri.NE_SHA256, f"{ne} does not match the pinned Natural Earth sha256")

    con = connect(args.memory)
    publish = work / "publish"
    staging = Path(tempfile.mkdtemp(prefix=".build-", dir=work))
    try:
        report = build(con, src, ne, staging)
        report["_source"] = source
        tmp = REPORT.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str) + "\n")
        publish.mkdir(parents=True, exist_ok=True)
        marker = publish / INCOMPLETE
        marker.write_text(source["trend_csv"]["sha256"] + "\n")
        for cid in wri.COLLECTIONS:
            dest = publish / cid
            dest.mkdir(parents=True, exist_ok=True)
            for f in (staging / cid).iterdir():
                f.replace(dest / f.name)
        tmp.replace(REPORT)
        marker.unlink()
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        REPORT.with_suffix(".json.tmp").unlink(missing_ok=True)
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main()
