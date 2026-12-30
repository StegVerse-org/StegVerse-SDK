"""``python -m stegverse.derivation <command> [BUILD_DIR]``.

Exit 0 on success, 1 when unmet or incomplete, 2 on a hard stop.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .conformance import run_conformance
from .metrics import evaluate
from .render import ConversionRefused, check_completeness, convert
from .table import BuildError, DigestMismatch, inside, load_build, write_table


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m stegverse.derivation")
    parser.add_argument("command", choices=("extract", "evaluate", "convert", "check", "conformance"))
    parser.add_argument("build_dir", nargs="?", type=Path)
    args = parser.parse_args(argv)
    if args.command == "conformance":
        results = run_conformance()
        for name, result, detail in results:
            print(f"{result} {name}" + (f": {detail}" if detail else ""))
        return 0 if all(result == "PASS" for _, result, _ in results) else 1
    if args.build_dir is None:
        parser.error("BUILD_DIR is required")
    try:
        if args.command == "extract":
            print(write_table(args.build_dir))
            return 0
        if args.command == "evaluate":
            report = evaluate(args.build_dir)
            print(json.dumps(report, indent=2))
            return 0 if report["verdict"] == "SATISFIED" else 1
        if args.command == "convert":
            print(json.dumps(convert(args.build_dir), indent=2))
            return 0
        name = f"{load_build(args.build_dir)['build_id']}.diathesis.md"
        rendering = inside(args.build_dir, name).read_text(encoding="utf-8")
        account = check_completeness(args.build_dir, rendering)
        print(json.dumps(account, indent=2))
        return 0 if account["complete"] else 1
    except ConversionRefused as exc:
        print(json.dumps({"refused": exc.unmet, "metrics": exc.report}, indent=2))
        return 1
    except (BuildError, DigestMismatch, OSError) as exc:
        print(f"HARD_STOP {type(exc).__name__}: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
