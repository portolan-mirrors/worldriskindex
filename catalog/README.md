# WorldRiskIndex

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/worldriskindex/catalog.json) · [Source repository](https://github.com/portolan-mirrors/worldriskindex) · [Report a problem](https://github.com/portolan-mirrors/worldriskindex/issues) · [Hosting repository](https://source.coop/portolan-mirrors/worldriskindex)

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as the producers state on the [WorldRiskReport page](https://weltrisikobericht.de/worldriskreport/). Attribution: WorldRiskIndex by Bündnis Entwicklung Hilft and the Institute for International Law of Peace and Armed Conflict (IFHV), Ruhr University Bochum, CC BY 4.0. Country polygons: Natural Earth.

Mirror of the WorldRiskIndex of [Bündnis Entwicklung Hilft](https://weltrisikobericht.de/worldriskreport/) and [IFHV](https://www.ifhv.de/publications/world-risk-report), Ruhr University Bochum: a disaster risk score for 193 countries from exposure to natural hazards and societal vulnerability, with every component and indicator. The trend data and the archive of stand-alone yearly datasets, joined to Natural Earth country polygons, as GeoParquet with PMTiles and map styles. Converted from the [HDX record](https://data.humdata.org/dataset/worldriskindex) with values unchanged, under CC BY 4.0. Start with the [agent guide](AGENTS.md).

The WorldRiskIndex is part of the WorldRiskReport, published every year by Bündnis Entwicklung Hilft and IFHV. Humanitarian agencies, donors and journalists use it to compare countries. This mirror covers 2000 to 2026.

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
