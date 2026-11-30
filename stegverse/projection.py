#!/usr/bin/env python3
"""projection - the KV's projections of itself, and their variations.

A KnowledgeVault's record is the owner's. What the world sees of it is
a projection: content derived from the KV's receipt pairs by a named
rule, standing only while it replays to the record's state. A
projection is never the record. It carries its derivation with it -
the rule, the rule's hash, and the chain anchor it derives from - so
anyone holding it can recompute what it stands on.

A rule selects which of the KV's acts project (by kind, by id, or
both) and names the projection's scope:

  public       anyone may read it. The KV's public face.
  private      the owner alone. Another reader is refused, and the
               refusal is receipted in the KV at zero.
  scoped       one named holder, for the scope the rule states. The
               holder's access is receipted in the KV at zero: the
               record shows who saw what, and when.
  compensable  the content is released only against a payment pair
               standing in the KV - an act of the rule's price, bound
               to the rule's hash. No pair, no release; the refusal is
               receipted at zero. Release binds to the payment
               transition, never to a promise (the delivery-payment
               principle, applied to a view).

Issuing a projection is itself a transition: a projection_issued pair
is ledgered in the KV naming the rule hash, the anchor, and the
content hash. A projection therefore stands in the record it derives
from, and its variations are enumerable from that record.

Standing: a projection stands while recomputing its derivation from
the chain prefix at its anchor reproduces its content hash exactly.
It is FRESH while its anchor is the chain's head, and STALE - still
standing, for its named state - once the chain advances past it. A
projection whose content does not recompute from its own anchor is
BROKEN: it does not stand at all. Refresh is a new derivation at the
new head, never an edit of the old projection.
"""
import hashlib
import json
import os

SCOPES = ("public", "private", "scoped", "compensable")


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def _hash(obj):
    return hashlib.sha256(canon(obj).encode()).hexdigest()


def _matches(entry, select):
    kinds = select.get("act_kinds")
    ids = select.get("act_ids")
    if kinds is not None and entry.get("act_kind") not in kinds:
        return False
    if ids is not None and entry.get("act_id") not in ids:
        return False
    return True


def _parts(entries, rule):
    select = rule.get("select") or {}
    out = []
    for e in entries:
        if e.get("side") != "assistant" or e.get("kind") != "receipt":
            continue
        if not _matches(e, select):
            continue
        out.append({"act_id": e["act_id"], "act_kind": e.get("act_kind"),
                    "summary": e.get("summary"), "amount": e.get("amount"),
                    "assistant_hash": e["hash"]})
    return out


def derive(resident, rule, issue=True):
    """Derive a projection of the resident's KV under a rule. With
    issue=True (the default) the issuance is ledgered in the KV as a
    projection_issued pair naming the rule hash, anchor, and content
    hash; the projection's anchor is the head the derivation ran at,
    before that issuance pair lands."""
    if rule.get("scope") not in SCOPES:
        raise ValueError(f"scope must be one of {SCOPES}")
    if rule["scope"] == "scoped" and not rule.get("holder"):
        raise ValueError("a scoped projection names its holder")
    if rule["scope"] == "compensable" and not rule.get("price_microusd"):
        raise ValueError("a compensable projection names its price")
    entries = list(resident.chain.entries)
    anchor = entries[-1]["hash"] if entries else "GENESIS"
    parts = _parts(entries, rule)
    proj = {"rule": rule, "rule_hash": _hash(rule),
            "kv_id": resident.kv_id if hasattr(resident, "kv_id") else None,
            "anchor": anchor, "entries_at_anchor": len(entries),
            "parts": parts, "content_hash": _hash(parts),
            "scope": rule["scope"], "holder": rule.get("holder"),
            "price_microusd": rule.get("price_microusd")}
    if issue:
        resident.submit_act({
            "act_id": f"PROJ-{proj['rule_hash'][:12]}",
            "kind": "projection_issued",
            "summary": f"Projection issued: {rule.get('name')} "
                       f"({rule['scope']})",
            "parties": [proj["kv_id"]], "amount": 0,
            "refs": {"rule_hash": proj["rule_hash"], "anchor": anchor,
                     "content_hash": proj["content_hash"],
                     "scope": rule["scope"]}})
    return proj


