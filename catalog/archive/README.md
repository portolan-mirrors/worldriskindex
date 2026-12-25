# WorldRiskIndex data archive (stand-alone yearly datasets)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/worldriskindex/archive/collection.json) · [Source repository](https://github.com/portolan-mirrors/worldriskindex) · [Report a problem](https://github.com/portolan-mirrors/worldriskindex/issues) · [Hosting repository](https://source.coop/portolan-mirrors/worldriskindex)

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as the producers state on the [WorldRiskReport page](https://weltrisikobericht.de/worldriskreport/). Attribution: WorldRiskIndex by Bündnis Entwicklung Hilft and the Institute for International Law of Peace and Armed Conflict (IFHV), Ruhr University Bochum, CC BY 4.0. Country polygons: Natural Earth.

The stand-alone yearly WorldRiskIndex datasets of [Bündnis Entwicklung Hilft](https://weltrisikobericht.de/worldriskreport/) and [IFHV](https://www.ifhv.de/publications/world-risk-report), as published in IFHV's CSV data archive, one file per year in one table, with each file's methodology and notes. For trends, IFHV points to the [trend collection](../trend/collection.json). One row per country and year (2000-2026), joined to [Natural Earth](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/) country polygons, as GeoParquet with a PMTiles copy for maps. Values are copied unchanged from IFHV's CSV on the [Humanitarian Data Exchange](https://data.humdata.org/dataset/worldriskindex). Read the [agent guide](AGENTS.md) before you query.

## What the data describes

The WorldRiskIndex rates the latent risk of a country to suffer a humanitarian disaster from extreme natural events and climate change. It is the geometric mean of exposure (E) and vulnerability (V); vulnerability is the geometric mean of susceptibility (S), lack of coping capacities (C) and lack of adaptive capacities (A). Each level is scored from 0 to 100, higher is worse ([HDX record](https://data.humdata.org/dataset/worldriskindex); method chapter of the [WorldRiskReport 2022](https://weltrisikobericht.de/download/2952/), where the current model was introduced). The file has 5,211 rows (`table:row_count` in [collection.json](collection.json)), 193 countries, years 2000 to 2026.

## Columns

| Columns | Meaning |
|---|---|
| `country`, `iso3`, `year` | Country name, ISO 3166-1 alpha-3 code, year |
| `source_file`, `publication_date`, `methodology`, `notes` | The archive file and its read-me.csv entry |
| `W`, `E`, `V`, `S`, `C`, `A` | Index, the two spheres and the three vulnerability dimensions, 0 to 100 |
| `S_01` ... `S_05`, `C_01` ... `C_03`, `A_01` ... `A_03` | Components of S, C and A |
| `<code>_Norm` | Normalized domain or indicator, 0 to 100 |
| `<code>_Base` | Indicator before normalization, in the unit of the dictionary |
| `geometry`, `bbox` | Natural Earth country polygon and its bounding box |

Every column has a description in `table:columns` in [collection.json](collection.json).

## Quick start

```sql
-- Methodology and notes of each stand-alone file
SELECT year, source_file, methodology, notes, count(*) AS countries
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/archive/archive.parquet')
GROUP BY ALL
ORDER BY year;
```

## Map styles

| Style | Shows | Column | Classes from | Countries per class |
|---|---|---|---|---|
| `worldriskindex-2000` (default) | WorldRiskIndex 2000 (stand-alone dataset) | `W_2000` | WorldRiskReport 2026 | very low (below 2.08): 40; low (2.08 to below 3.36): 36; medium (3.36 to below 6.32): 39; high (6.32 to below 13.73): 42; very high (13.73 and above): 36 |
| `worldriskindex-2010` | WorldRiskIndex 2010 (stand-alone dataset) | `W_2010` | WorldRiskReport 2026 | very low (below 2.08): 39; low (2.08 to below 3.36): 40; medium (3.36 to below 6.32): 37; high (6.32 to below 13.73): 40; very high (13.73 and above): 37 |
| `worldriskindex-2020` | WorldRiskIndex 2020 (stand-alone dataset) | `W_2020` | WorldRiskReport 2026 | very low (below 2.08): 42; low (2.08 to below 3.36): 38; medium (3.36 to below 6.32): 38; high (6.32 to below 13.73): 33; very high (13.73 and above): 42 |

The classes of W, E and V are the WorldRiskReport 2026's ([report](https://weltrisikobericht.de/download/5315/), "Overall Risk" classification). IFHV publishes none for S, C and A, so those styles use quintiles of the mapped year.

## Indicator dictionary

The columns are the trend collection's. Its [README](../trend/README.md#indicator-dictionary) lists every code from IFHV's metadata XLSX, which is also an asset here.

## Known limitations

- In this release every stand-alone file was recalculated with 'Revision 2026' (read-me.csv), so the archive matches the trend data value for value; AGENTS.md has the check. IFHV states the two can differ, and the files of older methodologies are in the separate legacy archive on HDX, not in this collection.
- The index covers latent risk from natural hazards and climate change; conflicts, wars and pandemics are only partly or not at all considered (HDX record, caveats).

## Provenance

- Source: [WorldRiskIndex on HDX](https://data.humdata.org/dataset/worldriskindex), uploaded by IFHV; HDX last modified the resource on 2026-09-23.
- Processing: Built by [tools/build_data.py](https://github.com/portolan-mirrors/worldriskindex/blob/main/tools/build_data.py) from `worldriskindex-datasets.zip` (sha256 `8a9344b24cfa18318f357403bf8732209f1f371c1a44a6ed2bf82a4f25ab6eda`), downloaded from the HDX record. Each `worldriskindex-<year>.csv` in the zip becomes the rows of that year; `source_file`, `publication_date`, `methodology` and `notes` come from the zip's read-me.csv. `WRI.Country`, `ISO3.Code` and `Year` are renamed `country`, `iso3` and `year`; every other column keeps IFHV's code and value. Polygons: Natural Earth 1:50m admin 0 countries v5.1.2 (public domain), dissolved by `ISO_A3_EH` and joined on `iso3`; `AUS` merges Ashmore and Cartier Islands; Australia; Indian Ocean Territories. Rows are in Hilbert order with a `bbox` covering column (GeoParquet 1.1). The PMTiles hold 29 columns, listed in the `pmtiles` asset description, built with tippecanoe -Z0 -z6 --no-tile-stats --detect-shared-borders --no-tiny-polygon-reduction.
- Updates: see [How this mirror stays current](https://github.com/portolan-mirrors/worldriskindex#how-this-mirror-stays-current).
- Related: the [Global Drought Hazard](https://source.coop/portolan-mirrors/global-drought-hazard) mirror holds the IFHV drought hazard rasters behind the drought exposure indicators `EI_06a` to `EI_06f`.

## Citation

Bündnis Entwicklung Hilft / IFHV (2026): WorldRiskReport 2026. Berlin: Bündnis Entwicklung Hilft. ISBN 978-3-946785-22-4.
