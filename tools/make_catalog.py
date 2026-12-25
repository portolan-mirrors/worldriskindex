#!/usr/bin/env python3
"""Write the STAC metadata, styles and READMEs under catalog/.

    python3 tools/make_catalog.py [--data-dir ../worldriskindex-work/publish]

Inputs:
  tools/wri.py                shared facts, styles, palettes
  tools/upstream.json         what the last sync saw on HDX (resource dates)
  tools/build_report.json     what the last build measured (rows, hashes, bbox,
                              columns, class limits and counts, the indicator
                              dictionary, source checksums)
  <data-dir>/<id>/<id>.*      the built files, for file:size and checksums.
                              Without --data-dir the sizes and checksums
                              already in collection.json are kept.

Generated, never hand-edited: catalog.json, every collection.json, every
styles/*.json and every README.md. The AGENTS.md files are hand-written and
this script never touches them. Running it twice changes nothing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wri  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CAT = ROOT / "catalog"
SLUG = wri.SLUG
PUBLIC = f"https://data.source.coop/portolan-mirrors/{SLUG}"
HOSTING = f"https://source.coop/portolan-mirrors/{SLUG}"
REPO = f"https://github.com/portolan-mirrors/{SLUG}"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
SCHEMA = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
EXT = [SCHEMA,
       "https://stac-extensions.github.io/file/v2.1.0/schema.json",
       "https://stac-extensions.github.io/table/v1.2.0/schema.json",
       "https://stac-extensions.github.io/web-map-links/v1.3.0/schema.json",
       "https://stac-extensions.github.io/scientific/v1.0.0/schema.json"]
DROUGHT = "https://data.source.coop/portolan-mirrors/global-drought-hazard/catalog.json"
CITATION = (f"Bündnis Entwicklung Hilft / IFHV ({wri.EDITION}): WorldRiskReport {wri.EDITION}. "
            f"Berlin: Bündnis Entwicklung Hilft. ISBN {wri.REPORT_ISBN}.")
ATTRIBUTION = ("WorldRiskIndex by Bündnis Entwicklung Hilft and the Institute for International "
               "Law of Peace and Armed Conflict (IFHV), Ruhr University Bochum, CC BY 4.0. "
               "Country polygons: Natural Earth")

PROVIDERS = [
    {"name": "Bündnis Entwicklung Hilft",
     "description": "Publishes the WorldRiskReport, with the WorldRiskIndex, every year since "
                    "2011.",
     "roles": ["producer", "licensor"],
     "url": wri.PRODUCER_PAGE},
    {"name": "Institute for International Law of Peace and Armed Conflict (IFHV), Ruhr "
             "University Bochum",
     "description": "Has developed and calculated the WorldRiskIndex since 2018 and uploads "
                    "the data to the Humanitarian Data Exchange.",
     "roles": ["producer", "licensor", "processor"],
     "url": wri.IFHV_PAGE},
    {"name": "Portolan Mirrors",
     "description": "Joins the WorldRiskIndex tables to Natural Earth country polygons, "
                    "converts them to GeoParquet and PMTiles, writes the documentation and map "
                    "styles, and hosts the mirror on Source Cooperative. Values are copied "
                    "unchanged; see the processing notes.",
     "roles": ["processor", "host"],
     "url": REPO,
     "email": wri.CONTACT},
]

TYPE_MAP = {"VARCHAR": "string", "BIGINT": "int64", "INTEGER": "int32", "DOUBLE": "float64",
            "BLOB": "binary"}


def col_type(t: str) -> str:
    if t.startswith("STRUCT"):
        return "struct"
    if t.startswith("GEOMETRY"):
        return "geometry"
    return TYPE_MAP[t]


# --- helpers -----------------------------------------------------------------
def multihash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "1220" + h.hexdigest()


def file_info(path: Path) -> dict:
    return {"file:size": path.stat().st_size, "file:checksum": multihash(path)}


def browser(url: str) -> str:
    return BROWSER + url.removeprefix("https://")


def nav_links(json_url: str, title: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(json_url), "type": "text/html",
         "title": f"{title} in the Portolan data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": REPO + "/issues", "type": "text/html", "title": "Issue tracker"},
        {"rel": "about", "href": HOSTING, "type": "text/html",
         "title": "Hosting page on Source Cooperative"},
    ]


def nav_line(json_url: str) -> str:
    return (f"[Open in data browser]({browser(json_url)}) · [Source repository]({REPO}) · "
            f"[Report a problem]({REPO}/issues) · [Hosting repository]({HOSTING})")


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def write_text(path: Path, text: str) -> None:
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def md(text) -> str:
    """A value for a Markdown table cell."""
    return "" if text is None else str(text).replace("|", "\\|").replace("\n", " ")


# --- column descriptions ---------------------------------------------------------
def dictionary(rep: dict) -> dict:
    return {d["Code"]: d for d in rep["_dictionary"]}


def provenance(d: dict) -> str:
    bits = []
    if d.get("Unit"):
        bits.append(f"Unit of the base value: {d['Unit']}")
    if d.get("Latest Year"):
        bits.append(f"latest data year {d['Latest Year']}")
    if d.get("Data Provider") and d["Data Provider"] != "Own Calculations":
        bits.append(f"source: {d['Data Provider']}")
    if d.get("Data Codes") and d.get("Type") == "Indicator":
        bits.append(f"IFHV's note: {d['Data Codes']}")
    return ("; ".join(bits) + ".") if bits else ""


def describe(col: str, cid: str, dic: dict, has_base: set[str]) -> str:
    ident = {
        "country": "Source column `WRI.Country`, renamed. Country name as IFHV writes it (the "
                   "dictionary's `Country`, from the UN Statistics Division M49 list).",
        "iso3": "Source column `ISO3.Code`, renamed. ISO 3166-1 alpha-3 country code; the key "
                "to the Natural Earth polygons and between the two collections.",
        "year": ("Source column `Year`, renamed. The year the values describe."
                 if cid == "trend" else
                 "Derived. The year of the stand-alone dataset, from its file name "
                 "`worldriskindex-<year>.csv`."),
        "source_file": "Derived. The file in IFHV's CSV data archive that the row comes from.",
        "publication_date": "From `Publication.Date` in the archive's read-me.csv, as written "
                            "there.",
        "methodology": "From `Methodology` in the archive's read-me.csv: the methodology "
                       "revision the file was calculated with.",
        "notes": "From `Notes` in the archive's read-me.csv ('Retroactive calculation' or "
                 "'None').",
        "geometry": "Derived. Country polygon from Natural Earth 1:50m admin 0 countries "
                    f"({wri.NE_VERSION}), dissolved by `{wri.NE_KEY}`, in OGC:CRS84 "
                    "(longitude, latitude). Not part of IFHV's data.",
        "bbox": "Derived. Bounding box of `geometry` (GeoParquet 1.1 covering).",
    }
    if col in ident:
        return ident[col]
    m = re.fullmatch(r"(.+?)(?:_(Norm|Base))?", col)
    code, kind = m[1], m[2]
    d = dic[code]
    head = f"{d['Variable']} ({d['Type'].lower()} `{code}`)."
    if kind is None:
        how = d.get("Data Codes") or ""
        return f"{head} Score from 0 to 100, higher is worse. {how.rstrip('.')}.".rstrip(" .") + "."
    if kind == "Norm":
        if code in has_base:
            extra = f" {d['Data Codes']}." if d.get("Type") != "Indicator" and d.get("Data Codes") else ""
            return (f"{head} Normalized value, 0 to 100, higher is worse: IFHV transforms the "
                    f"base value (`{code}_Base`) and scales it min-max or max-min.{extra}")
        return (f"{head} Score from 0 to 100, higher is worse: {d.get('Data Codes') or 'aggregate'} "
                "of the normalized indicators.")
    return f"{head} Base value before normalization. {provenance(d)}".strip()


# --- styles ------------------------------------------------------------------
def class_labels(st: dict, breaks: list[float]) -> list[str]:
    if st["kind"] == "change":
        return list(wri.CHANGE_NAMES)
    edges = [None, *breaks, None]
    out = []
    for i, name in enumerate(wri.CLASS_NAMES):
        lo, hi = edges[i], edges[i + 1]
        rng = (f"below {hi:.2f}" if lo is None else f"{lo:.2f} and above" if hi is None
               else f"{lo:.2f} to below {hi:.2f}")
        out.append(f"{name} ({rng})")
    return out


def build_style(cid: str, st: dict, breaks: list[float]) -> dict:
    pal = wri.PALETTES[st["palette"]]
    step = ["step", ["get", st["column"]], pal[0]]
    for b, c in zip(breaks, pal[1:]):
        step += [b, c]
    return {
        "version": 8,
        "name": f"WorldRiskIndex {cid}: {st['title']}",
        "metadata": {"portolan:collection": cid, "description": st["description"]},
        "sources": {cid: {"type": "vector", "url": f"pmtiles://../{cid}.pmtiles",
                          "attribution": ATTRIBUTION}},
        "layers": [
            {"id": st["id"], "type": "fill", "source": cid, "source-layer": cid,
             "paint": {"fill-color": step, "fill-opacity": 0.85}},
            {"id": f"{st['id']}-outline", "type": "line", "source": cid, "source-layer": cid,
             "paint": {"line-color": "rgba(60,60,60,0.45)", "line-width": 0.4}},
        ],
    }


# --- per-collection text -------------------------------------------------------
TEXT = {
    "trend": {
        "title": "WorldRiskIndex trend data (longitudinal)",
        "keywords": ["trend", "longitudinal", "time series"],
    },
    "archive": {
        "title": "WorldRiskIndex data archive (stand-alone yearly datasets)",
        "keywords": ["archive", "stand-alone datasets", "yearly"],
    },
}
COMMON_KEYWORDS = ["WorldRiskIndex", "WorldRiskReport", "disaster risk", "exposure",
                   "vulnerability", "natural hazards", "climate change", "country", "global",
                   "IFHV", "Bündnis Entwicklung Hilft", "license:open"]


def source_asset(rep: dict, key: str, title: str, mtype: str, roles: list[str],
                 description: str) -> dict:
    s = rep["_source"][key]
    return {"href": s["url"], "type": mtype, "title": title, "description": description,
            "roles": roles, "file:size": s["size"], "file:checksum": "1220" + s["sha256"]}


def collection_description(cid: str, rep: dict) -> str:
    r = rep[cid]
    y0, y1 = r["years"]
    common = (f" One row per country and year ({y0}-{y1}), joined to [Natural Earth]"
              f"({wri.NE_PAGE}) country polygons, as GeoParquet with a PMTiles copy for maps. "
              "Values are copied unchanged from IFHV's CSV on the [Humanitarian Data "
              f"Exchange]({wri.DATASET_PAGE}). Read the [agent guide](AGENTS.md) before you "
              "query.")
    if cid == "trend":
        return ("The longitudinal WorldRiskIndex dataset of [Bündnis Entwicklung Hilft]"
                f"({wri.PRODUCER_PAGE}) and [IFHV]({wri.IFHV_PAGE}): the index (W), exposure "
                "(E), vulnerability (V) and every component, domain and indicator behind them, "
                "recalculated for all years with the current methodology. IFHV revises it "
                "every year and says only this dataset should be used for trend analyses."
                + common)
    return ("The stand-alone yearly WorldRiskIndex datasets of [Bündnis Entwicklung Hilft]"
            f"({wri.PRODUCER_PAGE}) and [IFHV]({wri.IFHV_PAGE}), as published in IFHV's CSV "
            "data archive, one file per year in one table, with each file's methodology and "
            "notes. For trends, IFHV points to the [trend collection](../trend/collection.json)."
            + common)


def processing_notes(cid: str, rep: dict) -> str:
    s = rep["_source"]
    key = "trend_csv" if cid == "trend" else "archive_csv"
    n = [f"Built by [tools/build_data.py]({REPO}/blob/main/tools/build_data.py) from "
         f"`{s[key]['file']}` (sha256 `{s[key]['sha256']}`), downloaded from the HDX record."]
    if cid == "archive":
        n.append("Each `worldriskindex-<year>.csv` in the zip becomes the rows of that year; "
                 "`source_file`, `publication_date`, `methodology` and `notes` come from the "
                 "zip's read-me.csv.")
    n.append("`WRI.Country`, `ISO3.Code` and `Year` are renamed `country`, `iso3` and `year`; "
             "every other column keeps IFHV's code and value.")
    multi = rep["_countries"]["multi_unit"]
    n.append(f"Polygons: Natural Earth 1:50m admin 0 countries {wri.NE_VERSION} (public domain), "
             f"dissolved by `{wri.NE_KEY}` and joined on `iso3`"
             + ("; " + "; ".join(f"`{a}` merges {b}" for a, b in multi) if multi else "") + ".")
    n.append("Rows are in Hilbert order with a `bbox` covering column (GeoParquet 1.1). "
             f"The PMTiles hold {len(rep[cid]['tile_columns'])} columns, listed in the "
             "`pmtiles` asset description, built with tippecanoe "
             + " ".join(wri.TIPPECANOE_ARGS) + ".")
    return " ".join(n)


KNOWN_ISSUES = {
    "trend": [
        "IFHV revises the longitudinal dataset every year, so a value for a past year can "
        "change between releases. Earlier releases stay available as `version-*` assets.",
        "The index covers latent risk from natural hazards and climate change; conflicts, "
        "wars and pandemics are only partly or not at all considered, and some "
        "vulnerability categories (infrastructure, social networks, material security) are "
        "missing for lack of data (HDX record, caveats).",
        "The metadata XLSX lists `SI_11a` to `SI_11d`; the CSV has only `SI_11_Norm` and "
        "`SI_11_Base`.",
    ],
    "archive": [
        "{methodology}",
        "The index covers latent risk from natural hazards and climate change; conflicts, "
        "wars and pandemics are only partly or not at all considered (HDX record, caveats).",
    ],
}


def archive_methodology(rep: dict) -> str:
    """The archive's methodology statement, from its read-me.csv and the
    measured comparison with the trend data."""
    methods = sorted({m["methodology"] for m in rep["archive"]["readme"].values()})
    n = rep["archive"]["rows_differing_from_trend"]
    text = ("In this release every stand-alone file was calculated with "
            + " or ".join(f"'{m}'" for m in methods) + " (read-me.csv)")
    if n == 0:
        text += ", and the archive matches the trend data value for value; AGENTS.md has the check."
    else:
        text += f"; {n:,} country-years differ from the trend data."
    return (text + " IFHV states the two can differ, and the files of older methodologies are "
            "in the separate legacy archive on HDX, not in this collection.")


def check_edition(rep: dict) -> None:
    """Stop when the data is newer than the report the citation and classes
    come from (tools/wri.py EDITION)."""
    if rep["_latest_year"] != wri.EDITION:
        raise SystemExit(
            f"the data's latest year is {rep['_latest_year']}, but tools/wri.py describes the "
            f"WorldRiskReport {wri.EDITION}. Update EDITION, REPORT_URL, REPORT_ISBN and "
            "REPORT_CLASSES in tools/wri.py from the new report, and the edition named in "
            "catalog/AGENTS.md. Merge that to main, then start a new Sync run "
            "(workflow_dispatch); re-running the failed run uses the old commit.")


def build_collection(cid: str, rep: dict, up: dict, data_dir: Path | None,
                     archives: dict[str, tuple[str, Path]], refresh: set[str] | None) -> dict:
    r = rep[cid]
    t = TEXT[cid]
    dic = dictionary(rep)
    cdir = CAT / cid
    url = f"{PUBLIC}/{cid}/collection.json"
    old = json.loads((cdir / "collection.json").read_text()) if (cdir / "collection.json").exists() else {}
    old_assets = old.get("assets", {})

    def finfo(key: str, name: str) -> dict:
        if data_dir and (refresh is None or cid in refresh):
            return file_info(data_dir / cid / name)
        if key in old_assets and "file:checksum" in old_assets[key]:
            return {k: old_assets[key][k] for k in ("file:size", "file:checksum")}
        raise SystemExit(f"{cid}: no {name} in a data dir and no previous checksum; pass --data-dir")

    style_assets = {}
    for st in wri.STYLES[cid]:
        breaks = r["styles"][st["id"]]["breaks"]
        spath = cdir / "styles" / f"{st['id']}.json"
        dump(spath, build_style(cid, st, breaks))
        title = st["title"].replace("latest year", str(r["years"][1]))
        style_assets[f"style-{st['id']}"] = {
            "href": f"./styles/{st['id']}.json",
            "type": "application/vnd.mapbox.style+json",
            "title": title,
            "description": st["description"],
            "roles": ["style", "default"] if st["default"] else ["style"],
            **file_info(spath),
        }

    has_base = {n[:-len("_Base")] for n, _ in r["columns"] if n.endswith("_Base")}
    columns = [{"name": n, "type": col_type(ty), "description": describe(n, cid, dic, has_base)}
               for n, ty in r["columns"]]
    y0, y1 = r["years"]
    assets = {
        "data": {
            "href": f"./{cid}.parquet",
            "type": "application/vnd.apache.parquet",
            "title": f"{t['title']}, GeoParquet (country polygons, all columns)",
            "description": "Every column of IFHV's table, one row per country and year, joined "
                           "to Natural Earth country polygons. Hilbert-ordered, with a bbox "
                           "covering column.",
            "roles": ["data"],
            **finfo("data", f"{cid}.parquet"),
            "table:primary_geometry": "geometry",
            "table:row_count": r["rows"],
        },
        "pmtiles": {
            "href": f"./{cid}.pmtiles",
            "type": "application/vnd.pmtiles",
            "title": f"{t['title']}, PMTiles (layer: {cid})",
            "description": ("Vector tiles, zoom 0 to 6, one feature per country. " +
                            (f"Values of {y1}, plus `W_change_2000` (W in {y1} minus W in "
                             f"{y0}). " if cid == "trend" else
                             f"W of every year, as `W_{y0}` to `W_{y1}`. ") +
                            "Columns: " + ", ".join(f"`{c}`" for c in r["tile_columns"]) +
                            ". Query the GeoParquet for the rest."),
            "roles": ["visual"],
            **finfo("pmtiles", f"{cid}.pmtiles"),
            "pmtiles:layers": [cid],
        },
        **style_assets,
    }
    for key, a in old_assets.items():
        if key.startswith("version-"):
            assets[key] = a
    if cid in archives:
        label, path = archives[cid]
        info = file_info(path)
        prev = old_assets.get(f"version-{label}")
        if prev and prev.get("file:checksum") != info["file:checksum"]:
            raise SystemExit(f"{cid}: version-{label} already records a different file; "
                             "an archive is never replaced")
        assets[f"version-{label}"] = {
            "href": f"./versions/{label}.parquet",
            "type": "application/vnd.apache.parquet",
            "title": f"Earlier release of this collection, synced {label}",
            "description": "The GeoParquet this collection served before the sync that "
                           "replaced it. Never overwritten.",
            "roles": ["archive"],
            **info,
        }
    if (cdir / "thumbnail.png").exists():
        assets["thumbnail"] = {
            "href": "./thumbnail.png", "type": "image/png",
            "title": f"{t['title']}: default style over a light basemap",
            "description": "Whole-world render of the default style.",
            "roles": ["thumbnail"], **file_info(cdir / "thumbnail.png")}
    if cid == "trend":
        assets["source"] = source_asset(
            rep, "trend_csv", "WorldRiskIndex Trend Data CSV (HDX resource)", "text/csv",
            ["source"], "The longitudinal CSV this collection was converted from, on HDX.")
    else:
        assets["source"] = source_asset(
            rep, "archive_csv", "WorldRiskIndex CSV Data Archive (HDX resource, zip)",
            "application/zip", ["source"],
            "The zip of stand-alone yearly CSVs and read-me.csv this collection was converted "
            "from, on HDX.")
    assets["indicator-metadata"] = source_asset(
        rep, "meta_xlsx", "WorldRiskIndex Meta Data (XLSX, IFHV)",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ["metadata"],
        "IFHV's indicator dictionary: code, name, type, unit, latest year, data provider and "
        "calculation of every element of the index, plus the imputation variables.")

    links = [
        {"rel": "root", "href": "../catalog.json", "type": "application/json",
         "title": ROOT_TITLE},
        {"rel": "parent", "href": "../catalog.json", "type": "application/json",
         "title": ROOT_TITLE},
        {"rel": "self", "href": url, "type": "application/json", "title": t["title"]},
        {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
         "title": "Collection README"},
        {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
         "title": "Collection agent guide"},
        {"rel": "via", "href": wri.DATASET_PAGE, "type": "text/html",
         "title": "WorldRiskIndex on the Humanitarian Data Exchange (original source)"},
        {"rel": "license", "href": wri.LICENSE_URL, "type": "text/html",
         "title": "Creative Commons Attribution 4.0 International (CC BY 4.0)"},
        {"rel": "license", "href": wri.PRODUCER_PAGE, "type": "text/html",
         "title": "WorldRiskReport downloads page with the producers' CC BY 4.0 statement"},
        {"rel": "related", "href": DROUGHT, "type": "application/json",
         "title": "Global Drought Hazard (IFHV), the source of the drought exposure "
                  "indicators EI_06a to EI_06f"},
        {"rel": "pmtiles", "href": f"./{cid}.pmtiles", "type": "application/vnd.pmtiles",
         "title": f"{t['title']}, PMTiles (layer: {cid})", "pmtiles:layers": [cid]},
        *nav_links(url, t["title"]),
    ]
    coll = {
        "type": "Collection",
        "stac_version": "1.1.0",
        "stac_extensions": EXT,
        "id": cid,
        "title": t["title"],
        "description": collection_description(cid, rep),
        "license": "CC-BY-4.0",
        "keywords": COMMON_KEYWORDS + t["keywords"],
        "providers": PROVIDERS,
        "attribution": ATTRIBUTION,
        "sci:citation": CITATION,
        "extent": {"spatial": {"bbox": [r["bbox"]]},
                   "temporal": {"interval": [[f"{y0}-01-01T00:00:00Z",
                                              f"{y1}-12-31T23:59:59Z"]]}},
        "updated": up["synced"],
        "worldrisk:source_updated": up["resources"][
            "trend_csv" if cid == "trend" else "archive_csv"]["last_modified"],
        "assets": assets,
        "links": links,
        "table:row_count": r["rows"],
        "table:columns": columns,
    }
    dump(cdir / "collection.json", coll)
    write_text(cdir / "README.md", collection_readme(cid, coll, rep, up))
    return coll


def legend_table(cid: str, rep: dict) -> str:
    out = []
    for st in wri.STYLES[cid]:
        s = rep[cid]["styles"][st["id"]]
        labels = class_labels(st, s["breaks"])
        cls = "; ".join(f"{lb}: {n}" for lb, n in zip(labels, s["counts"]))
        title = st["title"].replace("latest year", str(rep[cid]["years"][1]))
        src = (f"WorldRiskReport {wri.EDITION}" if st["breaks"] in wri.REPORT_CLASSES else
               "quintiles of the data" if st["breaks"] == wri.QUINTILE else "fixed steps")
        out.append(f"| `{st['id']}`{' (default)' if st['default'] else ''} | {title} | "
                   f"`{st['column']}` | {src} | {cls} |")
    return ("| Style | Shows | Column | Classes from | Countries per class |\n"
            "|---|---|---|---|---|\n" + "\n".join(out))


def dictionary_table(rep: dict) -> str:
    """IFHV's indicator dictionary, every row of the XLSX's first sheet."""
    rows = ["| Code | Variable | Type | Unit | Latest year | Data provider | Calculation or source code |",
            "|---|---|---|---|---|---|---|"]
    for d in rep["_dictionary"]:
        rows.append("| `{}` | {} | {} | {} | {} | {} | {} |".format(
            md(d["Code"]), md(d["Variable"]), md(d["Type"]), md(d["Unit"]),
            md(d["Latest Year"]), md(d["Data Provider"]), md(d["Data Codes"])))
    return "\n".join(rows)


QUICKSTART = {
    "trend": """```sql
-- The ten countries with the highest WorldRiskIndex in the latest year
SELECT country, iso3, year, W, E, V
FROM read_parquet('{url}')
WHERE year = (SELECT max(year) FROM read_parquet('{url}'))
ORDER BY W DESC
LIMIT 10;
```""",
    "archive": """```sql
-- Methodology and notes of each stand-alone file
SELECT year, source_file, methodology, notes, count(*) AS countries
FROM read_parquet('{url}')
GROUP BY ALL
ORDER BY year;
```""",
}


def collection_readme(cid: str, coll: dict, rep: dict, up: dict) -> str:
    url = f"{PUBLIC}/{cid}/collection.json"
    data_url = f"{PUBLIC}/{cid}/{cid}.parquet"
    r = rep[cid]
    known = "\n".join(f"- {k}" for k in KNOWN_ISSUES[cid]).replace(
        "{methodology}", archive_methodology(rep))
    if cid == "trend":
        dict_section = ("## Indicator dictionary\n\nEvery row of IFHV's [metadata XLSX]("
                        f"{rep['_source']['meta_xlsx']['url']}) (first sheet), as written there. "
                        "Each `Indicator` and `Domain` code is a column with the suffix `_Norm` "
                        "(normalized, 0 to 100) and, for indicators and the `SI_10` and `SI_11` "
                        "domains, `_Base` (the base value in the unit below). The index, spheres, "
                        "dimensions and components (`W`, `E`, `V`, `S`, `C`, `A`, `S_01` ...) are "
                        "columns with no suffix.\n\n" + dictionary_table(rep))
    else:
        dict_section = ("## Indicator dictionary\n\nThe columns are the trend collection's. "
                        "Its [README](../trend/README.md#indicator-dictionary) lists every code "
                        "from IFHV's metadata XLSX, which is also an asset here.")
    return f"""# {coll['title']}

