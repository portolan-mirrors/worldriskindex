# AGENTS.md: WorldRiskIndex

Every claim here is quoted from the producers' sources (the [HDX record](https://data.humdata.org/dataset/worldriskindex), IFHV's metadata XLSX, the [WorldRiskReport 2026](https://weltrisikobericht.de/download/5315/) and the method chapter of the [WorldRiskReport 2022](https://weltrisikobericht.de/download/2952/)) or measured from the data with the query beside it.

Root: `https://data.source.coop/portolan-mirrors/worldriskindex/catalog.json`.

## What this catalog holds

Two collections, one GeoParquet file each, converted from IFHV's CSVs on HDX with values unchanged and joined to Natural Earth 1:50m country polygons:

| Collection | One row per | Read it for |
|---|---|---|
| [trend](trend/AGENTS.md) | country and year | the longitudinal series. HDX: "only the former should be used for valid trend analyses" |
| [archive](archive/AGENTS.md) | country and year of a stand-alone dataset | the yearly files as IFHV published them, with each file's methodology and notes |

The indicator dictionary (every code, its name, unit, data provider and calculation) is in the [trend README](trend/README.md#indicator-dictionary) and in `table:columns` of each collection.json.

## Join keys

`iso3` (VARCHAR, ISO 3166-1 alpha-3) and `year` (BIGINT in trend, INTEGER in archive) together are unique in each collection and join the two. The check returns 0:

```sql
SELECT count(*) AS repeated_country_years FROM (
  SELECT iso3, year FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')
  GROUP BY ALL HAVING count(*) > 1);
```

`iso3` also joins other country-level data. It is the Natural Earth `ISO_A3_EH` code of the polygon.

## Quirks that produce silently wrong answers

- **Column names are IFHV's codes and are case-sensitive outside DuckDB**: `W`, `E`, `V`, `S`, `C`, `A`, `EI_01a_Norm`, `SI_03a_Base`. Only `country`, `iso3` and `year` were renamed (from `WRI.Country`, `ISO3.Code` and `Year`). pandas and Polars need the exact case.
- **`_Norm` and `_Base` are different scales.** `_Norm` is 0 to 100 with higher values representing worse conditions ("all indicators are normalized to the value range from 0 to 100, with higher values representing worse circumstances", WorldRiskReport 2022). `_Base` is the value before normalization, in the unit the dictionary gives (people, percent, years, USD PPP per capita, ...). Do not average a `_Base` column across indicators.
- **W is the geometric mean of E and V, rounded to two decimals** ("the values are rounded to the second decimal after each aggregation step", WorldRiskReport 2022). Recomputing it differs by at most 0.005; the check returns 0:

```sql
SELECT count(*) AS rows_off_by_more_than_rounding
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')
WHERE abs(W - sqrt(E * V)) > 0.005;
```

- **Past years change between releases.** IFHV applies every methodology change "retrospectively" and revises the longitudinal dataset each year (HDX record). Compare values only within one release. Earlier releases of this mirror stay available as `version-*` assets of each collection.
- **The scores are not comparable with the pre-2022 WorldRiskIndex.** The model was replaced in 2022 (HDX record); the older models are in HDX's legacy archive, not here.
- **The polygons are not IFHV's.** They are Natural Earth 1:50m units dissolved by ISO code: Australia's polygon includes the Indian Ocean Territories and the Ashmore and Cartier Islands, Norway's includes Svalbard, and areas with no WorldRiskIndex code (Greenland, Western Sahara, Antarctica and others) have no row. Some countries cross or nearly span the antimeridian (the query lists them), so a `bbox` filter on longitude matches them almost everywhere:

```sql
SELECT iso3, bbox.xmin, bbox.xmax
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')
WHERE year = 2000 AND bbox.xmax - bbox.xmin > 180
ORDER BY iso3;
```

- **"Exposition"** is the dictionary's name for `E`; the WorldRiskReport calls it exposure.

## Related

The drought exposure indicators `EI_06a` to `EI_06f` come from IFHV's [Global Drought Hazard](https://data.source.coop/portolan-mirrors/global-drought-hazard/catalog.json) rasters (data provider in the metadata XLSX), which have their own Portolan mirror.

## Structure

Each collection has a collection-level `data` asset (the GeoParquet), a `pmtiles` asset and link, map styles (`style` role, one also `default`), a thumbnail, the HDX `source` file and IFHV's metadata XLSX. Assets and structural links resolve relative to the object that carries them. The root carries an absolute `self` link.
