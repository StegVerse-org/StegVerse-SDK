"""Diathesis renderer, completeness checker and receipted pair.

The rendering follows the Diathesis spec form: one section per aspect, one row
per transition with block, element, guard, receipt and row digest.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

from .metrics import evaluate
from .table import (
    extract_table,
    inside,
    load_build,
    load_verified_table,
    parse_source,
    sha256_bytes,
)


class ConversionRefused(RuntimeError):
    """The source does not convert; ``unmet`` names why."""

    def __init__(self, unmet: list[str], report: dict):
        super().__init__("conversion refused; unmet: " + ", ".join(unmet))
        self.unmet = unmet
        self.report = report


def _line(*cells: object) -> str:
    escaped = (str(cell).replace("\\", "\\\\").replace("|", "\\|") for cell in cells)
    return "| " + " | ".join(" ".join(cell.splitlines()) for cell in escaped) + " |"


def _transition_line(row: dict) -> str:
    return _line(row["from"], row["block"], row["aspect"], row["to"],
                 " AND ".join(row["predicates"]) or "none",
                 f"record entry {row['id']}", f"`{row['row_digest']}`")


def _predicate_line(item: dict) -> str:
    return _line(item["id"], item["expression"])


def _grammar_line(item: dict) -> str:
    return _line(item["module"], item["name"], ", ".join(item["values"]))


def _check_line(item: dict) -> str:
    return _line(item["name"], item["module"])


def _elements(build_dir: Path, table: dict):
    """Inventory every source element as ``(element, status, gap)``."""
    grammar = {(item["module"], item["name"]) for item in table["disposition_grammar"]}
    blocks = {(row["module"], row["block"]) for row in table["transitions"]}
    gaps: dict[tuple[str, str], list[str]] = {}
    for item in table["unresolved"]:
        gaps.setdefault((item["module"], item["block"]), []).append(item["gap"])

    def walk(module: str, body: list, prefix: str, seen: set):
        for node in body:
            name = getattr(node, "name", None)
            if name is None and isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                if (module, node.targets[0].id) in grammar and not prefix:
                    name = node.targets[0].id
            label = prefix + name if name else f"{prefix}L{node.lineno}:{type(node).__name__}"
            element = f"{module}::{label}"
            if element in seen:
                element += f"@L{node.lineno}"
            seen.add(element)
            key = (module, label)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if key in blocks and key not in gaps:
                    yield element, "RENDERED", ""
                elif key in gaps:
                    yield element, "PARTIAL" if key in blocks else "UNRENDERED", "; ".join(gaps[key])
                else:
                    yield element, "UNRENDERED", "no literal state transition in this function"
            elif isinstance(node, ast.ClassDef):
                members = node.body
                if (module, name) in grammar and not prefix:
                    yield element, "RENDERED", ""
                    members = [item for item in members if hasattr(item, "name")]
                else:
                    yield element, "UNRENDERED", "class declaration has no transition form; members are listed separately"
                yield from walk(module, members, label + ".", seen)
            elif name and (module, name) in grammar and not prefix:
                yield element, "RENDERED", ""
            else:
                kind = type(node).__name__
                yield element, "UNRENDERED", f"no transitions are extracted from this {kind} statement"

    seen: set = set()
    for source in table["sources"]:
        if source["role"] == "source":
            _, tree = parse_source(build_dir, source["path"])
            yield from walk(source["path"], tree.body, "", seen)


def render(build_dir: Path) -> str:
    """Generate the Diathesis form from the source and its verified table."""
    table = load_verified_table(build_dir)
    out = [
        f"# {table['build_id']} — Diathesis spec",
        "",
        f"- Entry: {table['build_id']}",
        "- Language: Diathesis",
        "- Conversion form: STEGOS-LANGUAGE-CONVERSION-001",
        f"- Source table: TRANSITION__TABLE__{table['build_id']}.json",
        "- Generated mechanically from the source and its transition table; no hand-authored content.",
        "",
        "## Table digest",
        "",
        f"- Recorded table_digest: `{table['table_digest']}`",
        f"- Recomputed: `{table['table_digest']}`",
        "- Standing: EQUAL",
        "",
        "## Aspects",
    ]
    for aspect, states in table["states"].items():
        out += [
            "",
            f"### {aspect}",
            "",
            f"- Initial: {', '.join(f'`{item}`' for item in states['initial']) or 'none'}",
            f"- Terminals: {', '.join(f'`{item}`' for item in states['terminals']) or 'none'}",
            "",
            "| From | Block | Element | To | Guard | Receipt | row_digest |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        out += [_transition_line(row) for row in table["transitions"] if row["aspect"] == aspect]
    out += ["", "## Predicates", "", "| Predicate | Expression |", "| --- | --- |"]
    out += [_predicate_line(item) for item in table["predicates"]]
    out += ["", "## Disposition grammar", "", "| Module | Name | Values |", "| --- | --- | --- |"]
    out += [_grammar_line(item) for item in table["disposition_grammar"]]
    out += ["", "## Named checks", "", "| Check | Module |", "| --- | --- |"]
    out += [_check_line(item) for item in table["named_checks"]]
    out += ["", "## Source elements", "", "| Element | Standing | Gap |", "| --- | --- | --- |"]
    out += [_line(*item) for item in _elements(build_dir, table)]
    out += ["", "Authority NONE.", ""]
    return "\n".join(out)


def check_completeness(build_dir: Path, rendering: str) -> dict:
    """Account for the whole source against a rendering, naming what is missing.

    The expectation is derived afresh from the source, not from a stored table.
    """
    table = extract_table(build_dir)
    present = set(rendering.split("\n"))
    expected = [(f"transition {row['id']}", _transition_line(row)) for row in table["transitions"]]
    expected += [(f"predicate {item['id']}", _predicate_line(item)) for item in table["predicates"]]
    expected += [(f"grammar {item['name']}", _grammar_line(item)) for item in table["disposition_grammar"]]
    expected += [(f"check {item['name']}", _check_line(item)) for item in table["named_checks"]]
    elements = list(_elements(build_dir, table))
    expected += [(f"element {item[0]}", _line(*item)) for item in elements]
    missing = [name for name, line in expected if line not in present]
    return {
        "complete": not missing,
        "elements": len(elements),
        "missing": missing,
        "unrendered": [
            {"element": element, "standing": standing, "gap": gap}
            for element, standing, gap in elements if standing != "RENDERED"
        ],
    }


def convert(build_dir: Path) -> dict:
    """Gate on the metrics, then write the rendering and its receipted pair."""
    build = load_build(build_dir)
    report = evaluate(build_dir)
    if report["unmet_metrics"]:
        raise ConversionRefused(report["unmet_metrics"], report)
    rendering = render(build_dir)
    account = check_completeness(build_dir, rendering)
    if not account["complete"]:
        raise ConversionRefused(account["missing"], report)
    table = load_verified_table(build_dir)
    name = f"{build['build_id']}.diathesis.md"
    inside(build_dir, name).write_bytes(rendering.encode("utf-8"))

    def fingerprint(relative: str) -> dict:
        return {"path": relative, "sha256": sha256_bytes(inside(build_dir, relative).read_bytes())}

    pair = {
        "schema": "stegverse.derivation.receipted-pair/v1",
        "build_id": build["build_id"],
        "source": table["sources"],
        "transition_table": {
            **fingerprint(f"TRANSITION__TABLE__{build['build_id']}.json"),
            "table_digest": table["table_digest"],
        },
        "rendering": fingerprint(name),
        "record": fingerprint(build["record"]),
        "metrics": report,
        "completeness": account,
        "authority_effect": "NONE",
    }
    inside(build_dir, f"PAIR__{build['build_id']}.json").write_text(
        json.dumps(pair, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return pair
