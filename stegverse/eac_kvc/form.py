"""EAC/KVC v1.2 — one grammar, applied at append and again on replay.

Every act is one receipt on the Ecosystem Anchor Chain (EAC): 1 act =
1 receipt = 1 Steg = 1 StegCoin. A lane's KV Chain (KVC) shares, as
projections, the receipts that lane authored or whose fork it carries.
Nothing external (clock, meter) enters a receipt, so every figure is
derivable from the record alone.
"""
import os
import re

from ..kv_assistant.chain import Chain

DETERMINATIONS = ("ALLOW", "NOT_ALLOW", "DENY", "NOT_DENY")
NONCE = "NONCE"
FAIL_CLOSED = "FAIL_CLOSED"
DISPOSITIONS = DETERMINATIONS + (NONCE, FAIL_CLOSED)

DEPENDENCY = "DEPENDENCY:"
_LANE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_POSITION = ("predicates", "met", "carrier", "governor", "standing",
             "nonce_count")
_LINKS = ("seq", "prev_hash", "hash")


class Refused(Exception):
    """An act refused at append time; nothing was written."""

    def __init__(self, failed_predicate, detail):
        super().__init__(f"{failed_predicate}: {detail}")
        self.failed_predicate = failed_predicate


def _require(ok, failed_predicate, detail):
    if not ok:
        raise Refused(failed_predicate, detail)


def _named(value):
    return isinstance(value, str) and bool(value.strip())


def closure_cost(open_forks):
    """The closure receipt plus two carry receipts per open fork."""
    return 1 + 2 * open_forks


def equality(segment_length, open_forks):
    """True when replaying the segment costs more than closing it."""
    return segment_length > closure_cost(open_forks)


def _body(entry):
    return {k: v for k, v in entry.items() if k not in _LINKS}


def _apply_fork(fork, entry):
    """Advance one fork's position by one receipt of its history."""
    kind = entry["kind"]
    if kind == "open":
        fork.update(predicates=list(entry["predicates"]), met=[], carrier=None,
                    governor=entry["governor"], standing=NONCE, nonce_count=0,
                    rejoined=None, history=[])
    elif kind == "check_out":
        fork["carrier"] = entry["author"]
    elif kind == "meet":
        fork["met"] = fork["met"] + [entry["predicate"]]
    elif kind == "disposition":
        fork["standing"] = entry["disposition"]
        if entry["disposition"] == FAIL_CLOSED:
            fork["rejoined"] = entry["mode"]
    elif kind == "closure":
        # A boundary fact: counted, and the standing determination travels.
        fork["nonce_count"] += 1
    fork["history"].append(entry["hash"])


