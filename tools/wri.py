"""Shared facts about the WorldRiskIndex release on HDX, used by the build,
the catalog generator, the sync job and the tests.

Sources of the facts below:
- HDX dataset record: https://data.humdata.org/dataset/worldriskindex
  (CKAN package_show), uploaded by IFHV, data_update_frequency 365 days.
- Licence: "The data of the WorldRiskIndex by Bündnis Entwicklung Hilft and
  Institute of International Law of Peace and Armed Conflict is licensed
  under a Creative Commons Attribution 4.0 International license (CC BY 4.0)."
  (https://weltrisikobericht.de/worldriskreport/, read 2026-12-25). HDX says
  only "cc-by" with an unversioned URL; the producer's page gives the version.
- Class limits of W, E and V: WorldRiskReport 2026, p. 56 ("Overall Risk",
  CLASSIFICATION table).
"""
from __future__ import annotations

SLUG = "worldriskindex"
HDX_ID = "worldriskindex"
PACKAGE_SHOW = f"https://data.humdata.org/api/3/action/package_show?id={HDX_ID}"
DATASET_PAGE = f"https://data.humdata.org/dataset/{HDX_ID}"
PRODUCER_PAGE = "https://weltrisikobericht.de/worldriskreport/"
IFHV_PAGE = "https://www.ifhv.de/publications/world-risk-report"
REPORT_2026 = "https://weltrisikobericht.de/download/5315/"
# The report that introduced the current model; its method chapter
# describes imputation, transformation, normalization and aggregation.
REPORT_2022 = "https://weltrisikobericht.de/download/2952/"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
USER_AGENT = "portolan-mirror-sync/1.0 (+https://github.com/portolan-mirrors/worldriskindex)"
CONTACT = "nissim@radiant.earth"

# HDX resources by their name on the record. The build downloads the first
# three. The sync probe tracks all seven: a change to any of them rebuilds.
RESOURCES = {
    "trend_csv": "WorldRiskIndex Trend Data CSV",
    "archive_csv": "WorldRiskIndex CSV Data Archive",
    "meta_xlsx": "WorldRiskIndex Meta Data",
    "trend_gpkg": "WorldRiskIndex Trend Data GPKG",
    "archive_gpkg": "WorldRiskIndex GPKG Data Archive",
    "special_exposure": "Special Exposure Archive",
    "legacy": "WorldRiskIndex Legacy Data Archive",
}
BUILD_RESOURCES = ("trend_csv", "archive_csv", "meta_xlsx")

# Country polygons: Natural Earth 1:50m admin 0 countries (public domain),
# pinned to the v5.1.2 tag so a rebuild reads the same bytes.
NE_VERSION = "v5.1.2"
NE_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
          f"{NE_VERSION}/geojson/ne_50m_admin_0_countries.geojson")
NE_SHA256 = "3e458fc036ad0a66411f2c1e6cac49c5d7bfb81cb1123bc513b22511a2b7fdeb"
NE_PAGE = "https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/"
NE_TERMS = "https://www.naturalearthdata.com/about/terms-of-use/"
# The Natural Earth field that holds the ISO 3166-1 alpha-3 code for every
# unit, including France and Norway, whose ISO_A3 is -99.
NE_KEY = "ISO_A3_EH"

# Columns renamed from the CSV, everything else keeps IFHV's code.
RENAME = {"WRI.Country": "country", "ISO3.Code": "iso3", "Year": "year"}
FIRST_YEAR = 2000
COUNTRIES = 193  # "193 countries" (HDX record); a guard, checked every build

COLLECTIONS = ("trend", "archive")

# MapLibre step classes. W, E and V use the five classes of the
# WorldRiskReport 2026 (the lower bound of each class from "low" up; values
# carry two decimals). The other columns have no published classes, so the
# build uses the quintiles of the latest year (QUINTILE).
REPORT_CLASSES = {
    "W": [2.08, 3.36, 6.32, 13.73],
    "E": [0.23, 0.75, 2.14, 8.77],
    "V": [10.10, 15.98, 23.41, 32.90],
}
# The WorldRiskReport edition the citation and the W, E and V class limits
# come from. tools/make_catalog.py stops when the data's latest year differs:
# a new edition needs a person to update EDITION, REPORT_ISBN, REPORT_URL and
# REPORT_CLASSES from the new report, and the edition named in
# catalog/AGENTS.md, before anything is published (see README.md).
EDITION = 2026
REPORT_URL = REPORT_2026
REPORT_ISBN = "978-3-946785-22-4"
CLASS_NAMES = ["very low", "low", "medium", "high", "very high"]
QUINTILE = "quintile"
CHANGE_BREAKS = [-2.0, -0.5, 0.5, 2.0]
CHANGE_NAMES = ["fell by more than 2", "fell by 0.5 to 2", "within 0.5",
                "rose by 0.5 to 2", "rose by more than 2"]

