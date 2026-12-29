#!/usr/bin/env python3
"""Validate every n8n workflow export in ``workflows/``.

Checks performed (all must pass for CI to be green):
  * the file is valid JSON with ``name``, ``nodes`` and ``connections``;
  * node names are unique and every connection points at an existing node;
  * every ``$('Node Name')`` / ``$node["Node Name"]`` expression refers to an existing node;
  * no instance-specific data is left behind (``pinData``, ``staticData``, ``meta.instanceId``,
    top-level ``id`` / ``versionId``);
  * credential references only use the ``YOUR_CREDENTIAL_ID`` placeholder;
  * no obvious secrets (Google API keys, ElevenLabs keys, Telegram bot tokens, private IPs).

Usage:  python tools/validate_workflows.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REF_PATTERNS = [
    re.compile(r"\$\('((?:[^'\\]|\\.)+)'\)"),
    re.compile(r'\$\("((?:[^"\\]|\\.)+)"\)'),
    re.compile(r"\$node\[\s*['\"]((?:[^'\"\\]|\\.)+)['\"]\s*\]"),
]
SECRET_PATTERNS = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "ElevenLabs key": re.compile(r"sk_[0-9a-f]{40,}"),
    "Telegram bot token": re.compile(r"\b\d{8,10}:[A-Za-z0-9_\-]{35}\b"),
    "Private IP": re.compile(r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"),
    "Windows user path": re.compile(r"[A-Za-z]:\\\\Users\\\\", re.I),
}


def iter_strings(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from iter_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from iter_strings(v)
    elif isinstance(obj, str):
        yield obj


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    raw = path.read_text(encoding="utf-8")
    try:
        wf = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [f"invalid JSON: {exc}"]

    for key in ("name", "nodes", "connections"):
        if key not in wf:
            errors.append(f"missing top-level key '{key}'")
    if errors:
        return errors

    for key in ("pinData", "staticData", "id", "versionId"):
        if wf.get(key):
            errors.append(f"instance-specific key '{key}' must be removed")
    if isinstance(wf.get("meta"), dict) and "instanceId" in wf["meta"]:
        errors.append("meta.instanceId must be removed")

    names = [n["name"] for n in wf["nodes"]]
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        errors.append(f"duplicate node names: {sorted(dupes)}")
    name_set = set(names)

    for src, outputs in wf["connections"].items():
        if src not in name_set:
            errors.append(f"connection source '{src}' is not a node")
        for branch in outputs.get("main", []):
            for tgt in branch or []:
                if tgt["node"] not in name_set:
                    errors.append(f"connection '{src}' -> '{tgt['node']}' targets a missing node")

    for node in wf["nodes"]:
        for cred_type, cred in (node.get("credentials") or {}).items():
            if cred.get("id") != "YOUR_CREDENTIAL_ID":
                errors.append(f"node '{node['name']}' credential '{cred_type}' has a real id")

    for s in iter_strings(wf["nodes"]):
        for pat in REF_PATTERNS:
            for ref in pat.findall(s):
                ref = ref.replace("\\'", "'").replace('\\"', '"')
                if ref not in name_set:
                    errors.append(f"expression references missing node '{ref}'")

    for label, pat in SECRET_PATTERNS.items():
        if pat.search(raw):
            errors.append(f"possible secret found: {label}")

    return sorted(set(errors))


def main() -> int:
    files = sorted((ROOT / "workflows").glob("*/workflow.json"))
    if not files:
        print("no workflow files found")
        return 1
    failed = False
    for f in files:
        errs = validate(f)
        wf = json.loads(f.read_text(encoding="utf-8")) if not errs or "invalid JSON" not in errs[0] else None
        count = len(wf["nodes"]) if wf else "?"
        status = "FAIL" if errs else "ok"
        print(f"[{status:4}] {f.relative_to(ROOT)}  ({count} nodes)")
        for e in errs:
            print(f"        - {e}")
        failed |= bool(errs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
