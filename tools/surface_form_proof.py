#!/usr/bin/env python3
"""Grade a declared source snapshot, not an independently observed deployment.

The positive proof currently covers only the pinned single-file WSGI implementation
and its pinned derivation. Other code, deployment kinds, record layouts, and
answer classes fail closed. Paths are repository-relative; only pinned Python
files are executed, in isolated mode. Run only on trusted repository checkouts.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GROUP = "surface-form-proof.validate"
SURFACE_SHA256 = "a631e1a345c3de1245291a649bdf180de2abdeaee633cf7e1d68d066ca70f0d6"
DERIVATION_SHA256 = "4c0294c7b0717c84cd09e17198a661dee94bd17d39a2936d5db5cabab2c3e675"


def local_file(ref):
    if not isinstance(ref, str) or not ref or Path(ref).is_absolute():
        return None
    path = (ROOT / ref).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        return None
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path else None


def evidence(ref, line, detail):
    return {"file": ref, "line": line, "detail": detail}


def execute(path):
    result = subprocess.run(
        [sys.executable, "-I", str(path)], cwd=ROOT, capture_output=True,
        text=True, timeout=10, check=True,
    )
    return json.loads(result.stdout)


def grade(descriptor, descriptor_ref):
    deployment = descriptor.get("deployment")
    deployment = deployment if isinstance(deployment, dict) else {}
    code_ref = deployment.get("code")
    code = local_file(code_ref)
    refs = descriptor.get("record_basis")
    refs = refs if isinstance(refs, list) else []
    classes = descriptor.get("answer_classes")
    classes = classes if isinstance(classes, list) else []
    record = local_file(refs[0]) if len(refs) == 1 else None
    approved = (set(deployment) == {"kind", "code"}
                and deployment.get("kind") == "python-wsgi-file"
                and digest(code) == SURFACE_SHA256)
    record_ok = False
    if record and code and record == code.with_name("record.json"):
        try:
            data = json.loads(record.read_text(encoding="utf-8"))
            record_ok = (
                isinstance(data, dict) and data.get("schema") == "surface-form-record/v1"
                and isinstance(data.get("events"), list)
                and all(isinstance(event, dict) and type(event.get("delta")) is int
                        for event in data["events"])
            )
        except (ValueError, OSError):
            pass

    elements = {}
    common = [evidence(descriptor_ref, 1, "Declared deployment and record basis.")]
    if approved and record_ok:
        elements["F1"] = {"verdict": "PASS", "evidence": [
            evidence(code_ref, 11, "Each access reads the published record and folds its events."),
            evidence(refs[0], 1, "Record export used by the surface."),
        ]}
        elements["F2"] = {"verdict": "PASS", "evidence": [
            evidence(code_ref, 7, "Pinned complete surface runs at access; it has no timer or watcher."),
        ]}
        elements["F4"] = {"verdict": "PASS", "evidence": [
            evidence(code_ref, 8, "POST input is accepted without an input gate."),
        ]}
    else:
        detail = "Deployment or record is outside the verified proof profile; conformance is not established."
        for element in ("F1", "F2", "F4"):
            elements[element] = {"verdict": "FAIL", "evidence": common + [
                evidence(code_ref, 1, detail),
            ]}
        if code:
            lines = code.read_text(encoding="utf-8", errors="replace").splitlines()
            for number, line in enumerate(lines, 1):
                if "state =" in line:
                    elements["F1"]["evidence"].append(evidence(code_ref, number, line.strip()))
                if "time.sleep(" in line:
                    elements["F2"]["evidence"].append(evidence(code_ref, number, line.strip()))

    comparisons = []
    f3_evidence = []
    f3_ok = approved and record_ok and len(classes) == 1
    if len(classes) != 1:
        f3_evidence.append(evidence(descriptor_ref, 1, "The proof profile requires exactly one balance answer class."))
    if code and not approved:
        for number, line in enumerate(code.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if "json.dumps(state)" in line:
                f3_evidence.append(evidence(code_ref, number, line.strip()))
    for entry in classes:
        if not isinstance(entry, dict):
            f3_ok = False
            f3_evidence.append(evidence(descriptor_ref, 1, "Invalid answer class declaration."))
            continue
        name, derivation_ref = entry.get("name"), entry.get("derivation")
        derivation = local_file(derivation_ref)
        if (name != "balance" or not derivation or digest(derivation) != DERIVATION_SHA256
                or not code or derivation.parent != code.parent):
            f3_ok = False
            f3_evidence.append(evidence(
                descriptor_ref, 1, f"Answer class {name!r} lacks a verified executable derivation."
            ))
            continue
        if not approved or not record_ok:
            f3_ok = False
            f3_evidence.append(evidence(descriptor_ref, 1, f"Cannot verify served answer for {name!r}."))
            continue
        try:
            served, recomputed = execute(code), execute(derivation)
            match = (
                isinstance(served, dict) and isinstance(recomputed, dict)
                and set(served) == {name} and set(recomputed) == {name}
                and type(served[name]) is int and type(recomputed[name]) is int
                and served[name] == recomputed[name]
            )
            comparisons.append({
                "answer_class": name, "served": served, "recomputed": recomputed,
                "result": "MATCH" if match else "MISMATCH",
            })
            f3_ok = f3_ok and match
            f3_evidence.extend([
                evidence(code_ref, 20, "Executed the surface's WSGI access path."),
                evidence(derivation_ref, 7, "Executed the independent record derivation."),
            ])
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            f3_ok = False
            f3_evidence.append(evidence(derivation_ref, 1, f"Derivation or surface execution failed: {exc}"))
    elements["F3"] = {"verdict": "PASS" if f3_ok else "FAIL",
                      "evidence": f3_evidence, "comparisons": comparisons}
    elements = {key: elements[key] for key in ("F1", "F2", "F3", "F4")}
    valid_name = isinstance(descriptor.get("surface"), str) and bool(descriptor["surface"].strip())
    if not valid_name:
        elements["F1"]["verdict"] = "FAIL"
        elements["F1"]["evidence"].append(evidence(descriptor_ref, 1, "Surface name is missing."))
    return {
        "schema": "surface-form-determination/v1",
        "surface": descriptor.get("surface"),
        "descriptor": descriptor_ref,
        "record_basis": refs,
        "checker_group": GROUP,
        "scope": "Declared source snapshot and record; not an observation of a live deployment.",
        "elements": elements,
        "determination": "CONFORMANT" if all(
            item["verdict"] == "PASS" for item in elements.values()
        ) else "NON_CONFORMANT",
    }


def markdown(report):
    lines = [
        f"# Surface determination: {report['surface']}", "",
        f"**{report['determination']}** — `{report['checker_group']}`", "",
        report["scope"], "", f"Descriptor: `{report['descriptor']}`",
        "Record basis: " + ", ".join(f"`{ref}`" for ref in report["record_basis"]), "",
    ]
    for name, result in report["elements"].items():
        lines += [f"## {name}: {result['verdict']}", ""]
        for item in result["evidence"]:
            lines.append(f"- `{item['file']}:{item['line']}` — {item['detail']}")
        for comparison in result.get("comparisons", []):
            lines.append(
                f"- `{comparison['answer_class']}`: {comparison['result']}; "
                f"served `{json.dumps(comparison['served'], sort_keys=True)}`, "
                f"recomputed `{json.dumps(comparison['recomputed'], sort_keys=True)}`."
            )
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("descriptor", help="Repository-relative surface descriptor")
    parser.add_argument("--output", required=True, help="Determination basename under determinations/")
    parser.add_argument("--check", action="store_true", help="Verify existing determinations without writing")
    parser.add_argument("--expect", choices=("CONFORMANT", "NON_CONFORMANT"), default="CONFORMANT",
                        help="Expected grade (default: CONFORMANT)")
    args = parser.parse_args()
    if Path(args.output).name != args.output or args.output in ("", ".", ".."):
        parser.error("--output must be a basename")
    path = local_file(args.descriptor)
    if not path:
        parser.error("descriptor must be an existing repository file")
    descriptor = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(descriptor, dict):
        parser.error("descriptor must be a JSON object")
    report = grade(descriptor, args.descriptor)
    outputs = {
        ROOT / "determinations" / (args.output + ".json"): json.dumps(report, indent=2) + "\n",
        ROOT / "determinations" / (args.output + ".md"): markdown(report),
    }
    deployment = descriptor.get("deployment")
    protected_refs = [args.descriptor, deployment.get("code") if isinstance(deployment, dict) else None]
    refs = descriptor.get("record_basis")
    protected_refs.extend(refs if isinstance(refs, list) else [])
    classes = descriptor.get("answer_classes")
    for entry in classes if isinstance(classes, list) else []:
        if isinstance(entry, dict):
            protected_refs.append(entry.get("derivation"))
    protected = {(ROOT / ref).resolve() for ref in protected_refs if isinstance(ref, str) and ref}
    for output in outputs:
        if output.is_symlink() or output.parent.resolve() != ROOT / "determinations" or output.resolve() in protected:
            parser.error("determination output must not use a symlink or overwrite a surface input")
    for output, content in outputs.items():
        if args.check:
            if not output.is_file() or output.read_text(encoding="utf-8") != content:
                print(f"Determination missing or stale: {output}", file=sys.stderr)
                return 1
        else:
            output.parent.mkdir(exist_ok=True)
            output.write_text(content, encoding="utf-8")
    print(f"{report['surface']}: {report['determination']}")
    return 0 if report["determination"] == args.expect else 1


if __name__ == "__main__":
    raise SystemExit(main())
