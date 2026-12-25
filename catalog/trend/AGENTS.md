# AGENTS.md: WorldRiskIndex trend data

Every claim here is quoted from the [HDX record](https://data.humdata.org/dataset/worldriskindex) or IFHV's metadata XLSX, or measured with the query beside it. The catalog-wide quirks are in the [root agent guide](../AGENTS.md); read it first.

File: `https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet`. One row per country (`iso3`) and `year`; the row count is `table:row_count` in [collection.json](collection.json).

## What it is

IFHV's longitudinal dataset. HDX: it "is subject to annual revisions and, if necessary, takes into account changes, adjustments or updates in the source data", and "only the former should be used for valid trend analyses". Every year is recalculated with the current methodology, so a series over `year` is consistent within one release.

## Recipes

Change of the index since the first year, largest rises first:

```sql
SELECT country, iso3,
       round(max(W) FILTER (WHERE year = (SELECT max(year) FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')))
             - max(W) FILTER (WHERE year = 2000), 2) AS change_since_2000
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')
GROUP BY ALL
ORDER BY change_since_2000 DESC
LIMIT 5;
```

The drought domain (`EI_06_Norm`, 0 to 100) with the share of the population exposed to strong drought (`EI_06b_Base`, percent per the dictionary), latest year:

```sql
SELECT country, EI_06_Norm, EI_06b_Base
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')
WHERE year = (SELECT max(year) FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet'))
ORDER BY EI_06_Norm DESC
LIMIT 5;
```

A choropleth in Python (GeoPandas needs an fsspec filesystem for an HTTPS URL):

```python
import fsspec
import geopandas as gpd

url = "https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet"
gdf = gpd.read_parquet(url, columns=["iso3", "year", "W", "geometry"],
                       filesystem=fsspec.filesystem("https"))
latest = gdf[gdf.year == gdf.year.max()]
print(latest.sort_values("W", ascending=False).head())
```

## Quirks

- **Use `iso3`, not `country`, to join.** `country` is IFHV's spelling, which is not always the current short name: `LBY` is "Libyan Arab Jamahiriya".

```sql
SELECT DISTINCT iso3, country
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')
WHERE iso3 IN ('LBY', 'COD', 'TUR')
ORDER BY iso3;
```

- **The dictionary lists `SI_11a` to `SI_11d`**, but the file has only the domain `SI_11` (`SI_11_Norm`, `SI_11_Base`).
- **`Latest Year` in the dictionary is the newest data year of each source indicator**, not the index year. Many socio-economic indicators lag the index year (the dictionary's `Latest Year` column in the [README](README.md#indicator-dictionary) gives each one's newest data year); IFHV imputes missing years ("an algorithm that allows efficient estimation of missing values", WorldRiskReport 2022).
- **The map tiles hold only the latest year** (W, E, V, S, C, A and `W_change_2000`). Query the GeoParquet for other years and for the indicators.
