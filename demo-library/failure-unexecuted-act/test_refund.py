"""Tests for failure specimen F-35 (the act recorded but not
executed). Each test is one claim of the lesson, run as an
experiment: the record claims the refund and replays clean
while the world has not moved; the divergence check, run at
the external referent, flags the unexecuted refund naming its
amount; execution in the world - and only execution - clears
the divergence and lets the confirmed head agree with the
record's head."""
import unittest

from refund import (ASSET_USDT, RAIL, SPECIMEN_AMOUNT, SPECIMEN_BLOCK,
                    SPECIMEN_PAIR, RecordChain, World, close_head,
                    confirmed_head, divergence_check, execute_return,
                    record_refund)

PAYER = "payer-account"


def specimen():
    """The specimen state: the payer paid 15,000 in the
    crossing, so the rail holds it and the payer is short it;
    the refund is then recorded, as at seq 66."""
    record = RecordChain()
    world = World({(PAYER, ASSET_USDT): 85000,
                   (RAIL, ASSET_USDT): SPECIMEN_AMOUNT})
    entry = record_refund(record, SPECIMEN_PAIR, PAYER,
                          SPECIMEN_AMOUNT, ASSET_USDT)
    return record, world, entry


class RecordAloneTest(unittest.TestCase):
    def test_recording_does_not_touch_the_world(self):
        record, world, _ = specimen()
        self.assertEqual(world.balance(PAYER, ASSET_USDT), 85000)
        self.assertEqual(world.balance(RAIL, ASSET_USDT), SPECIMEN_AMOUNT)
        self.assertEqual(world.transactions, [])

    def test_record_replays_clean_while_unexecuted(self):
        record, world, _ = specimen()
        # Replay's jurisdiction is the record; it returns its
        # MATCH throughout, before and after execution.
        self.assertTrue(record.replay_ok())
        execute_return(record, world, 1, SPECIMEN_BLOCK)
        self.assertTrue(record.replay_ok())


class DivergenceTest(unittest.TestCase):
    def test_flags_the_unexecuted_refund(self):
        record, world, _ = specimen()
        self.assertEqual(len(divergence_check(record, world)), 1)

    def test_divergence_names_amount_and_pair(self):
        record, world, _ = specimen()
        (msg,) = divergence_check(record, world)
        self.assertIn(str(SPECIMEN_AMOUNT), msg)
        self.assertIn(SPECIMEN_PAIR, msg)
        self.assertIn("not executed", msg)


class ExecutionTest(unittest.TestCase):
    def test_execution_moves_the_balance(self):
        record, world, _ = specimen()
        execute_return(record, world, 1, SPECIMEN_BLOCK)
        self.assertEqual(world.balance(PAYER, ASSET_USDT), 100000)
        self.assertEqual(world.balance(RAIL, ASSET_USDT), 0)

    def test_execution_appends_the_world_transaction(self):
        record, world, _ = specimen()
        tx = execute_return(record, world, 1, SPECIMEN_BLOCK)
        self.assertEqual(tx["block"], SPECIMEN_BLOCK)
        self.assertEqual(tx["amount"], SPECIMEN_AMOUNT)
        self.assertEqual(tx["asset"], ASSET_USDT)
        self.assertEqual(tx["to"], PAYER)
        self.assertEqual(world.returns_for(SPECIMEN_PAIR), [tx])

    def test_divergence_clears_after_execution(self):
        record, world, _ = specimen()
        execute_return(record, world, 1, SPECIMEN_BLOCK)
        self.assertEqual(divergence_check(record, world), [])

    def test_execute_without_a_recorded_refund_refuses(self):
        record, world = RecordChain(), World()
        with self.assertRaises(ValueError):
            execute_return(record, world, 1, SPECIMEN_BLOCK)

    def test_double_execution_refuses(self):
        record, world, _ = specimen()
        execute_return(record, world, 1, SPECIMEN_BLOCK)
        with self.assertRaises(ValueError):
            execute_return(record, world, 1, SPECIMEN_BLOCK)


class ConfirmedHeadTest(unittest.TestCase):
    def test_close_head_not_confirmed_before_execution(self):
        record, world, _ = specimen()
        self.assertNotEqual(confirmed_head(record, world),
                            close_head(record))
        self.assertIsNone(confirmed_head(record, world))

    def test_close_head_confirmed_after_execution(self):
        record, world, _ = specimen()
        execute_return(record, world, 1, SPECIMEN_BLOCK)
        self.assertEqual(confirmed_head(record, world),
                         close_head(record))


if __name__ == "__main__":
    unittest.main(verbosity=2)
