# WorldRiskIndex: Portolan mirror

A [Portolan](https://www.portolan-sdi.org/) catalog of the WorldRiskIndex of
[Bündnis Entwicklung Hilft](https://weltrisikobericht.de/worldriskreport/) and the
[Institute for International Law of Peace and Armed Conflict (IFHV)](https://www.ifhv.de/publications/world-risk-report),
Ruhr University Bochum, as GeoParquet country polygons with PMTiles map tiles, data-driven
styles and documentation.

- Catalog: <https://data.source.coop/portolan-mirrors/worldriskindex/catalog.json>
- Hosting page: <https://source.coop/portolan-mirrors/worldriskindex>
- Data browser: <https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/worldriskindex/catalog.json>
- Source: [WorldRiskIndex on HDX](https://data.humdata.org/dataset/worldriskindex)
- Request: [portolan-data#61](https://github.com/portolan-sdi/portolan-data/issues/61)
- Contact: nissim@radiant.earth

| Collection | What it holds |
|---|---|
| `trend` | the longitudinal dataset, every country and year with the index, its components and indicators |
| `archive` | the stand-alone yearly datasets from IFHV's CSV data archive, with each file's methodology and notes |

The indicator dictionary from IFHV's metadata XLSX is in the
[trend README](catalog/trend/README.md#indicator-dictionary). The sibling
[Global Drought Hazard](https://source.coop/portolan-mirrors/global-drought-hazard) mirror holds
the IFHV drought rasters behind the drought exposure indicators.

## License

The data is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The
producers state on the [WorldRiskReport page](https://weltrisikobericht.de/worldriskreport/):
"The data of the WorldRiskIndex by Bündnis Entwicklung Hilft and Institute of International
Law of Peace and Armed Conflict is licensed under a Creative Commons Attribution 4.0
International license (CC BY 4.0)." HDX lists the record as "cc-by" without a version. Cite the
WorldRiskReport of the edition mirrored, as given in the
[catalog README](catalog/README.md#citation).

The country polygons are [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/)
1:50m admin 0 countries v5.1.2, in the public domain. The code in this repository is under the
license in [LICENSE](LICENSE).

## How this mirror stays current

IFHV publishes a new edition once a year, in September or October, and HDX lists the record
with a 365-day update frequency. The [Sync workflow](.github/workflows/sync.yml) runs every
Monday with no person or agent involved:

1. **Probe** (one request, about 70 KB): CKAN `package_show` for the record. The id, URL, size
   and `last_modified` of the seven tracked resources are compared with
   [`tools/upstream.json`](tools/upstream.json). Almost every week the run stops here.
2. **Rebuild**, only when a tracked resource changed: `tools/build_data.py` downloads the trend
   CSV, the CSV data archive and the metadata XLSX (about 10 MB) and rebuilds both collections.
   Its guards stop the run if the release no longer matches what the docs describe. When a
   collection's order-independent row hash changed, the GeoParquet the bucket serves is checked
   against its `file:checksum` and archived as `versions/<date>.parquet` (never overwritten, a
   `version-*` asset), so each earlier edition stays available. Then the new data and the
   metadata are uploaded with the portolan-mirrors org OIDC role, and a separate job commits
   the new metadata.
3. **New edition**: the citation and the class limits of W, E and V come from the
   WorldRiskReport of one edition (`EDITION` in [`tools/wri.py`](tools/wri.py)). When the data's
   latest year moves past it, `tools/make_catalog.py` stops before anything is published and the
   run opens an issue. A person copies the new report's citation and class limits into
   `tools/wri.py`, updates the edition named in `catalog/AGENTS.md`, merges that to `main` and
   starts a new Sync run (workflow_dispatch; re-running the failed run would use the old
   commit). That run publishes the edition and archives the previous one. Corrections within an edition publish with no person involved.
4. **New resource**: a resource with a name the mirror does not know fails the run and opens
   an issue. A person reviews it; nothing is ingested automatically.

A [Docs check](.github/workflows/docs-check.yml) runs every documented query against the bucket
each week, runs rashid on the published catalog, and opens an issue when either fails.

## Working on it

See [AGENTS.md](AGENTS.md) for the generators, the rebuild commands and the publish path, and
[docs/conformance.md](docs/conformance.md) for the validator gate.