class _State:
    """The fold of the EAC."""

    def __init__(self):
        self.forks = {}
        self.projections = {}  # seated lane -> the EAC entries its KVC shares
        self.segment = 1
        self.length = 0
        self.rejoined = []  # forks rejoined in the current segment
        self.due = None  # lane whose confirmation made the equality true
        self.carries = []  # carry receipts still owed to the new segment

    def open_forks(self):
        return [f for f, v in self.forks.items() if not v["rejoined"]]

    def open_predicates(self, fork):
        value = self.forks[fork]
        return [p for p in value["predicates"]
                if p not in value["met"] and not (
                    p.startswith(DEPENDENCY)
                    and self.forks[p[len(DEPENDENCY):]]["rejoined"])]

    def closure(self):
        still_open = self.open_forks()
        return {"kind": "closure", "author": self.due, "segment": self.segment,
                "length": self.length,
                "closure_cost": closure_cost(len(still_open)),
                "standing": {f: self.forks[f]["standing"] for f in still_open},
                "nonce": still_open, "rejoined": list(self.rejoined)}

    def check(self, act):
        """Raise Refused unless `act` may be the next receipt."""
        kind, author = act["kind"], act["author"]
        if self.carries:
            _require(act == self.carries[0], "SEGMENT_CARRY_COMPLETE",
                     "the open forks must be carried first")
            return
        if self.due:
            _require(act == self.closure(), "CLOSURE_DUE_AT_EQUALITY",
                     f"{self.due} writes the closure receipt")
            return
        if kind == "seat":
            _require(isinstance(author, str) and _LANE.fullmatch(author),
                     "LANE_NAME_VALID", repr(author))
            _require(author not in self.projections, "LANE_UNSEATED", author)
            return
        if kind == "replay_confirmation":
            _require(author in self.projections, "LANE_SEATED", repr(author))
            return
        _require(kind in ("open", "check_out", "meet", "disposition"),
                 "ACT_IN_GRAMMAR", repr(kind))
        name = act["fork"]
        _require(_named(name), "FORK_NAMED", repr(name))
        if kind == "open":
            _require(author in self.projections, "LANE_SEATED", repr(author))
            _require(name not in self.forks, "FORK_NEW", name)
            predicates = act["predicates"]
            _require(predicates and all(map(_named, predicates))
                     and len(set(predicates)) == len(predicates),
                     "PREDICATE_SET_NAMED", repr(predicates))
            for p in predicates:
                if p.startswith(DEPENDENCY):
                    _require(p[len(DEPENDENCY):] in self.forks,
                             "DEPENDENCY_EXISTS", p)
            _require(act["governor"] is None or _named(act["governor"]),
                     "GOVERNOR_NAMED", repr(act["governor"]))
            return
        _require(name in self.forks, "FORK_EXISTS", name)
        fork = self.forks[name]
        _require(not fork["rejoined"], "FORK_OPEN", f"{name} has rejoined")
        if kind == "disposition":
            self._check_disposition(act, fork)
            return
        _require(author in self.projections, "LANE_SEATED", repr(author))
        if kind == "check_out":
            _require(fork["carrier"] is None, "FORK_AVAILABLE",
                     f"{name} is carried by {fork['carrier']}")
            return
        predicate = act["predicate"]
        _require(author == fork["carrier"], "AUTHOR_IS_CARRIER", author)
        _require(predicate in fork["predicates"], "PREDICATE_IN_SET",
                 repr(predicate))
        _require(not predicate.startswith(DEPENDENCY),
                 "DEPENDENCY_MET_ONLY_BY_ITS_FAIL_CLOSED", predicate)
        _require(predicate not in fork["met"], "PREDICATE_OPEN", predicate)

    def _check_disposition(self, act, fork):
        author, disposition = act["author"], act["disposition"]
        _require(disposition in DISPOSITIONS, "DISPOSITION_IN_GRAMMAR",
                 repr(disposition))
        _require(disposition != NONCE, "NONCE_WRITTEN_ONLY_BY_CLOSURE",
                 f"{author} may not author NONCE")
        if disposition != FAIL_CLOSED:
            _require(_named(author)
                     and author in (fork["carrier"], fork["governor"]),
                     "AUTHOR_IS_CARRIER_OR_NAMED_GOVERNOR", repr(author))
            if disposition == "DENY":
                _require(_named(act.get("authority")), "DENY_AUTHORITY_NAMED",
                         "DENY is a named authority's act")
            return
        _require(_named(author) and author == fork["carrier"],
                 "AUTHOR_IS_LAST_CARRIER", repr(author))
        still_open = self.open_predicates(act["fork"])
        mode = act.get("mode")
        _require(mode in ("completion", "exhaustion"),
                 "REJOIN_BY_COMPLETION_OR_EXHAUSTION", repr(mode))
        if mode == "completion":
            _require(not still_open, "EVERY_PREDICATE_MET",
                     "open: " + ", ".join(still_open))
            return
        waiting = [p for p in still_open if p.startswith(DEPENDENCY)]
        _require(not waiting, "DEPENDENCY_REJOINED", ", ".join(waiting))
        _require(_named(act.get("impossibility")),
                 "IMPOSSIBILITY_PREDICATE_NAMED", "name what is impossible")
        resources = act.get("resources")
        _require(isinstance(resources, list) and resources
                 and all(map(_named, resources)),
                 "EXHAUSTION_RESOURCES_NAMED",
                 "name every available resource examined")

    def apply(self, entry):
        kind, author = entry["kind"], entry["author"]
        self.length += 1
        if kind == "seat":
            self.projections[author] = []
        elif kind == "replay_confirmation":
            if equality(self.length, len(self.open_forks())):
                self.due = author
        elif kind == "closure":
            for name in self.open_forks():
                _apply_fork(self.forks[name], entry)
            for name in self.open_forks():
                fork = self.forks[name]
                base = {"kind": "carry", "author": author, "fork": name}
                self.carries += [
                    {**base, "side": "history",
                     "history": list(fork["history"])},
                    {**base, "side": "position",
                     "position": {k: fork[k] for k in _POSITION}}]
            self.segment += 1
            self.length = 0
            self.rejoined, self.due = [], None
        else:
            if kind == "carry":
                self.carries.pop(0)
            fork = self.forks.setdefault(entry["fork"], {})
            _apply_fork(fork, entry)
            if kind == "disposition" and entry["disposition"] == FAIL_CLOSED:
                self.rejoined.append(entry["fork"])
        carrier = self.forks.get(entry.get("fork"), {}).get("carrier")
        for lane in dict.fromkeys((author, carrier)):
            if lane in self.projections:
                self.projections[lane].append(entry)


