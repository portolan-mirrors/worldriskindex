#!/usr/bin/env python3
"""Offline checks of tools/sync.py's change detection and state file.

No network: the probe itself runs in the scheduled workflow.

    python3 tests/test_sync.py
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import wri  # noqa: E402
import sync  # noqa: E402

state = json.loads((ROOT / "tools" / "upstream.json").read_text())
failures = []


def check(cond: bool, msg: str) -> None:
    print(("ok    " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)


for key in ("package", "resources", "other_resources", "synced", "checked", "data_synced"):
    check(key in state, f"upstream.json has {key}")
check(state["package"]["name"] == wri.HDX_ID, "upstream.json tracks the WorldRiskIndex record")
check(set(state["resources"]) == set(wri.RESOURCES), "upstream.json tracks every resource")

check(sync.compare(state, copy.deepcopy(state)) == (False, []), "an identical probe is no change")
for field, value in (("last_modified", "2030-01-01T00:00:00"), ("size", 1),
                     ("url", "https://example.org/x.csv"), ("id", "other")):
    for key in ("trend_csv", "legacy"):
        new = copy.deepcopy(state)
        new["resources"][key][field] = value
        check(sync.compare(state, new) == (True, []), f"a new {field} of {key} is a change")

new = copy.deepcopy(state)
new["package"]["metadata_modified"] = "2030-01-01T00:00:00"
check(sync.compare(state, new) == (False, []), "a record edit alone is no data change")

new = copy.deepcopy(state)
new["other_resources"] = ["WorldRiskIndex 2027 Special Analysis"]
check(sync.compare(state, new) == (False, ["WorldRiskIndex 2027 Special Analysis"]),
      "a new resource is reported, not ingested")
check(sync.compare(new, new) == (False, []), "once recorded, it is no change")


def pkg(resources):
    return {"id": "x", "name": wri.HDX_ID, "metadata_modified": "m", "license_id": "cc-by",
            "resources": resources}


full = [{"name": n, "id": k, "url": f"https://h/{k}", "size": 1, "last_modified": "t"}
        for k, n in wri.RESOURCES.items()]
s = sync.state_from(pkg(full + [{"name": "Extra"}]))
check(s["other_resources"] == ["Extra"], "state_from lists unknown resources")
try:
    sync.state_from(pkg(full[1:]))
    check(False, "a missing tracked resource stops the probe")
except SystemExit:
    check(True, "a missing tracked resource stops the probe")
try:
    sync.state_from(pkg(full + full[:1]))
    check(False, "a duplicated tracked resource stops the probe")
except SystemExit:
    check(True, "a duplicated tracked resource stops the probe")

check(sync.version_label("2026-12-24T21:57:00Z") == "2026-12-24T215700Z",
      "archive labels keep the time of day")

if failures:
    raise SystemExit(1)
