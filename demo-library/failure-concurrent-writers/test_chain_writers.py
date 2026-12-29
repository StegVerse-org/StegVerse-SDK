"""Tests for failure specimen F-04 (a fork from concurrent
writers). Each test is one claim of the lesson, run as an
experiment: two stale heads fork the chain while every hash
recomputes, a linear replay says too little, following the links
names the parent and both branches, an index gap is not a fork,
and the head guard keeps the line or refuses."""
import threading
import unittest

from chain_writers import (RECORD_A, RECORD_B, ChainFile, GuardedWriter,
                           Refused, UnguardedWriter, find_forks,
                           hashes_recompute, index_gaps, linear_replay)


def forked(writer=UnguardedWriter):
    """One entry stands; two writers load it; both append a pair."""
    chain = ChainFile()
    writer(chain).append({"act": "base"})
    first, second = writer(chain), writer(chain)
    for n in (1, 2):
        first.append({"act": "transcript", "member": n})
    for n in (1, 2):
        second.append({"act": "authorization", "member": n})
    return chain


class RecordTest(unittest.TestCase):
    """The public-record lines are what the lesson says they are."""

    def test_exhibit_a_is_a_fork(self):
        self.assertEqual(find_forks(RECORD_A),
                         [{"parent_line": 444, "branches": [[445, 446], [447, 448]]}])
        self.assertEqual({e["pair"] for e in RECORD_A[1:]}, {"PAIR-000123"})
        self.assertEqual([e["i"] for e in RECORD_A], [444, 445, 446, 445, 446])

    def test_exhibit_b_has_a_gap_and_no_fork(self):
        self.assertEqual(find_forks(RECORD_B), [])
        self.assertEqual(linear_replay(RECORD_B), {"verdict": "MATCH"})
        self.assertEqual(index_gaps(RECORD_B), [887])

    def test_hashes_are_whole(self):
        for entry in RECORD_A + RECORD_B:
            for field in ("prev", "hash"):
                self.assertRegex(entry[field], r"^[0-9a-f]{64}$")


class FailureTest(unittest.TestCase):
    def test_two_stale_heads_fork_and_every_hash_recomputes(self):
        entries = forked().entries()
        self.assertEqual(len(entries), 5)          # nothing was overwritten
        self.assertTrue(hashes_recompute(entries))
        self.assertEqual([e["i"] for e in entries], [1, 2, 3, 2, 3])

    def test_the_lock_alone_does_not_prevent_it(self):
        # Every append above ran under the chain's lock. The lock orders
        # the writes; it does not tell a writer that its head is old.
        self.assertEqual(len(find_forks(forked().entries())), 1)

    def test_one_unguarded_writer_keeps_the_line(self):
        chain = ChainFile()
        writer = UnguardedWriter(chain)
        for n in range(4):
            writer.append({"act": n})
        self.assertEqual(find_forks(chain.entries()), [])


class DetectionTest(unittest.TestCase):
    def test_following_links_names_parent_and_branches(self):
        self.assertEqual(find_forks(forked().entries()),
                         [{"parent_line": 1, "branches": [[2, 3], [4, 5]]}])

    def test_linear_replay_reports_only_the_break(self):
        self.assertEqual(linear_replay(forked().entries()),
                         {"verdict": "BROKEN_LINK", "line": 4})

    def test_a_damaged_link_looks_the_same_to_linear_replay(self):
        chain = ChainFile()
        writer = UnguardedWriter(chain)
        for n in range(5):
            writer.append({"act": n})
        entries = chain.entries()
        entries[3]["prev"] = "0" * 64
        self.assertEqual(linear_replay(entries), {"verdict": "BROKEN_LINK", "line": 4})
        self.assertEqual(find_forks(entries), [])   # one parent, one child
        self.assertFalse(hashes_recompute(entries))

    def test_a_second_genesis_is_a_fork_with_no_parent_line(self):
        chain = ChainFile()
        first, second = UnguardedWriter(chain), UnguardedWriter(chain)
        first.append({"act": "a"})
        second.append({"act": "b"})
        self.assertEqual(find_forks(chain.entries()),
                         [{"parent_line": None, "branches": [[1], [2]]}])

    def test_the_index_stands_outside_the_hash(self):
        entries = forked().entries()
        entries[3]["i"] = 99
        self.assertTrue(hashes_recompute(entries))


class RemediationTest(unittest.TestCase):
    def test_the_guard_moves_to_the_file_head(self):
        entries = forked(GuardedWriter).entries()
        self.assertEqual(find_forks(entries), [])
        self.assertEqual(linear_replay(entries), {"verdict": "MATCH"})
        self.assertEqual([e["i"] for e in entries], [1, 2, 3, 4, 5])

    def test_the_guard_refuses_a_file_behind_its_head(self):
        chain = ChainFile()
        writer = GuardedWriter(chain)
        writer.append({"act": 1})
        writer.append({"act": 2})
        chain.lines.pop()
        with self.assertRaises(Refused) as caught:
            writer.append({"act": 3})
        self.assertEqual(str(caught.exception), "FILE_BEHIND_CACHED_HEAD")
        self.assertEqual(len(chain.lines), 1)

    def test_the_guard_refuses_a_torn_last_line(self):
        chain = ChainFile()
        writer = GuardedWriter(chain)
        writer.append({"act": 1})
        chain.lines.append('{"i": 2, "prev": "')
        with self.assertRaises(Refused) as caught:
            writer.append({"act": 2})
        self.assertEqual(str(caught.exception), "TORN_TAIL")
        self.assertEqual(len(chain.lines), 2)

    def test_threads_under_the_guard_write_one_line(self):
        chain = ChainFile()
        writers = [GuardedWriter(chain) for _ in range(4)]
        threads = [threading.Thread(target=lambda w=w, k=k: [w.append({"w": k, "n": n})
                                                            for n in range(10)])
                   for k, w in enumerate(writers)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        entries = chain.entries()
        self.assertEqual(len(entries), 40)
        self.assertEqual(linear_replay(entries), {"verdict": "MATCH"})
        self.assertEqual(find_forks(entries), [])

    def test_the_filed_fork_is_left_standing(self):
        chain = forked()
        before = list(chain.lines)
        GuardedWriter(chain).append({"act": "declare the fork"})
        self.assertEqual(chain.lines[:5], before)
        self.assertEqual(find_forks(chain.entries()),
                         [{"parent_line": 1, "branches": [[2, 3], [4, 5, 6]]}])


if __name__ == "__main__":
    unittest.main()