{nav_line(url)}

License: [CC BY 4.0]({wri.LICENSE_URL}), as the producers state on the [WorldRiskReport page]({wri.PRODUCER_PAGE}). Attribution: {ATTRIBUTION}.

{coll['description']}

## What the data describes

The WorldRiskIndex rates the latent risk of a country to suffer a humanitarian disaster from extreme natural events and climate change. It is the geometric mean of exposure (E) and vulnerability (V); vulnerability is the geometric mean of susceptibility (S), lack of coping capacities (C) and lack of adaptive capacities (A). Each level is scored from 0 to 100, higher is worse ([HDX record]({wri.DATASET_PAGE}); method chapter of the [WorldRiskReport 2022]({wri.REPORT_2022}), where the current model was introduced). The file has {r['rows']:,} rows (`table:row_count` in [collection.json](collection.json)), {r['countries']} countries, years {r['years'][0]} to {r['years'][1]}.

## Columns

| Columns | Meaning |
|---|---|
| `country`, `iso3`, `year` | Country name, ISO 3166-1 alpha-3 code, year |
{"| `source_file`, `publication_date`, `methodology`, `notes` | The archive file and its read-me.csv entry |" + chr(10) if cid == "archive" else ""}| `W`, `E`, `V`, `S`, `C`, `A` | Index, the two spheres and the three vulnerability dimensions, 0 to 100 |
| `S_01` ... `S_05`, `C_01` ... `C_03`, `A_01` ... `A_03` | Components of S, C and A |
| `<code>_Norm` | Normalized domain or indicator, 0 to 100 |
| `<code>_Base` | Indicator before normalization, in the unit of the dictionary |
| `geometry`, `bbox` | Natural Earth country polygon and its bounding box |

