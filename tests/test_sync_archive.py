#!/usr/bin/env python3
"""Offline checks of the parts of the sync that protect published data.

1. tools/sync.py archive_current: a published file that matches its
   file:checksum is staged as versions/<label>.parquet; a bucket that already
   serves the rebuilt rows is accepted only when the archive an earlier run
   uploaded matches; any other bytes stop the sync.
2. tools/sync.py main(): a failure during the rebuild leaves the generated
   catalog files, build_report.json and upstream.json byte-identical.
3. tools/make_catalog.py: `version-*` assets survive regeneration, an
   archive label that already records another file stops the generator, a
   new edition stops it, and the archive methodology text follows the data.

No network: downloads, the row comparison and the probe are replaced with
fakes, and the module paths point at a temporary copy of catalog/ and tools/.

    python3 tests/test_sync_archive.py
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_catalog as mc  # noqa: E402
import sync  # noqa: E402

failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    print(("ok    " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)


def raises(fn, msg: str) -> None:
    try:
        fn()
    except SystemExit:
        check(True, msg)
        return
    check(False, msg)


tmp = Path(tempfile.mkdtemp())
try:
    cat = tmp / "catalog"
    shutil.copytree(ROOT / "catalog", cat)
    tools = tmp / "tools"
    tools.mkdir()
    for name in ("build_report.json", "upstream.json"):
        shutil.copy(ROOT / "tools" / name, tools / name)
    sync.CATALOG, sync.REPORT, sync.UPSTREAM = cat, tools / "build_report.json", tools / "upstream.json"
    mc.CAT = cat

    published = b"published parquet bytes"
    want = "1220" + __import__("hashlib").sha256(published).hexdigest()
    coll_path = cat / "trend" / "collection.json"
    coll = json.loads(coll_path.read_text())
    coll["assets"]["data"]["file:checksum"] = want
    coll_path.write_text(json.dumps(coll))

    served: dict[str, bytes] = {}

    def fake_download(url: str, dest: Path):
        if url not in served:
            return None
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(served[url])
        return sync.sha256_multihash(dest)

    sync.download = fake_download
    current = f"{sync.PUBLIC}/trend/trend.parquet"
    archived = f"{sync.PUBLIC}/trend/versions/L.parquet"
    rebuilt = tmp / "rebuilt.parquet"
    rebuilt.write_bytes(b"rebuilt")

    # 1. archive_current
    served = {current: published}
    sync.same_rows = lambda a, b: False
    out = sync.archive_current("trend", "L", tmp / "stage", rebuilt)
    check(out == tmp / "stage" / "trend" / "versions" / "L.parquet" and
          out.read_bytes() == published, "a matching published file is staged as a version")

    served = {current: b"rebuilt", archived: published}
    sync.same_rows = lambda a, b: True
    out = sync.archive_current("trend", "L", tmp / "stage2", rebuilt)
    check(out.read_bytes() == published, "a resumed run accepts the archive it uploaded")

    served = {current: b"rebuilt", archived: b"something else"}
    raises(lambda: sync.archive_current("trend", "L", tmp / "stage3", rebuilt),
           "a resumed run with a wrong archive stops")
    served = {current: b"unknown bytes"}
    sync.same_rows = lambda a, b: False
    raises(lambda: sync.archive_current("trend", "L", tmp / "stage4", rebuilt),
           "unknown bytes in the bucket stop the sync")
    served = {}
    raises(lambda: sync.archive_current("trend", "L", tmp / "stage5", rebuilt),
           "a missing published file stops the sync")

    # 2. rollback in main()
    before = {p: p.read_bytes() for p in sync.generated_files()}
    before.update({p: p.read_bytes() for p in (sync.REPORT, sync.UPSTREAM)})
    state = json.loads(sync.UPSTREAM.read_text())
    moved = json.loads(json.dumps(state))
    moved["resources"]["trend_csv"]["last_modified"] = "2030-01-01T00:00:00"
    moved.pop("synced"), moved.pop("checked"), moved.pop("data_synced")
    sync.probe = lambda: json.loads(json.dumps(moved))

    def failing_rebuild(*_a, **_k):
        sync.REPORT.write_text("{}")
        sync.UPSTREAM.write_text("{}")
        (cat / "README.md").write_text("half written")
        (cat / "trend" / "collection.json").unlink()
        raise RuntimeError("upload failed")

    sync.rebuild = failing_rebuild
    argv = sys.argv
    sys.argv = ["sync.py", "--work", str(tmp / "work")]
    try:
        sync.main()
        check(False, "a failing rebuild raises")
    except RuntimeError:
        pass
    finally:
        sys.argv = argv
    after = {p: p.read_bytes() if p.exists() else None for p in before}
    check(after == before, "a failed rebuild restores the generated files, report and state")

    # 3. version assets in make_catalog
    rep = json.loads(sync.REPORT.read_text())
    up = json.loads(sync.UPSTREAM.read_text())
    one, two = tmp / "one.parquet", tmp / "two.parquet"
    one.write_bytes(b"one")
    two.write_bytes(b"two")
    c = mc.build_collection("trend", rep, up, None, {"trend": ("L", one)}, None)
    check(c["assets"].get("version-L", {}).get("href") == "./versions/L.parquet",
          "an archived version becomes a version-* asset")
    c = mc.build_collection("trend", rep, up, None, {}, None)
    check("version-L" in c["assets"], "version-* assets survive regeneration")
    c = mc.build_collection("trend", rep, up, None, {"trend": ("L", one)}, None)
    check("version-L" in c["assets"], "the same archive again is accepted")
    raises(lambda: mc.build_collection("trend", rep, up, None, {"trend": ("L", two)}, None),
           "an archive label never records a different file")
    newer = dict(rep, _latest_year=mc.wri.EDITION + 1)
    raises(lambda: mc.check_edition(newer), "a new edition stops the generator for review")
    later = json.loads(json.dumps(rep))
    for m in later["archive"]["readme"].values():
        m["methodology"] = "Revision 2027"
    check("Revision 2027" in mc.archive_methodology(later) and
          "Revision 2026" not in mc.archive_methodology(later),
          "the archive methodology statement follows the read-me")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

if failures:
    raise SystemExit(1)
print("sync archive tests passed")
