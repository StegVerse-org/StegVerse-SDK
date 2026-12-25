"""Tests for failure specimen F-32 (the pin that binds the
wrong object). Each test is one claim of the lesson, run as
an experiment: the defective weld reproduces the historical
failure (the harness chain's terminal pinned under the named
chain's label), the form check passes on it exactly as on a
sound weld, and the detection - recomputing the named chain's
own genesis - refuses it, naming both hashes."""
import unittest

from weld import (HARNESS_TEXTS, NAMED_TEXTS, build_chain,
                  form_ok, genesis_hash, make_weld,
                  terminal_hash, verify_weld)

NAMED = build_chain(NAMED_TEXTS)
HARNESS = build_chain(HARNESS_TEXTS)
WRONG_WELD = make_weld("rail-a", terminal_hash(HARNESS))
SOUND_WELD = make_weld("rail-a", genesis_hash(NAMED))


class ChainConstructionTest(unittest.TestCase):
    def test_genesis_recompute_is_deterministic(self):
        self.assertEqual(build_chain(NAMED_TEXTS), NAMED)

    def test_genesis_hash_is_the_first_entry_hash(self):
        self.assertEqual(genesis_hash(NAMED), NAMED[0])
        self.assertEqual(terminal_hash(NAMED), NAMED[-1])

    def test_the_two_chains_start_from_different_geneses(self):
        self.assertNotEqual(genesis_hash(NAMED),
                            genesis_hash(HARNESS))

    def test_genesis_and_terminal_differ(self):
        self.assertNotEqual(genesis_hash(NAMED),
                            terminal_hash(NAMED))


class FormCannotCatchItTest(unittest.TestCase):
    def test_wrong_weld_pin_is_well_formed(self):
        self.assertTrue(form_ok(WRONG_WELD["pinned"]))

    def test_sound_weld_pin_is_well_formed(self):
        self.assertTrue(form_ok(SOUND_WELD["pinned"]))

    def test_form_check_cannot_distinguish_the_welds(self):
        # Both pins pass the form predicate; the class lives
        # entirely in the referent, which form never reaches.
        self.assertEqual(form_ok(WRONG_WELD["pinned"]),
                         form_ok(SOUND_WELD["pinned"]))


class WrongWeldTest(unittest.TestCase):
    def test_pinned_value_is_the_harness_terminal(self):
        self.assertEqual(WRONG_WELD["pinned"],
                         terminal_hash(HARNESS))

    def test_pinned_value_is_genuine_but_foreign(self):
        # A real hash of a real chain - and neither the named
        # chain's genesis nor its terminal.
        self.assertNotEqual(WRONG_WELD["pinned"],
                            genesis_hash(NAMED))
        self.assertNotEqual(WRONG_WELD["pinned"],
                            terminal_hash(NAMED))

    def test_wrong_weld_fails_verification(self):
        self.assertFalse(verify_weld(WRONG_WELD, NAMED)["ok"])

    def test_failure_reason_names_both_hashes(self):
        reason = verify_weld(WRONG_WELD, NAMED)["reason"]
        self.assertIn(terminal_hash(HARNESS), reason)
        self.assertIn(genesis_hash(NAMED), reason)


class SoundWeldTest(unittest.TestCase):
    def test_sound_weld_passes_verification(self):
        out = verify_weld(SOUND_WELD, NAMED)
        self.assertTrue(out["ok"])
        self.assertEqual(out["genesis"], genesis_hash(NAMED))

    def test_terminal_pin_under_genesis_claim_fails(self):
        # Even the named chain's own terminal is not its
        # genesis: the claim, not just the chain, must match.
        weld = make_weld("rail-a", terminal_hash(NAMED))
        out = verify_weld(weld, NAMED)
        self.assertFalse(out["ok"])
        self.assertIn("terminal", out["reason"])
        self.assertIn(genesis_hash(NAMED), out["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
