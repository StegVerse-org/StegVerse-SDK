"""SKAP Vault Demo Library exercise — run on production workflows.

The hands-on act, in the standing Demo Library form: stand up a
SPECIMEN vault, seal a specimen secret, request a warrant, take a
governed release, prove a forged warrant is refused, and replay the
vault chain to MATCH.

Exit code 0 only when every step passes. Standard library only.
Run:  python3 run_demo.py
"""

import sys

from specimen_skap_vault import SpecimenVault, WarrantError

SPECIMEN_SECRET = "specimen-secret-not-a-real-credential"
REF = "SKAP://specimen/demo-secret"
BINDING = {"service": "demo-library-exercise",
           "acts": ["release-for-demo"],
           "requesters": ["demo-student"]}


def main() -> int:
    steps = []

    vault = SpecimenVault()
    steps.append("vault stood up (specimen keys generated in memory)")

    vault.deposit(REF, SPECIMEN_SECRET, BINDING)
    steps.append("specimen secret sealed under its binding; "
                 "the vault holds ciphertext and a digest only")

    warrant = vault.request_warrant("demo-student", REF, "release-for-demo")
    steps.append("warrant requested and issued by the vault desk, "
                 "bound to the one ref and the one act")

    released = vault.release(warrant, REF)
    assert released == SPECIMEN_SECRET, "released value != deposited value"
    steps.append("governed release returned the specimen secret for "
                 "that call only; nothing was cached")

    forged = warrant[:-1] + ("0" if warrant[-1] != "0" else "1")
    try:
        vault.release(forged, REF)
        print("FAIL: forged warrant was accepted")
        return 1
    except WarrantError as e:
        assert e.failure["failure_code"] == "WARRANT_SIGNATURE"
        steps.append("forged warrant refused fail-closed "
                     "(WARRANT_SIGNATURE), and the refusal is receipted")

    try:
        vault.request_warrant("demo-student", REF, "release-for-anything")
        print("FAIL: out-of-scope warrant was issued")
        return 1
    except WarrantError as e:
        assert e.failure["failure_code"] == "WARRANT_SCOPE"
        steps.append("out-of-scope warrant request refused (WARRANT_SCOPE)")

    result = vault.replay()
    assert result["verdict"] == "MATCH", result
    steps.append(f"vault chain replays to MATCH "
                 f"({result['entries']} entries, terminal "
                 f"{result['terminal'][:12]}...)")

    for i, s in enumerate(steps, start=1):
        print(f"step {i}: {s}")
    stegs = len(vault.chain)
    print(f"DEMO PASS ({stegs} Stegs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
