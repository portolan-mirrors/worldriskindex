# WorldRiskIndex

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/worldriskindex/catalog.json) · [Source repository](https://github.com/portolan-mirrors/worldriskindex) · [Report a problem](https://github.com/portolan-mirrors/worldriskindex/issues) · [Hosting repository](https://source.coop/portolan-mirrors/worldriskindex)

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as the producers state on the [WorldRiskReport page](https://weltrisikobericht.de/worldriskreport/). Attribution: WorldRiskIndex by Bündnis Entwicklung Hilft and the Institute for International Law of Peace and Armed Conflict (IFHV), Ruhr University Bochum, CC BY 4.0. Country polygons: Natural Earth.

Mirror of the WorldRiskIndex of [Bündnis Entwicklung Hilft](https://weltrisikobericht.de/worldriskreport/) and [IFHV](https://www.ifhv.de/publications/world-risk-report), Ruhr University Bochum: a disaster risk score for 193 countries from exposure to natural hazards and societal vulnerability, with every component and indicator. The trend data and the archive of stand-alone yearly datasets, joined to Natural Earth country polygons, as GeoParquet with PMTiles and map styles. Converted from the [HDX record](https://data.humdata.org/dataset/worldriskindex) with values unchanged, under CC BY 4.0. Start with the [agent guide](AGENTS.md).

The WorldRiskIndex is part of the WorldRiskReport, published every year by Bündnis Entwicklung Hilft and IFHV. This mirror covers 2000 to 2026.

## Uses and limits

Quoted from the method chapter of the [WorldRiskReport 2022](https://weltrisikobericht.de/download/2952/) and the [HDX record](https://data.humdata.org/dataset/worldriskindex):

- **Suited to:** "At the global level, risk analyses provide opportunities for comparison and an overview of the distribution of global disaster risks. They are particularly useful for strategic decision-making at the program level of humanitarian organizations and in lobbying and advocacy work."
- **Not suited to project planning:** "global risk analyses can rarely be used at project level. Moreover, local perceptions and assessments of disaster risks are not taken into account due to methodological limitations."
- **Not a measure of conflict, war or pandemic risk:** "A transfer of the WorldRiskIndex results to these areas is therefore not possible, or only possible to a limited degree."
- **Known gaps:** infrastructure, social networks and material security "could not be included in the calculation despite their practical relevance due to a lack of data availability". Missing indicator values are imputed, and the newest year often carries the last available value of an indicator ("the data values of 2018 were taken as the latest data value, unless more recent data was available", 2022 model).

A note from this mirror, not from IFHV: the producers publish no uncertainty or confidence range for the scores, so a small score difference, and the rank order it creates between neighbouring countries, may not be meaningful. Comparing classes is the safer reading.

## Collections

| Collection | Rows | Docs |
|---|---|---|
| [WorldRiskIndex trend data (longitudinal)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/worldriskindex/trend/collection.json) | 5,211 | [README](trend/README.md) · [AGENTS.md](trend/AGENTS.md) |
| [WorldRiskIndex data archive (stand-alone yearly datasets)](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/worldriskindex/archive/collection.json) | 5,211 | [README](archive/README.md) · [AGENTS.md](archive/AGENTS.md) |

Both collections have one GeoParquet file with every source column, a PMTiles file and several map styles. They join on `iso3` and `year`; see [AGENTS.md](AGENTS.md). The indicator dictionary is in the [trend README](trend/README.md#indicator-dictionary).

## Provenance

- Producers: [Bündnis Entwicklung Hilft](https://weltrisikobericht.de/worldriskreport/) and [IFHV](https://www.ifhv.de/publications/world-risk-report). Source: [WorldRiskIndex on HDX](https://data.humdata.org/dataset/worldriskindex).
- Country polygons: [Natural Earth](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/) 1:50m admin 0 countries v5.1.2, public domain ([terms](https://www.naturalearthdata.com/about/terms-of-use/)).
- Host: Portolan Mirrors (nissim@radiant.earth), from the [source repository](https://github.com/portolan-mirrors/worldriskindex).
- The mirror checks the HDX record each week; see [How this mirror stays current](https://github.com/portolan-mirrors/worldriskindex#how-this-mirror-stays-current).
- Related: [Global Drought Hazard](https://source.coop/portolan-mirrors/global-drought-hazard), IFHV's drought hazard rasters, which feed the drought exposure indicators.

## Citation

Bündnis Entwicklung Hilft / IFHV (2026): WorldRiskReport 2026. Berlin: Bündnis Entwicklung Hilft. ISBN 978-3-946785-22-4.
