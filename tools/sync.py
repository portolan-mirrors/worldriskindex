#!/usr/bin/env python3
"""Keep the mirror in step with the WorldRiskIndex record on HDX.

IFHV publishes a new edition once a year, in September or October, and HDX
gives the record an update frequency of 365 days. The job is cheap and
nearly always does nothing:

probe (every run, one request of about 70 KB)
    CKAN package_show for the record. For each of the seven tracked resources
    (tools/wri.py RESOURCES) compare id, url, size and last_modified with
    tools/upstream.json.

    unchanged      -> exit 0, changed=false.
    resource moved -> changed=probe; the rebuild step runs.
    new resource   -> a resource with a name this mirror does not know. It is
                      never ingested: the run exits 2 so the report job opens
                      an issue. --accept-new-resources records it as seen.
    lost resource  -> a tracked resource is gone: exit 1 (issue).

rebuild (only when a tracked resource changed, or with --force)
    1. tools/build_data.py --fresh into the work dir. Its guards stop the run
       when the new release breaks what the docs describe (193 countries per
       year, contiguous years, every column in the dictionary, populated
       style classes).
    2. Compare each collection's order-independent row hash with the one in
       tools/build_report.json. Equal: only a document or the upload changed.
       Record the check, regenerate the metadata (source checksums) and
       publish no data (changed=metadata).
    3. For each changed collection, download the current published GeoParquet,
       check it against the file:checksum in collection.json, and stage it as
       versions/<previous data sync time>.parquet (never replaced). If the
       bucket already serves the rebuilt rows, an earlier run failed after its
       data upload: the archive it uploaded is verified instead.
    4. tools/make_catalog.py with the new files (it stops when the data's
       latest year is newer than tools/wri.py EDITION, so a new edition waits
       for a person to copy in the new report's citation and class limits), then tools/thumbnail.py if a
       chiitiler server is up (all thumbnails replaced or none).
    5. Stage the files to publish, hard-linked: archives under
       <work>/stage-archive, the changed collections' GeoParquet and PMTiles
       under <work>/stage-data. The workflow uploads archives first, the new
       data next and the metadata last.

    On a failure catalog/, the build report and upstream.json are restored.

    python3 tools/sync.py --probe-only
    python3 tools/sync.py --work ../worldriskindex-work [--force] [--dry-run]

In GitHub Actions it writes `changed=` to $GITHUB_OUTPUT: `false`, `probe`
(from --probe-only: run the rebuild), `metadata` (publish and commit metadata
only) or `true` (publish archives, data and metadata).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wri  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "tools" / "upstream.json"
REPORT = ROOT / "tools" / "build_report.json"
CATALOG = ROOT / "catalog"
PUBLIC = f"https://data.source.coop/portolan-mirrors/{wri.SLUG}"
FIELDS = ("id", "url", "size", "last_modified")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": wri.USER_AGENT})
    return urllib.request.urlopen(req, timeout=120)


def state_from(pkg: dict) -> dict:
    """The probe state of one package_show result."""
    by_name: dict[str, list] = {}
    for r in pkg["resources"]:
        by_name.setdefault(r.get("name"), []).append(r)
    tracked = {}
    for key, name in wri.RESOURCES.items():
        hits = by_name.get(name, [])
        if len(hits) != 1:
            raise SystemExit(f"HDX record has {len(hits)} resources named {name!r}; a tracked "
                             "resource was removed or duplicated")
        tracked[key] = {"name": name, **{f: hits[0].get(f) for f in FIELDS}}
    known = set(wri.RESOURCES.values())
    others = sorted(n for n in by_name if n not in known)
    return {"package": {"id": pkg["id"], "name": pkg["name"],
                        "metadata_modified": pkg["metadata_modified"],
                        "license_id": pkg.get("license_id")},
            "resources": tracked, "other_resources": others}


def probe() -> dict:
    with http(wri.PACKAGE_SHOW) as r:
        body = json.load(r)
    if body.get("success") is not True:
        raise SystemExit("HDX package_show did not succeed")
    return state_from(body["result"])


def output(**kv) -> None:
    gh = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if gh:
            with open(gh, "a") as f:
                f.write(f"{k}={v}\n")


def compare(old: dict, new: dict) -> tuple[bool, list[str]]:
    """(a tracked resource changed, names of resources not seen before)."""
    changed = any(old["resources"].get(k, {}).get(f) != v.get(f)
                  for k, v in new["resources"].items() for f in FIELDS)
    added = [n for n in new["other_resources"] if n not in old.get("other_resources", [])]
    return changed, added


def sha256_multihash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "1220" + h.hexdigest()


def generated_files() -> list[Path]:
    """The exact catalog files tools/make_catalog.py and tools/thumbnail.py
    write, named from tools/wri.py. A hand-written file is never touched by a
    rollback."""
    out = [CATALOG / "catalog.json", CATALOG / "README.md"]
    for cid in wri.COLLECTIONS:
        d = CATALOG / cid
        out += [d / "collection.json", d / "README.md", d / "thumbnail.png"]
        out += [d / "styles" / f"{st['id']}.json" for st in wri.STYLES[cid]]
    return [p for p in out if p.exists()]


def version_label(stamp: str) -> str:
    """2026-12-25T05:00:00Z -> 2026-12-25T050000Z (two syncs a day never collide)."""
    return stamp.replace(":", "")


def download(url: str, dest: Path) -> str | None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with http(url) as r, dest.open("wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    return sha256_multihash(dest)


def same_rows(a: Path, b: Path) -> bool:
    import build_data
    con = build_data.connect("4GB")
    return build_data.table_hash(con, a) == build_data.table_hash(con, b)


def archive_current(cid: str, label: str, stage: Path, rebuilt: Path) -> Path:
    coll = json.loads((CATALOG / cid / "collection.json").read_text())
    want = coll["assets"]["data"]["file:checksum"]
    dest = stage / cid / "versions" / f"{label}.parquet"
    got = download(f"{PUBLIC}/{cid}/{cid}.parquet", dest)
    if got == want:
        return dest
    if got is not None and same_rows(dest, rebuilt):
        print(f"{cid}: the bucket already serves the rebuilt rows; checking the archive "
              "an earlier run uploaded")
        got = download(f"{PUBLIC}/{cid}/versions/{label}.parquet", dest)
        if got == want:
            return dest
    raise SystemExit(f"{cid}: the published GeoParquet does not match collection.json "
                     f"({got} != {want}). Something else wrote to the bucket; stop.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--work", type=Path, default=ROOT.parent / "worldriskindex-work")
    ap.add_argument("--force", action="store_true", help="rebuild even if HDX is unchanged")
    ap.add_argument("--dry-run", action="store_true", help="report and stop before building")
    ap.add_argument("--accept-new-resources", default="",
                    help="comma-separated resource names to record as seen without ingesting")
    args = ap.parse_args()

    old = json.loads(UPSTREAM.read_text())
    new = probe()
    changed, added = compare(old, new)
    accepted = {n.strip() for n in args.accept_new_resources.split(",") if n.strip()}
    unreviewed = [n for n in added if n not in accepted]
    to_record = [n for n in added if n in accepted]
    print(json.dumps({"previous": old["package"], "now": new["package"],
                      "resources_changed": changed, "new_resources": added}, indent=1))
    if unreviewed:
        print("The HDX record has resources this mirror does not know:\n  " +
              "\n  ".join(unreviewed) +
              "\nThey need a review before they are mirrored. Nothing is ingested. Rerun with "
              "--accept-new-resources to record them as seen.", file=sys.stderr)
        output(changed="false")
        return 2
    if args.probe_only:
        output(changed="probe" if (changed or args.force or to_record) else "false")
        return 0
    if not (changed or args.force or to_record):
        print("upstream unchanged; nothing to do")
        output(changed="false")
        return 0
    if args.dry_run:
        print("dry run: would " + ("rebuild both collections from HDX" if changed or args.force
                                   else f"record the accepted resources {to_record}"))
        output(changed="false")
        return 0

    stamp = now()
    data_synced = old.get("data_synced", old["synced"])
    new.update(checked=stamp, synced=stamp, data_synced=data_synced)
    work = args.work.resolve()
    saved = {path: path.read_text() for path in (REPORT, UPSTREAM)}
    snapshot = {p: p.read_bytes() for p in generated_files()}
    try:
        if not (changed or args.force):
            print(f"recording the accepted resources {to_record}; nothing else changed")
            UPSTREAM.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
            subprocess.run([sys.executable, str(ROOT / "tools" / "make_catalog.py")], check=True)
            output(changed="metadata")
            return 0
        return rebuild(work, new, stamp, data_synced)
    except BaseException:
        for path, text in saved.items():
            path.write_text(text)
        for path in generated_files():
            if path not in snapshot:
                path.unlink()
        for path, data in snapshot.items():
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)
        print("sync failed: the generated catalog files, tools/build_report.json and "
              "tools/upstream.json restored", file=sys.stderr)
        raise


def rebuild(work: Path, new: dict, stamp: str, data_synced: str) -> int:
    old_report = json.loads(REPORT.read_text())
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_data.py"), "--work", str(work),
                    "--fresh"], check=True)
    report = json.loads(REPORT.read_text())
    changed = [cid for cid in wri.COLLECTIONS
               if report[cid]["row_hash"] != old_report[cid]["row_hash"]]
    if not changed:
        print("HDX changed but both collections hash the same; recording the check and "
              "refreshing the metadata (source checksums)")
        UPSTREAM.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
        subprocess.run([sys.executable, str(ROOT / "tools" / "make_catalog.py")], check=True)
        output(changed="metadata")
        return 0
    if set(changed) != set(wri.COLLECTIONS):
        # Both collections come from one build and one report, so a partial
        # republish would leave the unchanged one described by the new
        # report. Publish both; the unchanged one gets a version too.
        print(f"only {changed} changed; republishing both so the report stays consistent")
        changed = list(wri.COLLECTIONS)

    new["data_synced"] = stamp
    stage = work / "stage-archive"
    data_stage = work / "stage-data"
    for d in (stage, data_stage):
        if d.exists():
            shutil.rmtree(d)
    label = version_label(data_synced)
    archive_args = []
    for cid in changed:
        path = archive_current(cid, label, stage, work / "publish" / cid / f"{cid}.parquet")
        archive_args += ["--archive", f"{cid}:{label}:{path}"]
    UPSTREAM.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
    catalog = [sys.executable, str(ROOT / "tools" / "make_catalog.py"),
               "--data-dir", str(work / "publish")]
    subprocess.run(catalog + archive_args, check=True)
    thumb = subprocess.run([sys.executable, str(ROOT / "tools" / "thumbnail.py"),
                            "--data-dir", str(work / "publish")])
    if thumb.returncode != 0:
        print("thumbnail render failed or no server; the previous thumbnails stay")
    subprocess.run(catalog, check=True)
    for cid in changed:
        for name in (f"{cid}.parquet", f"{cid}.pmtiles"):
            dest = data_stage / cid / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(work / "publish" / cid / name, dest)
    print(f"staged {', '.join(changed)}: archives in {stage}, new files in {data_stage}")
    output(changed="true", collections=",".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