def verify(proj, resident):
    """Recompute the projection from the chain prefix at its anchor.
    stands = the content recomputes exactly. fresh = the anchor is
    still the chain's head."""
    if _hash(proj["parts"]) != proj["content_hash"]:
        return {"stands": False, "fresh": False, "state": "BROKEN",
                "reason": "carried_content_does_not_match_its_hash"}
    entries = list(resident.chain.entries)
    if proj["anchor"] == "GENESIS":
        prefix = []
    else:
        idx = next((i for i, e in enumerate(entries)
                    if e["hash"] == proj["anchor"]), None)
        if idx is None:
            return {"stands": False, "fresh": False, "state": "BROKEN",
                    "reason": "anchor_not_in_record"}
        prefix = entries[:idx + 1]
    recomputed = _hash(_parts(prefix, proj["rule"]))
    stands = recomputed == proj["content_hash"]
    head = entries[-1]["hash"] if entries else "GENESIS"
    fresh = stands and head == proj["anchor"]
    return {"stands": stands, "fresh": fresh,
            "state": "FRESH" if fresh else ("STALE" if stands else "BROKEN"),
            "anchor": proj["anchor"], "head": head}


def _refuse(resident, proj, who, reason, act_id):
    resident.submit_act({
        "act_id": act_id, "kind": "projection_access_refused",
        "summary": f"Projection access refused ({reason}): "
                   f"{proj['rule'].get('name')}",
        "parties": [who], "amount": 0,
        "refs": {"rule_hash": proj["rule_hash"], "reason": reason,
                 "scope": proj["scope"]}})
    return {"released": False, "reason": reason, "price_microusd": 0}


def access(proj, resident, who, act_id, pay=None):
    """Read a projection's parts under its scope. Returns the parts
    when the scope admits the reader, a receipted refusal at zero
    when it does not. pay={act_id, amount} submits the payment act
    first, for a compensable projection."""
    scope = proj["scope"]
    if scope == "public":
        return {"released": True, "parts": proj["parts"],
                "price_microusd": 0}
    if scope == "private":
        if who != "owner":
            return _refuse(resident, proj, who, "private_owner_only", act_id)
        return {"released": True, "parts": proj["parts"],
                "price_microusd": 0}
    if scope == "scoped":
        if who != proj["holder"]:
            return _refuse(resident, proj, who, "not_the_scope_holder",
                           act_id)
        resident.submit_act({
            "act_id": act_id, "kind": "projection_access",
            "summary": f"Scoped projection read by its holder: "
                       f"{proj['rule'].get('name')}",
            "parties": [who], "amount": 0,
            "refs": {"rule_hash": proj["rule_hash"], "holder": who}})
        return {"released": True, "parts": proj["parts"],
                "price_microusd": 0}
    # compensable
    paid = None
    for e in resident.chain.entries:
        if e.get("side") != "assistant" or e.get("kind") != "receipt":
            continue
        if e.get("act_kind") != "projection_payment":
            continue
        if (e.get("refs") or {}).get("rule_hash") != proj["rule_hash"]:
            continue
        if (e.get("amount") or 0) >= proj["price_microusd"]:
            paid = e
    if paid is None and pay is not None:
        resident.submit_act({
            "act_id": pay["act_id"], "kind": "projection_payment",
            "summary": f"Payment for projection: {proj['rule'].get('name')}",
            "parties": [who], "amount": int(pay["amount"]),
            "refs": {"rule_hash": proj["rule_hash"]}})
        return access(proj, resident, who, act_id)
    if paid is None:
        return _refuse(resident, proj, who, "no_payment_pair", act_id)
    return {"released": True, "parts": proj["parts"],
            "price_microusd": proj["price_microusd"],
            "payment_hash": paid["hash"]}