class EacKvc:
    """The interlaced chains held in one directory."""

    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)
        self.eac = Chain(os.path.join(root, "eac.jsonl"))
        self.kvcs = {}
        self.state = self._replay_eac()

    def kvc(self, lane):
        if lane not in self.kvcs:
            self.kvcs[lane] = Chain(
                os.path.join(self.root, f"kvc-{lane}.jsonl"))
        return self.kvcs[lane]

    def _replay_eac(self):
        _require(self.eac.replay()["verdict"] == "MATCH", "REPLAY_MATCH", "EAC")
        state = _State()
        for entry in self.eac.entries:
            state.check(_body(entry))
            state.apply(entry)
        return state

    def _replay_kvc(self, state, lane):
        chain = self.kvc(lane)
        shared = [(e["hash"], _body(e)) for e in state.projections[lane]]
        _require(chain.replay()["verdict"] == "MATCH"
                 and [(e["anchor"], e["receipt"]) for e in chain.entries]
                 == shared, "REPLAY_MATCH", f"KVC of {lane} against the EAC")

    def _write(self, act):
        self.state.check(act)
        entry = self.eac.append(act)
        self.state.apply(entry)
        for lane, shared in self.state.projections.items():
            if shared and shared[-1] is entry:
                self.kvc(lane).append({"kind": "projection",
                                       "anchor": entry["hash"], "receipt": act})
        return entry

    def _settle(self):
        """Write what the record already owes: the closure, then carries."""
        closure = None
        if self.state.due:
            closure = self._write(self.state.closure())
        while self.state.carries:
            self._write(self.state.carries[0])
        return closure

    def _act(self, kind, author, **fields):
        self._settle()
        return self._write({"kind": kind, "author": author, **fields})

    def seat(self, lane):
        return self._act("seat", lane)

    def open_task(self, lane, fork, predicates=(), depends_on=(),
                  governor=None):
        _require(not isinstance(predicates, str)
                 and not isinstance(depends_on, str),
                 "PREDICATE_SET_NAMED", "pass a list of names, not one string")
        predicates = list(predicates)
        _require(not any(isinstance(p, str) and p.startswith(DEPENDENCY)
                         for p in predicates),
                 "PREDICATE_SET_NAMED", "declare dependencies in depends_on")
        return self._act("open", lane, fork=fork, governor=governor,
                         predicates=predicates
                         + [DEPENDENCY + d for d in depends_on])

    def check_out(self, lane, fork):
        return self._act("check_out", lane, fork=fork)

    def meet(self, lane, fork, predicate):
        return self._act("meet", lane, fork=fork, predicate=predicate)

    def dispose(self, author, fork, disposition, **named):
        """Write one disposition. `named` takes authority (DENY), or mode,
        impossibility and resources (FAIL_CLOSED)."""
        unknown = set(named) - {"authority", "mode", "impossibility",
                                "resources"}
        _require(not unknown, "ACT_IN_GRAMMAR", f"unknown {sorted(unknown)}")
        return self._act("disposition", author, fork=fork,
                         disposition=disposition, **named)

    def enter(self, lane):
        """Entry: seating confirmed, one replay of the EAC against the lane's
        own KVC, four outputs. The replay-confirmation receipt that makes the
        equality true has its author write the closure."""
        self._settle()
        _require(lane in self.state.projections, "LANE_SEATED", repr(lane))
        self.eac, self.kvcs = Chain(self.eac.path), {}  # re-read the record
        state = self._replay_eac()
        self._replay_kvc(state, lane)
        self.state = state
        self._write({"kind": "replay_confirmation", "author": lane})
        still_open = state.open_forks()
        outputs = {
            "cost_analysis": {
                "eac_stegs": len(self.eac.entries),
                "kvc_stegs": len(self.kvc(lane).entries),
                "segment": state.segment,
                "segment_length": state.length,
                "open_forks": len(still_open),
                "closure_cost": closure_cost(len(still_open))},
            "tasks_available": [f for f in still_open
                                if state.forks[f]["carrier"] is None],
            "tasks_checked_out": {f: state.forks[f]["standing"]
                                  for f in still_open
                                  if state.forks[f]["carrier"] == lane},
            "equality_state": state.due is not None}
        closure = self._settle()
        outputs["closure"] = closure["hash"] if closure else None
        return outputs

    def resume_fork(self, fork):
        """The fork's whole history, replayed from its latest carry pair."""
        pair = {e["side"]: e for e in self.eac.entries
                if e["kind"] == "carry" and e["fork"] == fork}
        _require(set(pair) == {"history", "position"}, "FORK_CARRIED", fork)
        by_hash = {e["hash"]: e for e in self.eac.entries}
        receipts = [by_hash[h] for h in pair["history"]["history"]]
        replayed = {}
        for entry in receipts:
            _apply_fork(replayed, entry)
        _require({k: replayed[k] for k in _POSITION}
                 == pair["position"]["position"], "REPLAY_MATCH", fork)
        return receipts


def verify(root):
    """Replay every chain from the record alone."""
    try:
        _require(os.path.isfile(os.path.join(root, "eac.jsonl")),
                 "REPLAY_MATCH", "no EAC in this root")
        form = EacKvc(root)
        lanes = set(form.state.projections)
        found = {n[4:-6] for n in os.listdir(root)
                 if n.startswith("kvc-") and n.endswith(".jsonl")}
        _require(found <= lanes, "REPLAY_MATCH",
                 f"unanchored KVC {sorted(found - lanes)}")
        for lane in lanes:
            form._replay_kvc(form.state, lane)
    except (Refused, KeyError, TypeError, ValueError) as exc:
        return {"verdict": "DIVERGED", "reason": str(exc)}
    stegs = {lane: len(form.kvc(lane).entries) for lane in sorted(lanes)}
    return {"verdict": "MATCH", "eac_stegs": len(form.eac.entries),
            "kvc_stegs": stegs}
