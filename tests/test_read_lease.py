"""Lease-based read check: only a leader with majority contact serves."""

import unittest

from tests.cluster import Cluster


class TestReadLease(unittest.TestCase):
    def test_leader_with_majority_can_serve_read(self):
        cluster = Cluster(["n1", "n2", "n3"])
        cluster.run_until(lambda: len(cluster.leaders()) == 1)
        leader = cluster.leader()
        self.assertFalse(leader.can_serve_read())
        index = leader.submit('current-term write')
        self.assertTrue(cluster.run_until(lambda: leader.commit_index >= index))
        for _ in range(100):
            cluster.step()
        self.assertTrue(leader.can_serve_read())
        follower = next(n for n in cluster.nodes.values() if n.id != leader.id)
        self.assertFalse(follower.can_serve_read())

    def test_previous_term_commit_does_not_enable_reads(self):
        cluster = Cluster(["n1", "n2", "n3"])
        self.assertTrue(cluster.run_until(lambda: len(cluster.leaders()) == 1))
        old = cluster.leader()
        index = old.submit("old-term write")
        self.assertTrue(cluster.run_until(
            lambda: all(n.commit_index >= index for n in cluster.nodes.values())
        ))
        cluster.transport.partition(old.id)
        self.assertTrue(cluster.run_until(
            lambda: any(n.id != old.id for n in cluster.leaders())
        ))
        new = next(n for n in cluster.leaders() if n.id != old.id)
        self.assertGreater(new.current_term, new.log.term_at(new.commit_index))
        self.assertFalse(new.can_serve_read())
        index = new.submit("new-term write")
        self.assertTrue(cluster.run_until(lambda: new.commit_index >= index))
        self.assertTrue(new.can_serve_read())

    def test_partitioned_leader_cannot_serve_read(self):
        cluster = Cluster(["n1", "n2", "n3"])
        cluster.run_until(lambda: len(cluster.leaders()) == 1)
        leader = cluster.leader()
        index = leader.submit("current-term write")
        self.assertTrue(cluster.run_until(lambda: leader.commit_index >= index))
        self.assertTrue(leader.can_serve_read())
        cluster.transport.partition(leader.id)
        for _ in range(200):
            cluster.step()
        self.assertFalse(leader.can_serve_read())

    def test_single_node_can_serve_read(self):
        cluster = Cluster(["only"])
        cluster.run_until(lambda: len(cluster.leaders()) == 1)
        leader = cluster.nodes["only"]
        self.assertFalse(leader.can_serve_read())
        leader.submit("current-term write")
        self.assertTrue(leader.can_serve_read())


if __name__ == "__main__":
    unittest.main()