Every column has a description in `table:columns` in [collection.json](collection.json).

## Quick start

{QUICKSTART[cid].format(url=data_url)}

## Map styles

{legend_table(cid, rep)}

The classes of W, E and V are the WorldRiskReport {wri.EDITION}'s ([report]({wri.REPORT_URL}), "Overall Risk" classification). IFHV publishes none for S, C and A, so those styles use quintiles of the mapped year.

{dict_section}

## Known limitations

{known}

## Provenance

- Source: [WorldRiskIndex on HDX]({wri.DATASET_PAGE}), uploaded by IFHV; HDX last modified the resource on {up['resources']['trend_csv' if cid == 'trend' else 'archive_csv']['last_modified'][:10]}.
- Processing: {processing_notes(cid, rep)}
- Updates: see [How this mirror stays current]({REPO}#how-this-mirror-stays-current).
- Related: the [Global Drought Hazard](https://source.coop/portolan-mirrors/global-drought-hazard) mirror holds the IFHV drought hazard rasters behind the drought exposure indicators `EI_06a` to `EI_06f`.

## Citation

{CITATION}
"""


ROOT_TITLE = "WorldRiskIndex"


def root(colls: list[dict], rep: dict) -> None:
    url = f"{PUBLIC}/catalog.json"
    desc = ("Mirror of the WorldRiskIndex of [Bündnis Entwicklung Hilft]"
            f"({wri.PRODUCER_PAGE}) and [IFHV]({wri.IFHV_PAGE}), Ruhr University Bochum: a "
            "disaster risk score for 193 countries from exposure to natural hazards and "
            "societal vulnerability, with every component and indicator. The trend data and "
            "the archive of stand-alone yearly datasets, joined to Natural Earth country "
            "polygons, as GeoParquet with PMTiles and map styles. Converted from the "
            f"[HDX record]({wri.DATASET_PAGE}) with values unchanged, under CC BY 4.0. Start "
            "with the [agent guide](AGENTS.md).")
    links = [
        {"rel": "root", "href": "./catalog.json", "type": "application/json", "title": ROOT_TITLE},
        {"rel": "self", "href": url, "type": "application/json", "title": ROOT_TITLE},
        {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
         "title": "Catalog README"},
        {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
         "title": "Catalog agent guide"},
        {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
         "title": "Five risk classes over a globe outline (not a producer logo)"},
        {"rel": "via", "href": wri.DATASET_PAGE, "type": "text/html",
         "title": "WorldRiskIndex on the Humanitarian Data Exchange (original source)"},
        {"rel": "license", "href": wri.LICENSE_URL, "type": "text/html",
         "title": "Creative Commons Attribution 4.0 International (CC BY 4.0)"},
        {"rel": "related", "href": DROUGHT, "type": "application/json",
         "title": "Global Drought Hazard (IFHV), a sibling Portolan catalog"},
        *[{"rel": "child", "href": f"./{c['id']}/collection.json", "type": "application/json",
           "title": c["title"]} for c in colls],
        *nav_links(url, ROOT_TITLE),
    ]
    cat = {"type": "Catalog", "stac_version": "1.1.0", "stac_extensions": [SCHEMA],
           "id": SLUG, "title": ROOT_TITLE, "description": desc,
           "updated": max(c["updated"] for c in colls), "links": links}
    dump(CAT / "catalog.json", cat)
    rows = "\n".join(
        f"| [{c['title']}]({browser(PUBLIC + '/' + c['id'] + '/collection.json')}) | "
        f"{c['table:row_count']:,} | [README]({c['id']}/README.md) · [AGENTS.md]({c['id']}/AGENTS.md) |"
        for c in colls)
    y0, y1 = rep["trend"]["years"]
    write_text(CAT / "README.md", f"""# {ROOT_TITLE}

{nav_line(url)}

License: [CC BY 4.0]({wri.LICENSE_URL}), as the producers state on the [WorldRiskReport page]({wri.PRODUCER_PAGE}). Attribution: {ATTRIBUTION}.

{desc}

The WorldRiskIndex is part of the WorldRiskReport, published every year by Bündnis Entwicklung Hilft and IFHV. This mirror covers {y0} to {y1}.

## Uses and limits

Quoted from the method chapter of the [WorldRiskReport 2022]({wri.REPORT_2022}) and the [HDX record]({wri.DATASET_PAGE}):

- **Suited to:** "At the global level, risk analyses provide opportunities for comparison and an overview of the distribution of global disaster risks. They are particularly useful for strategic decision-making at the program level of humanitarian organizations and in lobbying and advocacy work."
- **Not suited to project planning:** "global risk analyses can rarely be used at project level. Moreover, local perceptions and assessments of disaster risks are not taken into account due to methodological limitations."
- **Not a measure of conflict, war or pandemic risk:** "A transfer of the WorldRiskIndex results to these areas is therefore not possible, or only possible to a limited degree."
- **Known gaps:** infrastructure, social networks and material security "could not be included in the calculation despite their practical relevance due to a lack of data availability". Missing indicator values are imputed, and the newest year often carries the last available value of an indicator ("the data values of 2018 were taken as the latest data value, unless more recent data was available", 2022 model).

A note from this mirror, not from IFHV: the producers publish no uncertainty or confidence range for the scores, so a small score difference, and the rank order it creates between neighbouring countries, may not be meaningful. Comparing classes is the safer reading.

## Collections

| Collection | Rows | Docs |
|---|---|---|
{rows}

Both collections have one GeoParquet file with every source column, a PMTiles file and several map styles. They join on `iso3` and `year`; see [AGENTS.md](AGENTS.md). The indicator dictionary is in the [trend README](trend/README.md#indicator-dictionary).

## Provenance

- Producers: [Bündnis Entwicklung Hilft]({wri.PRODUCER_PAGE}) and [IFHV]({wri.IFHV_PAGE}). Source: [WorldRiskIndex on HDX]({wri.DATASET_PAGE}).
- Country polygons: [Natural Earth]({wri.NE_PAGE}) 1:50m admin 0 countries {wri.NE_VERSION}, public domain ([terms]({wri.NE_TERMS})).
- Host: Portolan Mirrors ({wri.CONTACT}), from the [source repository]({REPO}).
- The mirror checks the HDX record each week; see [How this mirror stays current]({REPO}#how-this-mirror-stays-current).
- Related: [Global Drought Hazard](https://source.coop/portolan-mirrors/global-drought-hazard), IFHV's drought hazard rasters, which feed the drought exposure indicators.

## Citation

{CITATION}
""")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", type=Path, help="built files, for sizes and checksums")
    ap.add_argument("--archive", action="append", default=[], metavar="ID:LABEL:PATH",
                    help="record an archived earlier version (tools/sync.py passes this)")
    ap.add_argument("--refresh", help="with --data-dir: comma-separated collections whose "
                    "data and PMTiles sizes and checksums to read (default: all)")
    args = ap.parse_args()
    refresh = set(args.refresh.split(",")) if args.refresh else None
    archives = {}
    for a in args.archive:
        cid, label, path = a.split(":", 2)
        archives[cid] = (label, Path(path))
    rep = json.loads((ROOT / "tools" / "build_report.json").read_text())
    check_edition(rep)
    up = json.loads((ROOT / "tools" / "upstream.json").read_text())
    colls = [build_collection(cid, rep, up, args.data_dir.resolve() if args.data_dir else None,
                              archives, refresh)
             for cid in wri.COLLECTIONS]
    root(colls, rep)
    print("catalog written")


if __name__ == "__main__":
    main()