PALETTES = {
    # yellow to dark red
    "risk": ["#ffffb2", "#fecc5c", "#fd8d3c", "#f03b20", "#bd0026"],
    "blues": ["#eff3ff", "#bdd7e7", "#6baed6", "#3182bd", "#08519c"],
    "purples": ["#f2f0f7", "#cbc9e2", "#9e9ac8", "#756bb1", "#54278f"],
    "greens": ["#edf8e9", "#bae4b3", "#74c476", "#31a354", "#006d2c"],
    "oranges": ["#feedde", "#fdbe85", "#fd8d3c", "#e6550d", "#a63603"],
    "browns": ["#ffffd4", "#fed98e", "#fe9929", "#d95f0e", "#993404"],
    # falling (teal) to rising (red) risk
    "change": ["#018571", "#80cdc1", "#f5f5f5", "#f4a582", "#ca0020"],
    "magenta": ["#feebe2", "#fbb4b9", "#f768a1", "#c51b8a", "#7a0177"],
}


def style(sid, title, column, palette, breaks, description, default=False, kind="classes"):
    return {"id": sid, "title": title, "column": column, "palette": palette,
            "breaks": breaks, "description": description, "default": default, "kind": kind}


# The trend PMTiles hold the latest year; `{latest}` is filled in by the
# generator. The archive PMTiles hold W for every year as W_<year>.
STYLES = {
    "trend": [
        style("worldriskindex", "WorldRiskIndex, latest year", "W", "risk", "W",
              f"WorldRiskIndex (W) of the latest year in the five classes of the WorldRiskReport "
              f"{EDITION}, from very low (pale yellow) to very high (dark red).", default=True),
        style("exposure", "Exposure, latest year", "E", "blues", "E",
              "Exposure (E) to earthquakes, tsunamis, coastal and riverine floods, cyclones, "
              f"droughts and sea level rise, in the WorldRiskReport {EDITION} classes."),
        style("vulnerability", "Vulnerability, latest year", "V", "purples", "V",
              "Vulnerability (V), the geometric mean of susceptibility, lack of coping "
              f"capacities and lack of adaptive capacities, in the WorldRiskReport {EDITION} classes."),
        style("susceptibility", "Susceptibility, latest year", "S", "oranges", QUINTILE,
              "Susceptibility (S) in five quintile classes of the latest year. IFHV publishes "
              "no classes for S; these are this mirror's."),
        style("lack-of-coping-capacities", "Lack of coping capacities, latest year", "C",
              "browns", QUINTILE,
              "Lack of coping capacities (C) in five quintile classes of the latest year. IFHV "
              "publishes no classes for C; these are this mirror's."),
        style("lack-of-adaptive-capacities", "Lack of adaptive capacities, latest year", "A",
              "greens", QUINTILE,
              "Lack of adaptive capacities (A) in five quintile classes of the latest year. "
              "IFHV publishes no classes for A; these are this mirror's."),
        style("change-since-2000", "Change in the WorldRiskIndex since 2000", "W_change_2000",
              "change", "change",
              "Latest-year W minus the 2000 W of the same longitudinal series, in index points. "
              "Teal: risk fell, red: risk rose.", kind="change"),
    ],
    "archive": [
        style("worldriskindex-2000", "WorldRiskIndex 2000 (stand-alone dataset)", "W_2000",
              "magenta", "W",
              "W of the stand-alone 2000 dataset in the five classes of the WorldRiskReport "
              f"{EDITION}.", default=True),
        style("worldriskindex-2010", "WorldRiskIndex 2010 (stand-alone dataset)", "W_2010",
              "magenta", "W",
              f"W of the stand-alone 2010 dataset in the WorldRiskReport {EDITION} classes."),
        style("worldriskindex-2020", "WorldRiskIndex 2020 (stand-alone dataset)", "W_2020",
              "magenta", "W",
              f"W of the stand-alone 2020 dataset in the WorldRiskReport {EDITION} classes."),
    ],
}

# Country polygons are coarse, so tiles stop at zoom 6.
TIPPECANOE_ARGS = ["-Z0", "-z6", "--no-tile-stats", "--detect-shared-borders",
                   "--no-tiny-polygon-reduction"]
