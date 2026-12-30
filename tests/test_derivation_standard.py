import json

import pytest

from stegverse.derivation import BuildError, extract_table
from stegverse.derivation.__main__ import main
from stegverse.derivation.conformance import CHECKS_OF_RECORD, run_check, specimen


def _as_test(check):
    return lambda: run_check(check)


# One test per named check, so each is reported under its own name.
for _check in CHECKS_OF_RECORD:
    globals()[f"test_{_check.__name__}"] = _as_test(_check)


def test_cli_exit_codes(tmp_path):
    build = str(specimen(tmp_path))
    assert main(["conformance"]) == 0
    assert main(["convert", build]) == 0
    assert main(["check", build]) == 0
    (tmp_path / "RECORD.json").write_text("{}", encoding="utf-8")
    assert main(["evaluate", build]) == 2


def test_declared_path_may_not_leave_the_build(tmp_path):
    specimen(tmp_path)
    declaration = json.loads((tmp_path / "derivation.json").read_text(encoding="utf-8"))
    declaration["sources"] = ["../outside.py"]
    (tmp_path / "derivation.json").write_text(json.dumps(declaration), encoding="utf-8")
    with pytest.raises(BuildError):
        extract_table(tmp_path)
