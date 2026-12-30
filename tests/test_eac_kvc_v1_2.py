"""EAC/KVC v1.2 form conformance, negative controls included. Stdlib only."""
import json
import tempfile
import unittest
from pathlib import Path

from stegverse.eac_kvc import (DISPOSITIONS, EacKvc, Refused, closure_cost,
                               equality, verify)

EXHAUSTED = {"mode": "exhaustion", "impossibility": "no-route",
             "resources": ["resource-1", "resource-2"]}


class EacKvcConformance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.form = EacKvc(self.root)
        self.form.seat("lane-a")
        self.form.seat("lane-b")
        self.form.open_task("lane-a", "base", ["built"], governor="governor-1")
        self.form.open_task("lane-a", "dependent", ["tested"],
                            depends_on=["base"])
        self.form.check_out("lane-a", "base")
        self.form.check_out("lane-b", "dependent")

    def refused(self, predicate, act, *args, **kwargs):
        before = self.snapshot()
        with self.assertRaises(Refused) as caught:
            act(*args, **kwargs)
        self.assertEqual(predicate, caught.exception.failed_predicate)
        self.assertEqual(before, self.snapshot(), "a refusal wrote something")
        return str(caught.exception)

    def snapshot(self):
        return {p.name: p.read_bytes() for p in Path(self.root).iterdir()}

    def of_kind(self, kind):
        return [e for e in self.form.eac.entries if e["kind"] == kind]

    def close(self, lane="lane-a"):
        for _ in range(100):
            outputs = self.form.enter(lane)
            if outputs["closure"]:
                return outputs
        self.fail("no closure")

    def finish_base(self):
        self.form.meet("lane-a", "base", "built")
        self.form.dispose("lane-a", "base", "FAIL_CLOSED", mode="completion")

    def test_grammar_has_six_dispositions(self):
        self.assertEqual({"ALLOW", "NOT_ALLOW", "DENY", "NOT_DENY", "NONCE",
                          "FAIL_CLOSED"}, set(DISPOSITIONS))
        self.refused("DISPOSITION_IN_GRAMMAR", self.form.dispose,
                     "lane-a", "base", "SUCCESS")

    def test_admitted_or_denied_is_not_finished(self):
        for disposition, named in (("ALLOW", {}), ("NOT_ALLOW", {}),
                                   ("DENY", {"authority": "governor-1"}),
                                   ("NOT_DENY", {})):
            self.form.dispose("lane-a", "base", disposition, **named)
            self.assertFalse(self.form.state.forks["base"]["rejoined"])
            self.assertIn("DEPENDENCY:base",
                          self.form.state.open_predicates("dependent"))

    def test_determination_authors(self):
        self.form.dispose("governor-1", "base", "ALLOW")
        self.refused("AUTHOR_IS_CARRIER_OR_NAMED_GOVERNOR", self.form.dispose,
                     "lane-b", "base", "ALLOW")
        self.refused("DENY_AUTHORITY_NAMED", self.form.dispose,
                     "lane-a", "base", "DENY")
        self.refused("NONCE_WRITTEN_ONLY_BY_CLOSURE", self.form.dispose,
                     "lane-a", "base", "NONCE")

    def test_dependent_cannot_rejoin_before_dependency(self):
        self.form.meet("lane-b", "dependent", "tested")
        reason = self.refused("EVERY_PREDICATE_MET", self.form.dispose,
                              "lane-b", "dependent", "FAIL_CLOSED",
                              mode="completion")
        self.assertIn("DEPENDENCY:base", reason)
        self.refused("DEPENDENCY_REJOINED", self.form.dispose,
                     "lane-b", "dependent", "FAIL_CLOSED", **EXHAUSTED)
        self.refused("DEPENDENCY_MET_ONLY_BY_ITS_FAIL_CLOSED", self.form.meet,
                     "lane-b", "dependent", "DEPENDENCY:base")
        self.finish_base()
        self.form.dispose("lane-b", "dependent", "FAIL_CLOSED",
                          mode="completion")

    def test_rejoin_refusals(self):
        reason = self.refused("EVERY_PREDICATE_MET", self.form.dispose,
                              "lane-a", "base", "FAIL_CLOSED",
                              mode="completion")
        self.assertIn("built", reason)
        for author in ("lane-b", "governor-1"):
            self.refused("AUTHOR_IS_LAST_CARRIER", self.form.dispose,
                         author, "base", "FAIL_CLOSED", **EXHAUSTED)
        self.refused("EXHAUSTION_RESOURCES_NAMED", self.form.dispose,
                     "lane-a", "base", "FAIL_CLOSED",
                     **{**EXHAUSTED, "resources": []})
        self.refused("IMPOSSIBILITY_PREDICATE_NAMED", self.form.dispose,
                     "lane-a", "base", "FAIL_CLOSED", mode="exhaustion",
                     resources=["resource-1"])
        self.refused("REJOIN_BY_COMPLETION_OR_EXHAUSTION", self.form.dispose,
                     "lane-a", "base", "FAIL_CLOSED")

    def test_completion_and_exhaustion_rejoin_under_one_disposition(self):
        self.finish_base()
        self.form.dispose("lane-b", "dependent", "FAIL_CLOSED", **EXHAUSTED)
        forks = self.form.state.forks
        self.assertEqual(["completion", "exhaustion"],
                         [forks[f]["rejoined"] for f in ("base", "dependent")])
        self.assertEqual({"FAIL_CLOSED"},
                         {f["standing"] for f in forks.values()})
        self.refused("FORK_OPEN", self.form.dispose, "lane-a", "base", "ALLOW")

    def test_closure_fires_at_equality_by_the_confirming_lane(self):
        self.assertFalse(equality(closure_cost(2), 2))
        self.assertTrue(equality(closure_cost(2) + 1, 2))
        # Six receipts stand; two open forks cost five to close.
        outputs = self.form.enter("lane-b")
        self.assertTrue(outputs["equality_state"])
        closure = self.of_kind("closure")[0]
        self.assertEqual(outputs["closure"], closure["hash"])
        self.assertEqual(("lane-b", 7, 5), (closure["author"],
                         closure["length"], closure["closure_cost"]))
        confirmation = self.form.eac.entries[closure["seq"] - 2]
        self.assertEqual(("replay_confirmation", "lane-b"),
                         (confirmation["kind"], confirmation["author"]))
        # The new segment holds four carries; one more receipt only equals.
        self.assertFalse(self.form.enter("lane-a")["equality_state"])
        self.assertTrue(self.form.enter("lane-a")["equality_state"])
        self.assertEqual("lane-a", self.of_kind("closure")[1]["author"])

    def test_open_forks_take_one_nonce_and_determinations_survive(self):
        self.form.dispose("lane-a", "base", "ALLOW")
        self.close()
        self.close("lane-b")
        closures = self.of_kind("closure")
        for number, closure in enumerate(closures, 1):
            self.assertEqual(["base", "dependent"], closure["nonce"])
            self.assertEqual({"base": "ALLOW", "dependent": "NONCE"},
                             closure["standing"])
        self.assertEqual(2, self.form.state.forks["base"]["nonce_count"])
        self.assertEqual("ALLOW", self.form.state.forks["base"]["standing"])
        self.assertEqual(4 * len(closures), len(self.of_kind("carry")))

    def test_rejoined_forks_are_enumerated_never_carried(self):
        self.finish_base()
        self.close()
        self.close()
        first, second = self.of_kind("closure")
        self.assertEqual((["base"], ["dependent"]),
                         (first["rejoined"], first["nonce"]))
        self.assertEqual([], second["rejoined"])
        self.assertEqual({"dependent"},
                         {e["fork"] for e in self.of_kind("carry")})

    def test_carry_pair_replays_to_whole_history(self):
        self.form.dispose("lane-a", "base", "ALLOW")
        self.close()
        self.form.meet("lane-a", "base", "built")
        self.close()
        second = self.of_kind("closure")[1]
        expected = [e["hash"] for e in self.form.eac.entries
                    if e["seq"] <= second["seq"]
                    and (e.get("fork") == "base" or e["kind"] == "closure")]
        history = self.form.resume_fork("base")
        self.assertEqual(expected, [e["hash"] for e in history])
        self.assertEqual("open", history[0]["kind"])

    def test_entry_yields_four_outputs(self):
        self.refused("LANE_SEATED", self.form.enter, "lane-z")
        self.form.open_task("lane-a", "unclaimed", ["done"])
        outputs = self.form.enter("lane-a")
        self.assertEqual({"cost_analysis", "tasks_available",
                          "tasks_checked_out", "equality_state", "closure"},
                         set(outputs))
        self.assertEqual(["unclaimed"], outputs["tasks_available"])
        self.assertEqual({"base": "NONCE"}, outputs["tasks_checked_out"])
        cost = outputs["cost_analysis"]
        self.assertEqual((3, 7), (cost["open_forks"], cost["closure_cost"]))
        # Counted on the replayed record, before the closure it triggered.
        confirmation = self.of_kind("replay_confirmation")[-1]
        self.assertEqual(confirmation["seq"], cost["eac_stegs"])
        self.refused("PREDICATE_SET_NAMED", self.form.open_task,
                     "lane-a", "typo", "done")

    def test_every_chain_replays_match_and_stegs_equal_length(self):
        self.finish_base()
        self.close("lane-b")
        report = verify(self.root)
        self.assertEqual("MATCH", report["verdict"], report)
        lengths = {p.name: len(p.read_text().splitlines())
                   for p in Path(self.root).iterdir()}
        self.assertEqual(lengths["eac.jsonl"], report["eac_stegs"])
        self.assertEqual({lane: lengths[f"kvc-{lane}.jsonl"]
                          for lane in ("lane-a", "lane-b")},
                         report["kvc_stegs"])
        anchors = {e["hash"] for e in self.form.eac.entries}
        for lane in ("lane-a", "lane-b"):
            shared = self.form.kvc(lane).entries
            self.assertTrue(shared)
            self.assertLessEqual({e["anchor"] for e in shared}, anchors)

    def test_tampering_diverges(self):
        for name in ("eac.jsonl", "kvc-lane-a.jsonl"):
            path = Path(self.root, name)
            original = path.read_text()
            lines = original.splitlines(keepends=True)
            for altered in (original.replace("lane-a", "lane-x"),
                            "".join(lines[:-2] + lines[-1:])):
                path.write_text(altered)
                self.assertEqual("DIVERGED", verify(self.root)["verdict"])
            path.write_text(original)
        self.assertEqual("MATCH", verify(self.root)["verdict"])

    def test_replay_applies_the_grammar_to_a_rehashed_record(self):
        self.form.eac.append({"kind": "disposition", "author": "lane-b",
                              "fork": "base", "disposition": "FAIL_CLOSED",
                              "mode": "completion"})
        report = verify(self.root)
        self.assertEqual("DIVERGED", report["verdict"])
        self.assertIn("AUTHOR_IS_LAST_CARRIER", report["reason"])

    def test_interrupted_closure_is_completed_from_the_record(self):
        self.form._write({"kind": "replay_confirmation", "author": "lane-b"})
        resumed = EacKvc(self.root)
        resumed.enter("lane-a")
        closure = [e for e in resumed.eac.entries if e["kind"] == "closure"]
        self.assertEqual(["lane-b"], [e["author"] for e in closure])
        self.assertEqual("MATCH", verify(self.root)["verdict"])

    def test_receipts_carry_nothing_external(self):
        self.close()
        for line in Path(self.root, "eac.jsonl").read_text().splitlines():
            self.assertNotIn("ts", json.loads(line))


if __name__ == "__main__":
    unittest.main()
