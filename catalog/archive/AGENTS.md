# AGENTS.md: WorldRiskIndex data archive

Every claim here is quoted from the [HDX record](https://data.humdata.org/dataset/worldriskindex) or the archive's read-me.csv, or measured with the query beside it. The catalog-wide quirks are in the [root agent guide](../AGENTS.md); read it first.

File: `https://data.source.coop/portolan-mirrors/worldriskindex/archive/archive.parquet`. One row per country (`iso3`) and stand-alone dataset (`year`); the row count is `table:row_count` in [collection.json](collection.json).

## What it is

IFHV's "archive of stand-alone datasets from the annual WorldRiskReport" (HDX resource description), the CSV files `worldriskindex-<year>.csv` stacked into one table. `source_file`, `publication_date`, `methodology` and `notes` come from the zip's read-me.csv. HDX: "there is a possibility of discrepancies between the longitudinal dataset and the stand-alone datasets, which is why only the former should be used for valid trend analyses."

## Recipes

What each stand-alone file says about itself:

```sql
SELECT methodology, notes, count(DISTINCT year) AS files, min(year) AS first, max(year) AS last
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/archive/archive.parquet')
GROUP BY ALL
ORDER BY first;
```

Rows whose W, E or V differ from the trend data for the same country and year. The check returns 0 when every stand-alone file was recalculated with the trend data's methodology (the query above shows each file's `methodology`); a nonzero count means the archive holds older calculations:

```sql
SELECT count(*) AS differing_rows
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet') t
JOIN read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/archive/archive.parquet') a USING (iso3, year)
WHERE t.W IS DISTINCT FROM a.W OR t.E IS DISTINCT FROM a.E OR t.V IS DISTINCT FROM a.V;
```

## Quirks

- **`publication_date` is text as IFHV writes it** (day, month name and year, with ordinals such as "23th"), not a date type.
- **`year` comes from the file name.** The stand-alone CSVs have no year column.
- **Older models are not here.** HDX's "WorldRiskIndex Legacy Data Archive" holds the 2011-2021 and 2022-2025 models and "is no longer maintained or updated"; this mirror does not convert it.
- **The map tiles hold W of every year** as `W_<year>`; the styles show 2000, 2010 and 2020.
