"""A follower's stale log tail must never count as replicated entries."""

import random
import unittest
from typing import Any, Dict, List, Tuple

from raft import MemoryStorage, RaftNode, rpc
from raft.log import LogEntry


class Wire:
    """Records sent messages so a test can choose which ones arrive."""

    def __init__(self) -> None:
        self.sent: List[Tuple[str, Dict[str, Any]]] = []

    def send(self, target_id: str, message: Dict[str, Any]) -> None:
        self.sent.append((target_id, message))

    def last_append_to(self, target_id: str) -> Dict[str, Any]:
        return [m for to, m in self.sent
                if to == target_id and m["type"] == "append_entries"][-1]


class TestStaleTail(unittest.TestCase):
    def setUp(self) -> None:
        self.now = 0.0
        self.applied: List[Tuple[int, Any]] = []

    def _node(self, node_id: str, entries: List[Tuple[int, str]], **kwargs: Any):
        storage = MemoryStorage()
        storage.save(2, None, [LogEntry(*e) for e in entries])
        wire = Wire()
        peers = [p for p in ("A", "B", "C") if p != node_id]
        node = RaftNode(node_id, peers, storage, wire, clock=lambda: self.now,
                        rng=random.Random(1), pre_vote=False, **kwargs)
        return node, wire

    def _elect_leader(self, entries: List[Tuple[int, str]], **kwargs: Any):
        leader, wire = self._node(
            "A", entries, apply_fn=lambda i, c: self.applied.append((i, c)), **kwargs)
        self.now = 1.0
        leader.tick()
        leader.handle_message(rpc.request_vote_response(
            sender="C", term=leader.current_term, vote_granted=True))
        self.assertEqual(leader.state, "leader")
        return leader, wire

    def test_success_reports_only_what_the_message_covered(self):
        follower, _ = self._node("B", [(1, "x"), (2, "stale"), (2, "stale")])
        resp = follower.handle_message(rpc.append_entries(
            sender="A", term=3, leader_id="A", prev_log_index=1,
            prev_log_term=1, entries=[], leader_commit=0))
        self.assertTrue(resp["success"])
        self.assertEqual(resp["last_log_index"], 1)

    def test_heartbeat_reply_does_not_commit_a_newer_entry(self):
        leader, wire = self._elect_leader([(1, "x")])
        follower, _ = self._node("B", [(1, "x"), (2, "stale")])
        heartbeat = wire.last_append_to("B")
        leader.submit("new")  # this message is still on its way to B

        leader.handle_message(follower.handle_message(heartbeat))
        self.assertEqual(leader.commit_index, 0)
        self.assertEqual(self.applied, [])

        # Once B really stores the entry, it commits.
        leader.handle_message(follower.handle_message(wire.last_append_to("B")))
        self.assertEqual(follower.log.get(2).command, "new")
        self.assertEqual(leader.commit_index, 2)
        self.assertEqual(self.applied, [(1, "x"), (2, "new")])

    def test_partial_batch_keeps_a_matching_tail_uncounted(self):
        # B already stores the first entries of the leader's log, then diverges.
        leader, wire = self._elect_leader(
            [(1, "x"), (2, "y"), (2, "z")], max_entries_per_rpc=1)
        follower, _ = self._node("B", [(1, "x"), (2, "y"), (1, "stale"), (1, "stale")])
        leader.submit("new")
        leader._next_index["B"] = 2
        leader._replicate_to("B")  # carries only "y"
        leader.handle_message(follower.handle_message(wire.last_append_to("B")))
        self.assertEqual(leader.status()["match_index"]["B"], 2)
        self.assertEqual(leader.commit_index, 0)


if __name__ == "__main__":
    unittest.main()
