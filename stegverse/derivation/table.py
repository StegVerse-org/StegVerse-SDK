"""Transition-table extraction from a build's source and named checks.

A build is a directory holding ``derivation.json``::

    {"build_id": "...", "sources": ["x.py"], "check_sources": ["validate.py"],
     "carriers": ["..."], "negative_controls": ["check_..."], "record": "RECORD.json"}

Extraction is static (the source is parsed, never executed). A transition is a
write to a name, attribute or key ending in state/status/disposition/standing
inside a function; its predicates are the conditions on the path to the write.
A write whose destination is not a literal is named with its gap, not dropped.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

DECLARATION = "derivation.json"
SCHEMA = "stegverse.derivation.transition-table/v1"

_STATE_NAME = re.compile(r"(state|status|disposition|standing)$", re.IGNORECASE)
_GRAMMAR_NAME = re.compile(r"(state|status|disposition|standing)(e?s)?$", re.IGNORECASE)
_BUILD_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")
_CHECK_NAME = re.compile(r"(check|test)_")
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_TERMINATORS = (ast.Return, ast.Raise, ast.Continue, ast.Break)


class BuildError(ValueError):
    """The build directory or its declaration cannot be read."""


class DigestMismatch(RuntimeError):
    """Hard stop: a recorded digest does not recompute."""


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def digest_of(value: object) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256_bytes(canonical.encode("utf-8"))


def inside(build_dir: Path, relative: str) -> Path:
    root = Path(build_dir).resolve()
    path = (root / relative).resolve()
    if root not in path.parents:
        raise BuildError(f"path leaves the build directory: {relative}")
    return path


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BuildError(f"cannot read {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise BuildError(f"{path.name} is not a JSON object")
    return value


def load_build(build_dir: Path) -> dict:
    build = read_json(Path(build_dir) / DECLARATION)
    if not _BUILD_ID.fullmatch(str(build.get("build_id", ""))):
        raise BuildError("build_id is missing or not filename-safe")
    for key in ("sources", "check_sources", "carriers", "negative_controls"):
        value = build.setdefault(key, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise BuildError(f"{key} must be a list of strings")
    if not build["sources"]:
        raise BuildError("sources is empty")
    build.setdefault("record", "RECORD.json")
    return build


def parse_source(build_dir: Path, relative: str) -> tuple[bytes, ast.Module]:
    try:
        data = inside(build_dir, relative).read_bytes()
        return data, ast.parse(data, filename=relative)
    except (OSError, SyntaxError, ValueError) as exc:
        raise BuildError(f"cannot parse {relative}: {exc}") from exc


def _key_of(node: ast.AST) -> str | None:
    """Name of a state-like reference: ``x``, ``a.x`` or ``a["x"]``."""
    if isinstance(node, ast.Name):
        key = node.id
    elif isinstance(node, ast.Attribute):
        key = node.attr
    elif isinstance(node, ast.Subscript):
        index = node.slice
        if type(index).__name__ == "Index":  # pragma: no cover - Python < 3.9 trees
            index = index.value
        key = index.value if isinstance(index, ast.Constant) else None
    else:
        key = None
    return key if isinstance(key, str) and _STATE_NAME.search(key) else None


class _Vocabulary:
    """Literal values the sources define: string constants and grammar sets."""

    def __init__(self, trees: list[tuple[str, ast.Module]]):
        self.constants: dict[str, str] = {}
        self.enums: dict[str, dict[str, str]] = {}
        self.grammar: list[dict] = []
        for _, tree in trees:
            for node in tree.body:
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and isinstance(node.value.value, str):
                            self.constants[target.id] = node.value.value
        for module, tree in trees:
            for node in tree.body:
                self._collect(module, node)

    def _collect(self, module: str, node: ast.stmt) -> None:
        if isinstance(node, ast.ClassDef) and _GRAMMAR_NAME.search(node.name):
            members = {}
            for item in node.body:
                if isinstance(item, ast.Assign) and isinstance(item.targets[0], ast.Name):
                    name = item.targets[0].id
                    members[name] = self.literal(item.value) or name
            if members:
                self.enums[node.name] = members
                values = sorted(set(members.values()))
                self.grammar.append({"module": module, "name": node.name, "values": values})
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name, value = node.targets[0].id, node.value
            if isinstance(value, ast.Call) and len(value.args) == 1:
                value = value.args[0]
            if _GRAMMAR_NAME.search(name) and isinstance(value, (ast.Tuple, ast.List, ast.Set)):
                values = [self.literal(item) for item in value.elts]
                if values and all(item is not None for item in values):
                    self.grammar.append({"module": module, "name": name, "values": sorted(set(values))})

    def literal(self, node: ast.AST) -> str | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            return self.constants.get(node.id)
        if isinstance(node, ast.Attribute):
            if node.attr == "value":
                return self.literal(node.value)
            if isinstance(node.value, ast.Name):
                return self.enums.get(node.value.id, {}).get(node.attr)
        return None


def _from_states(expr: ast.expr, negated: bool, aspect: str, words: _Vocabulary) -> list[str]:
    """States the aspect is known to hold when ``expr`` is true (or false)."""
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
        return _from_states(expr.operand, not negated, aspect, words)
    if isinstance(expr, ast.BoolOp):
        found = [_from_states(value, negated, aspect, words) for value in expr.values]
        if isinstance(expr.op, ast.Or if negated else ast.And):
            return next((states for states in found if states), [])
        # A disjunction bounds the state only when every branch does.
        return sorted({state for states in found for state in states}) if all(found) else []
    if not (isinstance(expr, ast.Compare) and len(expr.ops) == 1):
        return []
    left, op, right = expr.left, expr.ops[0], expr.comparators[0]
    if _key_of(left) != aspect or words.literal(left) is not None:
        left, right = right, left
    if _key_of(left) != aspect:
        return []
    if isinstance(op, (ast.NotEq, ast.IsNot) if negated else (ast.Eq, ast.Is)):
        value = words.literal(right)
        return [value] if value is not None else []
    if isinstance(op, ast.NotIn if negated else ast.In) and isinstance(right, (ast.Tuple, ast.List, ast.Set)):
        values = [words.literal(item) for item in right.elts]
        return values if all(item is not None for item in values) else []
    return []


class _Walker:
    """Collect the state writes of one function with their path conditions."""

    def __init__(self, words: _Vocabulary):
        self.words = words
        self.writes: list[tuple[str, ast.expr, list]] = []

    def block(self, statements: list, conditions: list) -> None:
        conditions = list(conditions)
        for node in statements:
            if isinstance(node, ast.If):
                self.block(node.body, conditions + [(node.test, False)])
                self.block(node.orelse, conditions + [(node.test, True)])
                body_ends = bool(node.body) and isinstance(node.body[-1], _TERMINATORS)
                else_ends = bool(node.orelse) and isinstance(node.orelse[-1], _TERMINATORS)
                if body_ends != else_ends:
                    conditions.append((node.test, body_ends))
            elif isinstance(node, ast.Assert):
                conditions.append((node.test, False))
            elif isinstance(node, ast.While):
                self.block(node.body, conditions + [(node.test, False)])
                self.block(node.orelse, conditions)
            elif isinstance(node, (ast.For, ast.AsyncFor)):
                self.block(node.body + node.orelse, conditions)
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                self.expressions(node, conditions)
                self.block(node.body, conditions)
            elif type(node).__name__.startswith("Try"):
                self.block(node.body, conditions)
                for handler in node.handlers:
                    self.block(handler.body, conditions)
                self.block(node.orelse + node.finalbody, conditions)
            elif type(node).__name__ == "Match":
                subject = ast.unparse(node.subject)
                for case in node.cases:
                    text = f"matches({subject}, {ast.unparse(case.pattern)!r})"
                    added = [(ast.parse(text, mode="eval").body, False)]
                    if case.guard is not None:
                        added.append((case.guard, False))
                    self.block(case.body, conditions + added)
            elif isinstance(node, _FUNCTIONS + (ast.ClassDef,)):
                self.block(node.body, conditions)
            else:
                if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for target in targets:
                        self.assign(target, node.value, conditions)
                elif isinstance(node, ast.AugAssign):
                    value = ast.BinOp(left=node.target, op=node.op, right=node.value)
                    self.write(_key_of(node.target), value, conditions)
                self.expressions(node, conditions)

    def expressions(self, statement: ast.stmt, conditions: list) -> None:
        roots = [item.context_expr for item in getattr(statement, "items", [])] or [statement]
        for root in roots:
            for node in ast.walk(root):
                if isinstance(node, ast.Dict):
                    for key, value in zip(node.keys, node.values):
                        if isinstance(key, ast.Constant) and isinstance(key.value, str):
                            if _STATE_NAME.search(key.value):
                                self.write(key.value, value, conditions)
                elif isinstance(node, ast.Call):
                    for keyword in node.keywords:
                        if keyword.arg and _STATE_NAME.search(keyword.arg):
                            self.write(keyword.arg, keyword.value, conditions)

    def assign(self, target: ast.expr, value: ast.expr, conditions: list) -> None:
        if not isinstance(target, (ast.Tuple, ast.List)):
            self.write(_key_of(target), value, conditions)
            return
        paired = isinstance(value, (ast.Tuple, ast.List)) and len(value.elts) == len(target.elts)
        for index, item in enumerate(target.elts):
            self.assign(item, value.elts[index] if paired else value, conditions)

    def write(self, aspect: str | None, value: ast.expr, conditions: list) -> None:
        if aspect is None or isinstance(value, (ast.Dict, ast.List, ast.Set, ast.Tuple)):
            return
        if isinstance(value, ast.IfExp):
            self.write(aspect, value.body, conditions + [(value.test, False)])
            self.write(aspect, value.orelse, conditions + [(value.test, True)])
        elif self.words.literal(value) is not None or _key_of(value) != aspect:
            # A non-literal read of the same aspect only copies the state.
            self.writes.append((aspect, value, conditions))


def functions_of(body: list, prefix: str = ""):
    """Yield ``(qualified name, node)`` for functions and methods."""
    for node in body:
        if isinstance(node, _FUNCTIONS):
            yield prefix + node.name, node
        elif isinstance(node, ast.ClassDef):
            yield from functions_of(node.body, f"{prefix}{node.name}.")


def _named_checks(trees: list[tuple[str, ast.Module]]) -> list[dict]:
    checks = []
    for module, tree in trees:
        for qualified, node in functions_of(tree.body):
            if not _CHECK_NAME.match(node.name):
                continue
            calls = set()
            for call in ast.walk(node):
                if isinstance(call, ast.Call):
                    func = call.func
                    calls.add(getattr(func, "id", getattr(func, "attr", None)))
            checks.append({"name": qualified, "module": module, "calls": sorted(calls - {None})})
    names = [check["name"] for check in checks]
    if len(names) != len(set(names)):
        raise BuildError("named checks are not uniquely named")
    return sorted(checks, key=lambda check: check["name"])


def extract_table(build_dir: Path) -> dict:
    """Derive the fingerprinted transition table of the build."""
    build = load_build(build_dir)
    sources, trees, check_trees = [], [], []
    for relative in build["sources"]:
        data, tree = parse_source(build_dir, relative)
        sources.append({"path": relative, "sha256": sha256_bytes(data), "role": "source"})
        trees.append((relative, tree))
    for relative in build["check_sources"]:
        data, tree = parse_source(build_dir, relative)
        sources.append({"path": relative, "sha256": sha256_bytes(data), "role": "checks"})
        check_trees.append((relative, tree))
    words = _Vocabulary(trees)
    checks = _named_checks(check_trees)

    transitions: dict[str, dict] = {}
    predicates: dict[str, str] = {}
    unresolved = []
    for module, tree in trees:
        for qualified, function in functions_of(tree.body):
            walker = _Walker(words)
            walker.block(function.body, [])
            called_as = function.name
            if called_as == "__init__" and "." in qualified:
                called_as = qualified.split(".")[-2]
            exercising = [check["name"] for check in checks if called_as in check["calls"]]
            for aspect, value, conditions in walker.writes:
                target = words.literal(value)
                if target is None:
                    gap = {"module": module, "block": qualified, "aspect": aspect,
                           "gap": f"destination is not a literal: {ast.unparse(value)}"}
                    if gap not in unresolved:
                        unresolved.append(gap)
                    continue
                origins, guards = ["*"], []
                for expr, negated in conditions:
                    found = _from_states(expr, negated, aspect, words)
                    if found:
                        origins = found
                        if isinstance(expr, ast.Compare):
                            continue
                    text = ast.unparse(expr)
                    text = f"not ({text})" if negated else text
                    identity = "P-" + digest_of([module, text])[7:19]
                    predicates[identity] = text
                    if identity not in guards:
                        guards.append(identity)
                for origin in origins:
                    row = {"module": module, "block": qualified, "aspect": aspect,
                           "from": origin, "to": target, "predicates": guards}
                    identity = "T-" + digest_of(row)[7:19]
                    row = {"id": identity, **row, "checks": exercising}
                    transitions[identity] = {**row, "row_digest": digest_of(row)}

    rows = list(transitions.values())
    used = {identity for row in rows for identity in row["predicates"]}
    states = {}
    for aspect in sorted({row["aspect"] for row in rows}):
        origins = {row["from"] for row in rows if row["aspect"] == aspect} - {"*"}
        targets = {row["to"] for row in rows if row["aspect"] == aspect}
        states[aspect] = {
            "states": sorted(origins | targets),
            "initial": sorted(origins - targets),
            "terminals": sorted(targets - origins),
        }
    table = {
        "schema": SCHEMA,
        "build_id": build["build_id"],
        "sources": sources,
        "states": states,
        "transitions": rows,
        "predicates": [{"id": key, "expression": predicates[key]} for key in sorted(used)],
        "disposition_grammar": words.grammar,
        "named_checks": checks,
        "unresolved": unresolved,
        "authority_effect": "NONE",
    }
    table["table_digest"] = digest_of(table)
    return table


def table_path(build_dir: Path, build_id: str) -> Path:
    return inside(build_dir, f"TRANSITION__TABLE__{build_id}.json")


def write_table(build_dir: Path) -> Path:
    table = extract_table(build_dir)
    path = table_path(build_dir, table["build_id"])
    path.write_text(json.dumps(table, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load_verified_table(build_dir: Path) -> dict:
    """Load the emitted table, hard-stopping on any digest mismatch."""
    path = table_path(build_dir, load_build(build_dir)["build_id"])
    table = read_json(path)
    recorded = table.get("table_digest")
    body = {key: value for key, value in table.items() if key != "table_digest"}
    if recorded != digest_of(body):
        raise DigestMismatch("table_digest does not recompute from the table body")
    for source in table.get("sources", []):
        actual = sha256_bytes(inside(build_dir, source["path"]).read_bytes())
        if actual != source["sha256"]:
            raise DigestMismatch(f"source digest mismatch: {source['path']}")
    if extract_table(build_dir)["table_digest"] != recorded:
        raise DigestMismatch("table does not equal the extraction from the source")
    return table
