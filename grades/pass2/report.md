# Grader report: worldriskindex (3b0db65)

**Grade: A** (A+ not awarded: candid not met). Ceiling none; 0 invented claims.

| Area | Grade | Summary |
|---|---|---|
| machine-contract | A | rashid 0 errors, 0 warnings, 2 infos (PTL-PRO-002; upstream has no STAC). 248 and 252 table:columns all described; join on iso3+year documented with a uniqueness check. |
| honesty | A | Claims checked against the HDX record, metadata XLSX, WRR 2022/2026 and the data; 0 claim checks failed; counts generated. |
| documentation | A | README and AGENTS at every level: description, producers, rows, vintage, schema, quick start, known issues, joins, CRS/antimeridian quirk, recipes, related drought mirror, provenance, full indicator dictionary. |
| access | A | 11 blocks (10 SQL, 1 Python) against published URLs all succeed; includes a trend/archive join check and a geopandas recipe. |
| visuals | A | Both thumbnails viewed and pass; 7 + 3 described step styles with one default each; report classes for W/E/V; distinct default palettes; tiles start at z0. |
| organization | A | Two single-dataset collections (trend, archive) with short lowercase ids and descriptive titles. |
| maintenance | A | updated current, via links to the HDX record, email contact, nav links at every level, docs generated from the build report. All links resolve. |
| concision | A | No filler; AGENTS do not repeat extents, licenses or row counts; similarity checks report no near copies. |

## Findings

None.

## Computation

1. ceiling: none (rashid 0 errors, 0 warnings)
2. area grades: lowest A; 8 of 8 areas A
3. combine: start at the lowest area grade, A; all areas A -> A
4. honesty cap: 0 invented claims, no cap
5. grade limit: none
6. A requirements: git, ci, logo met; registry waived (submission) -> A
7. A+: candid not met -> A
