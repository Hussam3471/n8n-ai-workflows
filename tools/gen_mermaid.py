#!/usr/bin/env python3
"""Generate Mermaid flowcharts from n8n workflow JSON files.

The diagram is built from the workflow's ``connections`` map, so it always
reflects the real wiring of the exported workflow.

Usage:
    python tools/gen_mermaid.py workflows/<name>/workflow.json    # print diagram
    python tools/gen_mermaid.py --update                           # refresh all READMEs
    python tools/gen_mermaid.py --check                            # CI: fail if a README is stale

READMEs must contain the markers ``<!-- MERMAID:START -->`` and
``<!-- MERMAID:END -->``; everything between them is replaced.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- MERMAID:START -->", "<!-- MERMAID:END -->"

SKIP_TYPES = {"n8n-nodes-base.stickyNote"}
TRIGGER_HINTS = ("trigger", "formtrigger", "webhook")


def _label(text: str) -> str:
    """Escape a node name for use inside a quoted Mermaid label."""
    return text.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")


def _shape(node: dict, label: str) -> str:
    t = node["type"].lower()
    if any(h in t for h in TRIGGER_HINTS):
        return f'(["{label}"])'          # stadium = entry point
    if t.endswith(".if") or t.endswith(".switch"):
        return f'{{"{label}"}}'          # rhombus = decision
    if t.endswith(".splitinbatches"):
        return f'[["{label}"]]'          # subroutine = loop
    return f'["{label}"]'


def _edge_label(node: dict, output_index: int, output_count: int) -> str:
    t = node["type"].lower()
    if t.endswith(".if"):
        return "true" if output_index == 0 else "false"
    if t.endswith(".splitinbatches"):
        return "done" if output_index == 0 else "loop"
    if output_count < 2:
        return ""
    return f"out {output_index + 1}"


def build_mermaid(workflow: dict) -> str:
    nodes = [n for n in workflow["nodes"] if n["type"] not in SKIP_TYPES]
    ids = {n["name"]: f"n{i}" for i, n in enumerate(nodes)}
    by_name = {n["name"]: n for n in nodes}

    lines = ["flowchart LR"]
    for n in nodes:
        lines.append(f"    {ids[n['name']]}{_shape(n, _label(n['name']))}")

    for src, outputs in workflow.get("connections", {}).items():
        if src not in ids:
            continue
        main = outputs.get("main", [])
        for idx, targets in enumerate(main):
            for tgt in targets or []:
                if tgt["node"] not in ids:
                    continue
                lbl = _edge_label(by_name[src], idx, len(main))
                arrow = f"-->|{lbl}|" if lbl else "-->"
                lines.append(f"    {ids[src]} {arrow} {ids[tgt['node']]}")
    return "\n".join(lines)


def render_block(workflow: dict) -> str:
    return f"{START}\n```mermaid\n{build_mermaid(workflow)}\n```\n{END}"


def process_readme(wf_path: Path, check: bool) -> bool:
    readme = wf_path.parent / "README.md"
    if not readme.exists():
        print(f"[skip] {readme} not found")
        return True
    text = readme.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"[skip] {readme} has no MERMAID markers")
        return True
    workflow = json.loads(wf_path.read_text(encoding="utf-8"))
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    new_text = head + render_block(workflow) + tail
    if new_text == text:
        print(f"[ok]    {readme.relative_to(ROOT)}")
        return True
    if check:
        print(f"[stale] {readme.relative_to(ROOT)} - run: python tools/gen_mermaid.py --update")
        return False
    readme.write_text(new_text, encoding="utf-8", newline="\n")
    print(f"[write] {readme.relative_to(ROOT)}")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workflow", nargs="?", help="path to a workflow.json to print")
    ap.add_argument("--update", action="store_true", help="rewrite diagrams in every workflow README")
    ap.add_argument("--check", action="store_true", help="exit 1 if any README diagram is out of date")
    args = ap.parse_args()

    if args.workflow and not (args.update or args.check):
        wf = json.loads(Path(args.workflow).read_text(encoding="utf-8"))
        print(build_mermaid(wf))
        return 0

    ok = True
    for wf_path in sorted((ROOT / "workflows").glob("*/workflow.json")):
        ok &= process_readme(wf_path, check=args.check)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
