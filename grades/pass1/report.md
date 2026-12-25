# Grader report: worldriskindex (5c26438)

**Grade: A** (A+ not awarded: candid not met). Ceiling none; 0 invented claims.

| Area | Grade | Summary |
|---|---|---|
| machine-contract | A | rashid 0 errors, 0 warnings, 2 infos (PTL-PRO-002; upstream has no STAC). 248 and 252 table:columns all described; join on iso3+year documented with a uniqueness check. |
| honesty | B | Claims checked against the HDX record, metadata XLSX, WRR 2022/2026 and the data; 0 claim checks failed; counts generated. One hand-written current-release statement (F1). |
| documentation | A | README and AGENTS at every level: description, producers, rows, vintage, schema, quick start, known issues, joins, CRS/antimeridian quirk, recipes, related drought mirror, provenance, full indicator dictionary. |
| access | A | 11 blocks (10 SQL, 1 Python) against published URLs all succeed; includes a trend/archive join check and a geopandas recipe. |
| visuals | A | Both thumbnails viewed and pass; 7 + 3 described step styles with one default each; report classes for W/E/V; distinct default palettes; tiles start at z0. |
| organization | A | Two single-dataset collections (trend, archive) with short lowercase ids and descriptive titles. |
| maintenance | B | updated current, via links to the HDX record, email contact, nav links at every level, docs generated from the build report. One link 404 at collection time (F2). |
| concision | A | No filler; AGENTS do not repeat extents, licenses or row counts; similarity checks report no near copies. |

## Findings

- **F1** (honesty, minor, drift-prone): True today (query returns 0, read-me.csv says Revision 2026 for every file), but hand-written and wrong after a release whose archive differs; the weekly docs check would fail rather than the text updating. Fix: State the expected result conditionally and point at the methodology query instead of asserting the current release.
- **F2** (maintenance, minor, broken): https://github.com/portolan-mirrors/worldriskindex/blob/main/tools/build_data.py returned 404 because the repo had not been pushed when facts were collected. Fix: Push the repository before publishing (done; the URL now returns 200).

## Computation

1. ceiling: none (rashid 0 errors, 0 warnings)
2. area grades: lowest B; 6 of 8 areas A
3. combine: start at the lowest area grade, B; 6 of the other 7 areas are A (at least five), so raise one step -> A
4. honesty cap: 0 invented claims, no cap
5. grade limit: none
6. A requirements: git, ci, logo met; registry waived (submission) -> A
7. A+: candid not met -> A
