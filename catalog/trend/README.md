# WorldRiskIndex trend data (longitudinal)

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/worldriskindex/trend/collection.json) · [Source repository](https://github.com/portolan-mirrors/worldriskindex) · [Report a problem](https://github.com/portolan-mirrors/worldriskindex/issues) · [Hosting repository](https://source.coop/portolan-mirrors/worldriskindex)

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as the producers state on the [WorldRiskReport page](https://weltrisikobericht.de/worldriskreport/). Attribution: WorldRiskIndex by Bündnis Entwicklung Hilft and the Institute for International Law of Peace and Armed Conflict (IFHV), Ruhr University Bochum, CC BY 4.0. Country polygons: Natural Earth.

The longitudinal WorldRiskIndex dataset of [Bündnis Entwicklung Hilft](https://weltrisikobericht.de/worldriskreport/) and [IFHV](https://www.ifhv.de/publications/world-risk-report): the index (W), exposure (E), vulnerability (V) and every component, domain and indicator behind them, recalculated for all years with the current methodology. IFHV revises it every year and says only this dataset should be used for trend analyses. One row per country and year (2000-2026), joined to [Natural Earth](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/) country polygons, as GeoParquet with a PMTiles copy for maps. Values are copied unchanged from IFHV's CSV on the [Humanitarian Data Exchange](https://data.humdata.org/dataset/worldriskindex). Read the [agent guide](AGENTS.md) before you query.

## What the data describes

The WorldRiskIndex rates the latent risk of a country to suffer a humanitarian disaster from extreme natural events and climate change. It is the geometric mean of exposure (E) and vulnerability (V); vulnerability is the geometric mean of susceptibility (S), lack of coping capacities (C) and lack of adaptive capacities (A). Each level is scored from 0 to 100, higher is worse ([HDX record](https://data.humdata.org/dataset/worldriskindex); method chapter of the [WorldRiskReport 2022](https://weltrisikobericht.de/download/2952/), where the current model was introduced). The file has 5,211 rows (`table:row_count` in [collection.json](collection.json)), 193 countries, years 2000 to 2026.

## Columns

| Columns | Meaning |
|---|---|
| `country`, `iso3`, `year` | Country name, ISO 3166-1 alpha-3 code, year |
| `W`, `E`, `V`, `S`, `C`, `A` | Index, the two spheres and the three vulnerability dimensions, 0 to 100 |
| `S_01` ... `S_05`, `C_01` ... `C_03`, `A_01` ... `A_03` | Components of S, C and A |
| `<code>_Norm` | Normalized domain or indicator, 0 to 100 |
| `<code>_Base` | Indicator before normalization, in the unit of the dictionary |
| `geometry`, `bbox` | Natural Earth country polygon and its bounding box |

Every column has a description in `table:columns` in [collection.json](collection.json).

## Quick start

```sql
-- The ten countries with the highest WorldRiskIndex in the latest year
SELECT country, iso3, year, W, E, V
FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet')
WHERE year = (SELECT max(year) FROM read_parquet('https://data.source.coop/portolan-mirrors/worldriskindex/trend/trend.parquet'))
ORDER BY W DESC
LIMIT 10;
```

## Map styles

| Style | Shows | Column | Classes from | Countries per class |
|---|---|---|---|---|
| `worldriskindex` (default) | WorldRiskIndex, 2026 | `W` | WorldRiskReport 2026 | very low (below 2.08): 37; low (2.08 to below 3.36): 39; medium (3.36 to below 6.32): 44; high (6.32 to below 13.73): 34; very high (13.73 and above): 39 |
| `exposure` | Exposure, 2026 | `E` | WorldRiskReport 2026 | very low (below 0.23): 42; low (0.23 to below 0.75): 42; medium (0.75 to below 2.14): 35; high (2.14 to below 8.77): 34; very high (8.77 and above): 40 |
| `vulnerability` | Vulnerability, 2026 | `V` | WorldRiskReport 2026 | very low (below 10.10): 32; low (10.10 to below 15.98): 40; medium (15.98 to below 23.41): 37; high (23.41 to below 32.90): 39; very high (32.90 and above): 45 |
| `susceptibility` | Susceptibility, 2026 | `S` | quintiles of the data | very low (below 8.84): 39; low (8.84 to below 14.44): 38; medium (14.44 to below 21.97): 39; high (21.97 to below 44.08): 38; very high (44.08 and above): 39 |
| `lack-of-coping-capacities` | Lack of coping capacities, 2026 | `C` | quintiles of the data | very low (below 6.28): 39; low (6.28 to below 10.51): 38; medium (10.51 to below 12.55): 38; high (12.55 to below 45.10): 39; very high (45.10 and above): 39 |
| `lack-of-adaptive-capacities` | Lack of adaptive capacities, 2026 | `A` | quintiles of the data | very low (below 28.38): 39; low (28.38 to below 39.85): 38; medium (39.85 to below 48.66): 39; high (48.66 to below 59.02): 38; very high (59.02 and above): 39 |
| `change-since-2000` | Change in the WorldRiskIndex since 2000 | `W_change_2000` | fixed steps | fell by more than 2: 21; fell by 0.5 to 2: 30; within 0.5: 84; rose by 0.5 to 2: 35; rose by more than 2: 23 |

The classes of W, E and V are the WorldRiskReport 2026's ([report](https://weltrisikobericht.de/download/5315/), "Overall Risk" classification). IFHV publishes none for S, C and A, so those styles use quintiles of the mapped year.

## Indicator dictionary

Every row of IFHV's [metadata XLSX](https://data.humdata.org/dataset/1efb6ee7-051a-440f-a2cf-e652fecccf73/resource/6aca2f09-ab01-4ff7-a17d-8cac9686cbba/download/worldriskindex-meta.xlsx) (first sheet), as written there. Each `Indicator` and `Domain` code is a column with the suffix `_Norm` (normalized, 0 to 100) and, for indicators and the `SI_10` and `SI_11` domains, `_Base` (the base value in the unit below). The index, spheres, dimensions and components (`W`, `E`, `V`, `S`, `C`, `A`, `S_01` ...) are columns with no suffix.

| Code | Variable | Type | Unit | Latest year | Data provider | Calculation or source code |
|---|---|---|---|---|---|---|
| `Country` | Country Name |  |  |  | United Nations Statistics Division |  |
| `ISO3` | Three Digit Country Code |  |  |  | United Nations Statistics Division |  |
| `W` | WorldRiskIndex | Index |  |  |  | Geometric Mean of E And V |
| `E` | Exposition | Sphere |  |  | Own Calculations | Geometric Mean Of EI_01, EI_02, EI_03, EI_04, EI_05, EI_06 And EI_07 |
| `EI_01` | Earthquakes | Domain |  |  | Own Calculations | Geometric Mean Of EI_01a, EI_01b, EI_01c, EI_01d, EI_01e And EI_01f |
| `EI_01a` | Annually Averaged Population Exposed To Strong Intensity (Peak Ground Acceleration 0.1 g Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_01b` | Annually Averaged Population Exposed To Strong Intensity (Peak Ground Acceleration 0.1 g Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_01c` | Annually Averaged Population Exposed To Severe Intensity (Peak Ground Acceleration 0.2 g Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_01d` | Annually Averaged Population Exposed To Severe Intensity (Peak Ground Acceleration 0.2 g Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_01e` | Annually Averaged Population Exposed To Extreme Intensity (Peak Ground Acceleration 0.4 g Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_01f` | Annually Averaged Population Exposed To Extreme Intensity (Peak Ground Acceleration 0.4 g Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_02` | Tsunamis | Domain |  |  | Own Calculations | Geometric Mean Of EI_02a, EI_02b, EI_02c, EI_02d, EI_02e And EI_02f |
| `EI_02a` | Annually Averaged Population Exposed To Strong Intensity (Coastal Run-Up Height 1.0 m Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_02b` | Annually Averaged Population Exposed To Strong Intensity (Coastal Run-Up Height 1.0 m Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_02c` | Annually Averaged Population Exposed To Severe Intensity (Coastal Run-Up Height 3.0 m Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_02d` | Annually Averaged Population Exposed To Severe Intensity (Coastal Run-Up Height 3.0 m Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_02e` | Annually Averaged Population Exposed To Extreme Intensity (Coastal Run-Up Height 5.0 m Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_02f` | Annually Averaged Population Exposed To Extreme Intensity (Coastal Run-Up Height 5.0 m Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_03` | Coastal Floodings | Domain |  |  | Own Calculations | Geometric Mean Of EI_03a, EI_03b, EI_03c, EI_03d, EI_03e And EI_03f |
| `EI_03a` | Annually Averaged Population Exposed To Strong Intensity (Inundation Height 0.5 m Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_03b` | Annually Averaged Population Exposed To Strong Intensity (Inundation Height 0.5 m Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_03c` | Annually Averaged Population Exposed To Severe Intensity (Inundation Height 1.0 m Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_03d` | Annually Averaged Population Exposed To Severe Intensity (Inundation Height 1.0 m Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_03e` | Annually Averaged Population Exposed To Extreme Intensity (Inundation Height 2.0 m Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_03f` | Annually Averaged Population Exposed To Extreme Intensity (Inundation Height 2.0 m Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_04` | Riverine Floodings | Domain |  |  | Own Calculations | Geometric Mean Of EI_04a, EI_04b, EI_04c, EI_04d, EI_04e And EI_04f |
| `EI_04a` | Annually Averaged Population Exposed To Strong Intensity (Inundation Height 0.5 m Or Higher) | Indicator | Number | 2026 | Joint Research Center & WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_04b` | Annually Averaged Population Exposed To Strong Intensity (Inundation Height 0.5 m Or Higher) | Indicator | Percent | 2026 | Joint Research Center & WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_04c` | Annually Averaged Population Exposed To Severe Intensity (Inundation Height 1.0 m Or Higher) | Indicator | Number | 2026 | Joint Research Center & WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_04d` | Annually Averaged Population Exposed To Severe Intensity (Inundation Height 1.0 m Or Higher) | Indicator | Percent | 2026 | Joint Research Center & WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_04e` | Annually Averaged Population Exposed To Extreme Intensity (Inundation Height 2.0 m Or Higher) | Indicator | Number | 2026 | Joint Research Center & WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_04f` | Annually Averaged Population Exposed To Extreme Intensity (Inundation Height 2.0 m Or Higher) | Indicator | Percent | 2026 | Joint Research Center & WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_05` | Cyclones | Domain |  |  | Own Calculations | Geometric Mean Of EI_05a, EI_05b, EI_05c, EI_05d, EI_05e And EI_05f |
| `EI_05a` | Annually Averaged Population Exposed To Strong Intensity (Sustained Speeds 119 km/h Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_05b` | Annually Averaged Population Exposed To Strong Intensity (Sustained Speeds 119 km/h Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_05c` | Annually Averaged Population Exposed To Severe Intensity (Sustained Speeds 154 km/h Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_05d` | Annually Averaged Population Exposed To Severe Intensity (Sustained Speeds 154 km/h Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_05e` | Annually Averaged Population Exposed To Extreme Intensity (Sustained Speeds 178 km/h Or Higher) | Indicator | Number | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_05f` | Annually Averaged Population Exposed To Extreme Intensity (Sustained Speeds 178 km/h Or Higher) | Indicator | Percent | 2026 | Global Facility For Disaster Reduction And Recovery / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_06` | Droughts | Domain |  |  | Own Calculations | Geometric Mean Of EI_06a, EI_06b, EI_06c, EI_06d, EI_06e And EI_06f |
| `EI_06a` | Annually Averaged Population Exposed To Strong Intensity (6-Month SPEI 2.0 Or Higher) | Indicator | Number | 2026 | Institute for International Law of Peace and Armed Conflict / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_06b` | Annually Averaged Population Exposed To Strong Intensity (6-Month SPEI 2.0 Or Higher) | Indicator | Percent | 2026 | Institute for International Law of Peace and Armed Conflict / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_06c` | Annually Averaged Population Exposed To Severe Intensity (6-Month SPEI 2.5 Or Higher) | Indicator | Number | 2026 | Institute for International Law of Peace and Armed Conflict / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_06d` | Annually Averaged Population Exposed To Severe Intensity (6-Month SPEI 2.5 Or Higher) | Indicator | Percent | 2026 | Institute for International Law of Peace and Armed Conflict / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_06e` | Annually Averaged Population Exposed To Extreme Intensity (6-Month SPEI 3.0 Or Higher) | Indicator | Number | 2026 | Institute for International Law of Peace and Armed Conflict / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_06f` | Annually Averaged Population Exposed To Extreme Intensity (6-Month SPEI 3.0 Or Higher) | Indicator | Percent | 2026 | Institute for International Law of Peace and Armed Conflict / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `EI_07` | Sea Level Rise | Domain |  |  | Own Calculations | Geometric Mean Of EI_07a And EI_07b |
| `EI_07a` | Potentially Exposed Population To Projected Sea Level Rise (Inundation Height Up To 1.0 m) | Indicator | Number | 2026 | Center For Remote Sensing Of Ice Sheets / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Counts; Weights Given By Inverse Of Return Periods |
| `EI_07b` | Potentially Exposed Population To Projected Sea Level Rise (Inundation Height Up To 1.0 m) | Indicator | Percent | 2026 | Center For Remote Sensing Of Ice Sheets / WorldPop Population Data | Weighted Mean Of Sums Of Affected Raster Cell Shares; Weights Given By Inverse Of Return Periods |
| `V` | Vulnerability | Sphere |  |  | Own Calculations | Geometric Mean Of S, C And A |
| `S` | Susceptibility | Dimension |  |  | Own Calculations | Geometric Mean Of S_01, S_02, S_03, S_04 And S_05 |
| `S_01` | Socio-Economic Development | Component |  |  | Own Calculations | Geometric Mean Of SI_01, SI_02, SI_03 And SI_04 |
| `SI_01` | Prospects Of Healthy Lifespans | Domain |  |  | Own Calculations | Geometric Mean Of SI_01a And SI_01b |
| `SI_01a` | Life Expectancy At Birth | Indicator | Years | 2023 | United Nations Population Division | World Population Prospects 2022 |
| `SI_01b` | Life Expectancy At Age 70 | Indicator | Years | 2023 | United Nations Population Division | World Population Prospects 2022 |
| `SI_02` | Prospects Of Education And Training | Domain |  |  | Own Calculations | Geometric Mean Of SI_02a And SI_02b |
| `SI_02a` | Mean Years Of Schooling | Indicator | Years | 2023 | United Nations Development Program | mys |
| `SI_02b` | School Life Expectancy From Primary To Tertiary Education | Indicator | Years | 2023 | United Nations Development Program | eys |
| `SI_03` | Prospects Of High Standards Of Living | Domain |  |  | Own Calculations | Geometric Mean Of SI_03a And SI_03b |
| `SI_03a` | Gross National Income Per Capita | Indicator | USD PPP per Capita | 2023 | World Bank | NY.GNP.MKTP.CN / SP.POP.TOTL |
| `SI_03b` | Gross National Savings Per Capita | Indicator | USD PPP per Capita | 2023 | World Bank | NY.GNS.ICTR.CN / SP.POP.TOTL |
| `SI_04` | Prospects Of Self-Reliance | Domain |  |  | Own Calculations | Geometric Mean Of SI_04a And SI_04b |
| `SI_04a` | Net Volume Of Official Aid Received Per Capita | Indicator | USD PPP per Capita | 2023 | World Bank | DT.ODA.ALLD.CD / SP.POP.TOTL |
| `SI_04b` | Net Volume Of Personal Remittances Received Per Capita | Indicator | USD PPP per Capita | 2023 | World Bank | (BX.TRF.PWKR.CD.DT – BM.TRF.PWKR.CD.DT) / SP.POP.TOTL |
| `S_02` | Socio-Economic Deprivation | Component |  |  | Own Calculations | Geometric Mean Of SI_05, SI_06, SI_07 And SI_08 |
| `SI_05` | Lacking Access To Civil Infrastructure | Domain |  |  | Own Calculations | Geometric Mean Of SI_05a And SI_05b |
| `SI_05a` | Access To At Least Basic Drinking Water Services | Indicator | Percent | 2023 | World Bank | SH.H2O.BASW.ZS |
| `SI_05b` | Access To At Least Basic Sanitation Services | Indicator | Percent | 2023 | World Bank | SH.STA.BASS.ZS |
| `SI_06` | Lacking Access To Energy Infrastructure | Domain |  |  | Own Calculations | Geometric Mean Of SI_06a And SI_06b |
| `SI_06a` | Access To Electricity | Indicator | Percent | 2023 | World Bank | EG.ELC.ACCS.ZS |
| `SI_06b` | Access To Clean Cooking Fuels | Indicator | Percent | 2022 | World Health Organization | PHE_HHAIR_PROP_POP_CLEAN_FUELS (5651) |
| `SI_07` | Lacking Access To Communication Technology | Domain |  |  | Own Calculations | Geometric Mean Of SI_07a And SI_07b |
| `SI_07a` | Fixed Broadband Subscriptions | Indicator | Units per 1'000 Persons | 2023 | World Bank | IT.NET.BBND / (SP.POP.TOTL / 1000) |
| `SI_07b` | Mobile Cellular Subscriptions | Indicator | Units per 1'000 Persons | 2023 | World Bank | IT.CEL.SETS / (SP.POP.TOTL / 1000) |
| `SI_08` | Lacking Food Security | Domain |  |  | Own Calculations | Geometric Mean Of SI_08a And SI_08b |
| `SI_08a` | Prevalence Of Undernourishment | Indicator | Percent | 2023 | FAO Food Security Suite | 210041 |
| `SI_08b` | Average Dietary Energy Supply Adequacy | Indicator | Percent | 2023 | FAO Food Security Suite | 21010 |
| `S_03` | Societal Disparities | Component |  |  | Own Calculations | Geometric Mean Of SI_09, SI_10 And SI_11 |
| `SI_09` | Economic Disparities | Domain |  |  | Own Calculations | Geometric Mean Of SI_09a And SI_09b |
| `SI_09a` | Pre-Tax Income Gini Coefficient | Indicator | Coefficient | 2023 | World Inequality Database | Pre-Tax Income Shares |
| `SI_09b` | Pre-Tax Top-Buttom Decile Income Share Ratio | Indicator | Coefficient | 2023 | World Inequality Database | Pre-Tax Income Shares |
| `SI_10` | Demographic Disparities | Domain |  |  | Own Calculations | Sum Of SI_10a And SI_10b |
| `SI_10a` | Young Age Dependency | Indicator | Coefficient | 2023 | World Bank | SP.POP.DPND.YG |
| `SI_10b` | Old Age Dependency | Indicator | Coefficient | 2023 | World Bank | SP.POP.DPND.OL |
| `SI_11` | Gender Disparities | Domain |  |  | Own Calculations | Reproduction Of UNDP Gender Inequality Index With SI_11a, SI_11b, SI_11c And SI_11d |
| `SI_11a` | Gender Disparity In Adolescent Fertility | Indicator | Coefficient | 2023 | United Nations Development Program | abr |
| `SI_11b` | Gender Disparity Of Mean Years Of Schooling | Indicator | Coefficient | 2023 | United Nations Development Program | mys_f; mys_m |
| `SI_11c` | Gender Disparity Of School Life Expectancy From Primary To Tertiary Education | Indicator | Coefficient | 2023 | United Nations Development Program | eys_f; eys_m |
| `SI_11d` | Gender Disparity Of Labour Force Participation | Indicator | Coefficient | 2024 | International Labour Organization | EAP_2EAP_SEX_AGE_NB_A |
| `S_04` | Vulnerable Populations Due To Violence, Conflicts And Disaster | Component |  |  | Own Calculations | Geometric Mean Of SI_12, SI_13 And SI_14 |
| `SI_12` | Refugees, Asylum Seekers, Returned Refugees And Other Displaced | Domain |  |  | Own Calculations | Sum Of SI_12a And SI_12b |
| `SI_12a` | Refugees, Asylum Seekers, Returned Refugees And Other Displaced | Indicator | Number | 2025 | UNHCR Refugee Data Finder | REF + ROC + ASY + IDP + IOC + VDA + OOC + STA + RET + RDP |
| `SI_12b` | Refugees, Asylum Seekers, Returned Refugees And Other Displaced | Indicator | Percent | 2025 | UNHCR Refugee Data Finder / World Bank | (REF + ROC + ASY + IDP + IOC + VDA + OOC + STA + RET + RDP) / SP.POP.TOTL |
| `SI_13` | Internally Displaced Persons Due To Natural Disasters | Domain |  |  | Own Calculations | Sum Of SI_13a And SI_13b |
| `SI_13a` | Internally Displaced Persons Due To Natural Disasters | Indicator | Number | 2024 | International Displacement Monitoring Center | Total Number Of IDPs Due To Disasters (Prior To 2008 Extreme Gradient Boosting Is Used To Plausibly Estimate Counts) |
| `SI_13b` | Internally Displaced Persons Due To Natural Disasters | Indicator | Percent | 2024 | International Displacement Monitoring Center / World Bank | Total Number Of IDPs Due To Disasters / SP.POP.TOTL |
| `SI_14` | Internally Displaced Persons Due To Violence And Conflict | Domain |  |  | Own Calculations | Sum Of SI_14a And SI_14b |
| `SI_14a` | Internally Displaced Persons Due To Violence And Conflict | Indicator | Number | 2024 | International Displacement Monitoring Center | Total Number Of IDPs Due To Conflict (Prior To 2009 Extreme Gradient Boosting Is Used To Plausibly Estimate Counts) |
| `SI_14b` | Internally Displaced Persons Due To Violence And Conflict | Indicator | Percent | 2024 | International Displacement Monitoring Center / World Bank | Total Number Of IDPs Due To Conflict / SP.POP.TOTL |
| `S_05` | Vulnerable Populations Due To Diseases And Epidemics | Component |  |  | Own Calculations | Geometric Mean Of SI_15a, SI_15b, SI_15c And SI_15d |
| `SI_15a` | Prevalence Of HIV And AIDS | Indicator | Cases per 100'000 Persons | 2023 | Institute for Health Metrics and Evaluation Global Burden Of Disease Study | Measure: Prevalence - Cause: 'HIV/AIDS' |
| `SI_15b` | Prevalence Of Tuberculosis And Respiratory Diseases | Indicator | Cases per 100'000 Persons | 2023 | Institute for Health Metrics and Evaluation Global Burden Of Disease Study | Measure: Prevalence - Cause: 'Respiratory Infections and Tuberculosis' |
| `SI_15c` | Prevalence Of Neglegted Tropical Diseases And Malaria | Indicator | Cases per 100'000 Persons | 2023 | Institute for Health Metrics and Evaluation Global Burden Of Disease Study | Measure: Prevalence - Cause: 'Neglected Tropical Diseases and Malaria' |
| `SI_15d` | Prevalence Of Other Infectious Diseases | Indicator | Cases per 100'000 Persons | 2023 | Institute for Health Metrics and Evaluation Global Burden Of Disease Study | Measure: Prevalence - Cause: 'Other Infectious Diseases' |
| `C` | Lack Of Coping Capacities | Dimension |  |  | Own Calculations | Geometric Mean Of C_01, C_02 And C_03 |
| `C_01` | Recent Societal Shocks | Component |  |  | Own Calculations | Geometric Mean Of CI_01 And CI_02 |
| `CI_01` | Recent Societal Shocks Due To Natural Disasters | Domain |  |  | Own Calculations | Geometric Mean Of CI_01a And CI_01b |
| `CI_01a` | Average Population Affected By Disasters In The Last 5 Years | Indicator | Number | 2025 | Emergency Event Database | Five-Year-Average Of Total Number Of Affected (Linearly Weighted 5-Year Moving Average With Higher Weight On Recent Years) |
| `CI_01b` | Average Population Affected By Disasters In The Last 5 Years | Indicator | Percent | 2025 | Emergency Event Database / World Bank | Five-Year-Average Of Total Number Of Affected / SP.POP.TOTL (Linearly Weighted 5-Year Moving Average With Higher Weight On Recent Years) |
| `CI_02` | Recent Societal Shocks Due To Violence And Conflicts | Domain |  |  | Own Calculations | Geometric Mean Of CI_02a And CI_02b |
| `CI_02a` | Average Population Killed In Conflicts In The Last 5 Years | Indicator | Number | 2024 | Uppsala Conflict Data Program | Five-Year-Average Of Total Number Of Fatalities |
| `CI_02b` | Average Population Killed In Conflicts In The Last 5 Years | Indicator | Percent | 2024 | Uppsala Conflict Data Program / World Bank | Five-Year-Average Of Total Number Of Fatalities / SP.POP.TOTL |
| `C_02` | State And Government | Component |  |  | Own Calculations | Geometric Mean Of CI_03 And CI_04 |
| `CI_03` | Democratic Principles | Domain |  |  | Own Calculations | Geometric Mean Of CI_03a And CI_03b |
| `CI_03a` | Control Of Corrpution | Indicator | Score | 2023 | World Bank | CC.EST |
| `CI_03b` | Rule Of Law | Indicator | Score | 2023 | World Bank | RL.EST |
| `CI_04` | Governmental Responsibilities | Domain |  |  | Own Calculations | Geometric Mean Of CI_04a And CI_04b |
| `CI_04a` | Government Effectiveness | Indicator | Score | 2023 | World Bank | GE.EST |
| `CI_04b` | Political Stability And Abscence Of Violence And Terror | Indicator | Score | 2023 | World Bank | PV.EST |
| `C_03` | Health Care Capacities | Component |  |  | Own Calculations | Geometric Mean Of CI_05, CI_06 And CI_07 |
| `CI_05` | Personnel Capacities | Domain |  |  | Own Calculations | Geometric Mean Of CI_05a And CI_05b |
| `CI_05a` | Medical Doctors And Practitioners | Indicator | Persons per 1'000 Persons | 2023 | World Health Organization / World Bank | 5315 / SP.POP.TOTL |
| `CI_05b` | Nurses And Midwives | Indicator | Persons per 1'000 Persons | 2023 | World Health Organization / World Bank | 5320 / SP.POP.TOTL |
| `CI_06` | Structural Capacities | Domain |  |  | Own Calculations | Geometric Mean Of CI_06a And CI_06b |
| `CI_06a` | Hospital Beds | Indicator | Units per 1'000 Persons | 2023 | World Health Organization / World Bank | 97 / SP.POP.TOTL |
| `CI_06b` | Current Health Expenditures per Capita | Indicator | USD PPP per Capita | 2023 | World Bank | (SH.XPD.CHEX.PC.CD * NY.GDP.MKTP.CD) / PA.NUS.PPP / SP.POP.TOTL |
| `CI_07` | Vulnerabale Groups | Domain |  |  | Own Calculations | Geometric Mean Of CI_07a And CI_07b |
| `CI_07a` | Maternal Mortality Rate | Indicator | Deaths per 100'000 Births | 2023 | United Nations Development Program | mmr |
| `CI_07b` | U5 Child Mortality Rate | Indicator | Deaths per 100'000 Births | 2023 | World Bank | SH.DYN.MORT |
| `A` | Lack Of Adaptive Capacities | Dimension |  |  | Own Calculations | Geometric Mean Of A_01, A_02 And A_03 |
| `A_01` | Research And Educaction | Component |  |  | Own Calculations | Geometric Mean Of AI_01 And AI_02 |
| `AI_01` | Education Dimension | Domain |  |  | Own Calculations | Geometric Mean Of AI_01a, AI_01b And AI_01c |
| `AI_01a` | Government Expenditure On Primary And Secondary Education Per Capita | Indicator | USD PPP per Capita | 2024 | UNESCO Institute for Statistics | XGDP_1_FSGOV + XGDP_2T3_FSGOV |
| `AI_01b` | Number Of Teachers In Primary And Secondary Education | Indicator | Persons per 1'000 Students | 2024 | UNESCO Institute for Statistics | (20162 + 20182) / (20062 + 20082) / 1000) |
| `AI_01c` | Gross Enrolment Rate In Primary And Secondary Education | Indicator | Rate | 2024 | UNESCO Institute for Statistics | GER_1T3 |
| `AI_02` | Research Dimension | Domain |  |  | Own Calculations | Geometric Mean Of AI_02a, AI_02b And AI_02c |
| `AI_02a` | Government Expenditure On Research And Development Per Capita | Indicator | USD PPP per Capita | 2023 | UNESCO Institute for Statistics / World Bank | 20600 / SP.POP.TOTL |
| `AI_02b` | Personnel In Research And Development | Indicator | Persons per 1'000 Persons | 2023 | UNESCO Institute for Statistics | RESDEN_INHAB_TFTE |
| `AI_02c` | Gross Enrolment Rate In Tertiary Education | Indicator | Rate | 2023 | World Bank | SE.TER.ENRR |
| `A_02` | Long-Term Health And Deprivation Effects | Component |  |  | Own Calculations | Gemetric Mean OF AI_03 And AI_04 |
| `AI_03` | Long-Term Deprivative Effects | Domain |  |  | Own Calculations | Geometric Mean Of AI_03a, AI_03b And AI_03c |
| `AI_03a` | Risk Due To Unsafe Water And Sanitation Sources | Indicator | Disability-Adjusted Years Of Lost Life | 2023 | Institute for Health Metrics and Evaluation Global Burden Of Disease Study | Measure: Disability-Adjusted Years Of Lost Life - Risk: 'Unsafe Water, Sanitation and Handwashing' |
| `AI_03b` | Risk Due To Particulate Matter Air Pollution | Indicator | Disability-Adjusted Years Of Lost Life | 2023 | Institute for Health Metrics and Evaluation Global Burden Of Disease Study | Measure: Disability-Adjusted Years Of Lost Life - Risk: 'Particulate Matter Pollution' |
| `AI_03c` | Risk Due To Child And Maternal Malnutrition | Indicator | Disability-Adjusted Years Of Lost Life | 2023 | Institute for Health Metrics and Evaluation Global Burden Of Disease Study | Measure: Disability-Adjusted Years Of Lost Life - Risk: 'Child and Maternal Malnutrition' |
| `AI_04` | Long-Term Health Effects | Domain |  |  | Own Calculations | Geometric Mean Of AI_04a, AI_04b And AI_04c |
| `AI_04a` | Percentage Of Children With Third DTP Dosage | Indicator | Percent | 2023 | World Health Organization | WHS4_100 |
| `AI_04b` | Percentage Of Children With Third Polio Dosage | Indicator | Percent | 2023 | World Health Organization | WHS4_544 |
| `AI_04c` | Percentage Of Children With Second Measles Dosage | Indicator | Percent | 2023 | World Health Organization | MCV2 |
| `A_03` | Investment Capacities | Component |  |  | Own Calculations | Geometric Mean Of AI_05a And AI_05b |
| `AI_05a` | Gross Fixed Capital Formation Per Capita | Indicator | USD PPP per Capita | 2024 | World Bank | NE.GDI.FTOT.CD / SP.POP.TOTL (Linearly Weighted 5-Year Moving Average With Higher Weight On Recent Years) |
| `AI_05b` | General Consumer Price Instability | Indicator | Rate | 2025 | International Monetary Fund | Average Consumer Price Inflation Rate (Linearly Weighted 5-Year Moving Average With Higher Weight On Recent Years) |

## Known limitations

- IFHV revises the longitudinal dataset every year, so a value for a past year can change between releases. Earlier releases stay available as `version-*` assets.
- The index covers latent risk from natural hazards and climate change; conflicts, wars and pandemics are only partly or not at all considered, and some vulnerability categories (infrastructure, social networks, material security) are missing for lack of data (HDX record, caveats).
- The metadata XLSX lists `SI_11a` to `SI_11d`; the CSV has only `SI_11_Norm` and `SI_11_Base`.

## Provenance

- Source: [WorldRiskIndex on HDX](https://data.humdata.org/dataset/worldriskindex), uploaded by IFHV; HDX last modified the resource on 2026-09-23.
- Processing: Built by [tools/build_data.py](https://github.com/portolan-mirrors/worldriskindex/blob/main/tools/build_data.py) from `worldriskindex-trend.csv` (sha256 `750cabad9ddbd01365b9eaf030d6ccaa8ca39ce0152b50669d90038185867880`), downloaded from the HDX record. `WRI.Country`, `ISO3.Code` and `Year` are renamed `country`, `iso3` and `year`; every other column keeps IFHV's code and value. Polygons: Natural Earth 1:50m admin 0 countries v5.1.2 (public domain), dissolved by `ISO_A3_EH` and joined on `iso3`; `AUS` merges Ashmore and Cartier Islands; Australia; Indian Ocean Territories. Rows are in Hilbert order with a `bbox` covering column (GeoParquet 1.1). The PMTiles hold 10 columns, listed in the `pmtiles` asset description, built with tippecanoe -Z0 -z6 --no-tile-stats --detect-shared-borders --no-tiny-polygon-reduction.
- Updates: see [How this mirror stays current](https://github.com/portolan-mirrors/worldriskindex#how-this-mirror-stays-current).
- Related: the [Global Drought Hazard](https://source.coop/portolan-mirrors/global-drought-hazard) mirror holds the IFHV drought hazard rasters behind the drought exposure indicators `EI_06a` to `EI_06f`.

## Citation

Bündnis Entwicklung Hilft / IFHV (2026): WorldRiskReport 2026. Berlin: Bündnis Entwicklung Hilft. ISBN 978-3-946785-22-4.
