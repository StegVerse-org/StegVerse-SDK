"""Specimen SKAP Vault — Demo Library exercise form.

A self-contained, specimen-only implementation of the SKAP Vault shape
taught by the StegLearn SKAP Vault lesson and filed as
StegVerse-org/StegVerse-SDK issue #617:

  custody by sealed deposit, release only under a governed warrant,
  material unsealed per call and never cached, every act receipted
  on a hash-linked chain that replays to MATCH.

SPECIMEN MATERIAL ONLY. Every key in this file is generated fresh at
runtime for the exercise. No production vault state, no real secret,
credential, warrant key, or door key appears here or may be added.

Standard library only. Python 3.10+.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time


def _canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class WarrantError(Exception):
    """Fail-closed refusal, in the six-field form."""

    def __init__(self, code, predicate, repair):
        super().__init__(code)
        self.failure = {
            "failure_code": code,
            "failed_predicate": predicate,
            "required_evidence_or_repair": repair,
            "retry_entrypoint": "request a fresh warrant from the vault desk",
            "owning_goal": "SKAP-VAULT-DEMO-LIBRARY-001",
            "next_attempt": "caller correction",
        }


class SpecimenVault:
    """One specimen vault: a sealed store plus its receipt chain."""

    def __init__(self, warrant_ttl_seconds: int = 120):
        # Specimen keys: generated per vault, never persisted, never real.
        self._master = secrets.token_bytes(32)
        self._desk_key = secrets.token_bytes(32)
        self._ttl = warrant_ttl_seconds
        self._sealed: dict[str, dict] = {}
        self._bindings: dict[str, dict] = {}
        self.chain: list[dict] = []
        self._append("GENESIS", {"form": "specimen-skap-vault/v1"})

    # -- receipt chain -------------------------------------------------
    def _append(self, kind: str, payload: dict) -> dict:
        prev = self.chain[-1]["hash"] if self.chain else "0" * 64
        entry = {"seq": len(self.chain) + 1, "prev": prev,
                 "kind": kind, "payload": payload}
        entry["hash"] = _sha(_canonical(
            {"seq": entry["seq"], "prev": prev, "kind": kind,
             "payload": payload}))
        self.chain.append(entry)
        return entry

    def replay(self) -> dict:
        prev = "0" * 64
        for i, e in enumerate(self.chain, start=1):
            if e["seq"] != i or e["prev"] != prev:
                return {"verdict": "MISMATCH", "at_seq": i}
            expect = _sha(_canonical(
                {"seq": e["seq"], "prev": e["prev"], "kind": e["kind"],
                 "payload": e["payload"]}))
            if expect != e["hash"]:
                return {"verdict": "MISMATCH", "at_seq": i}
            prev = e["hash"]
        return {"verdict": "MATCH", "entries": len(self.chain),
                "terminal": prev}

    # -- sealing ---------------------------------------------------------
    def _stream(self, nonce: bytes, n: int) -> bytes:
        out = b""
        counter = 0
        while len(out) < n:
            out += hmac.new(self._master, nonce + counter.to_bytes(4, "big"),
                            hashlib.sha256).digest()
            counter += 1
        return out[:n]

    def _seal(self, value: str) -> dict:
        data = value.encode("utf-8")
        nonce = secrets.token_bytes(16)
        ct = bytes(a ^ b for a, b in zip(data, self._stream(nonce, len(data))))
        return {"nonce": nonce.hex(), "ct": ct.hex(),
                "digest": _sha(data)}

    def _unseal(self, rec: dict) -> str:
        ct = bytes.fromhex(rec["ct"])
        nonce = bytes.fromhex(rec["nonce"])
        data = bytes(a ^ b for a, b in zip(ct, self._stream(nonce, len(ct))))
        if _sha(data) != rec["digest"]:
            raise WarrantError("SEAL_INTEGRITY",
                               "the sealed record recomputes to its digest",
                               "re-deposit the specimen secret")
        return data.decode("utf-8")

    # -- governed acts ---------------------------------------------------
    def deposit(self, ref: str, value: str, binding: dict) -> dict:
        """Seal a specimen secret under a named binding. Receipted."""
        if ref in self._sealed:
            raise WarrantError("REF_EXISTS",
                               "a deposit ref is used once",
                               "choose a fresh specimen ref")
        self._sealed[ref] = self._seal(value)
        self._bindings[ref] = dict(binding)
        return self._append("DEPOSIT", {
            "ref": ref, "digest": self._sealed[ref]["digest"],
            "binding": dict(binding)})

    def request_warrant(self, requester: str, ref: str, act: str) -> str:
        """The warrant-request API: the desk issues a signed, short-lived
        warrant bound to one ref and one act kind, for an enrolled-shape
        requester whose act the ref's binding governs. Receipted."""
        if ref not in self._sealed:
            raise WarrantError("UNKNOWN_REF",
                               "the warrant names a deposited ref",
                               "deposit the specimen secret first")
        binding = self._bindings[ref]
        if act not in binding.get("acts", []):
            raise WarrantError(
                "WARRANT_SCOPE",
                "the warrant's act kind is inside the binding's governed acts",
                "request a warrant for a governed act kind")
        if requester not in binding.get("requesters", []):
            raise WarrantError(
                "WARRANT_REQUESTER",
                "the warrant requester is named in the binding",
                "request under a requester the binding names")
        claims = {"iss": "specimen-vault-desk", "requester": requester,
                  "ref": ref, "act": act,
                  "exp": int(time.time()) + self._ttl,
                  "jti": secrets.token_hex(8)}
        body = _canonical(claims)
        sig = hmac.new(self._desk_key, body, hashlib.sha256).hexdigest()
        token = body.hex() + "." + sig
        self._append("WARRANT_ISSUED", {
            "ref": ref, "act": act, "requester": requester,
            "jti": claims["jti"]})
        return token

    def release(self, warrant_token: str, ref: str) -> str:
        """Governed release: verify the warrant, unseal for this call
        only, cache nothing. Receipted on success and on refusal."""
        try:
            body_hex, sig = warrant_token.split(".", 1)
            body = bytes.fromhex(body_hex)
            expect = hmac.new(self._desk_key, body,
                              hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expect, sig):
                raise WarrantError(
                    "WARRANT_SIGNATURE",
                    "the warrant signature verifies against the desk key",
                    "request a fresh warrant from the vault desk")
            claims = json.loads(body)
            if claims.get("iss") != "specimen-vault-desk":
                raise WarrantError("WARRANT_ISSUER",
                                   "the warrant issuer is the vault desk",
                                   "request the warrant from the vault desk")
            if int(time.time()) > int(claims["exp"]):
                raise WarrantError("WARRANT_EXPIRED",
                                   "the warrant is inside its validity window",
                                   "request a fresh warrant for the act")
            if claims.get("ref") != ref:
                raise WarrantError("WARRANT_BINDING",
                                   "the warrant is bound to the released ref",
                                   "request a warrant for this ref")
        except WarrantError as e:
            self._append("RELEASE_REFUSED",
                         {"ref": ref, "failure_code": e.failure["failure_code"]})
            raise
        except Exception:
            self._append("RELEASE_REFUSED",
                         {"ref": ref, "failure_code": "WARRANT_MALFORMED"})
            raise WarrantError("WARRANT_MALFORMED",
                               "the warrant is a signed two-part token",
                               "present the warrant the desk issued")
        value = self._unseal(self._sealed[ref])
        self._append("RELEASE", {"ref": ref, "act": claims["act"],
                                 "requester": claims["requester"],
                                 "jti": claims["jti"]})
        return value
