import unittest
import agent


class SampleVotesTests(unittest.TestCase):
    def setUp(self):
        agent.cave_sample_vote.cache_clear()
        self.addCleanup(agent.cave_sample_vote.cache_clear)

    def test_changed_deciding_sample_and_empty_vote(self):
        rock = bytes(agent.CAVE_ROCKS["stone"])
        empty = bytes(3)
        partial = rock + rock + empty + empty
        self.assertIsNone(agent.cave_sample_vote(partial + empty))
        self.assertEqual(agent.cave_sample_vote(partial + rock), "stone")
        self.assertIsNone(agent.cave_sample_vote(partial + empty))
        self.assertEqual(agent.cave_sample_vote.cache_info().hits, 1)

    def test_first_two_probes_keep_their_order(self):
        rock = bytes(agent.CAVE_ROCKS["stone"])
        iron = bytes(agent.CAVE_ROCKS["iron"])
        tail = iron + iron + rock
        self.assertIsNone(agent.cave_sample_vote(rock + iron + tail))
        self.assertEqual(agent.cave_sample_vote(iron + rock + tail), "iron")

    def test_eviction_recomputes_from_the_same_samples(self):
        rock = bytes(agent.CAVE_ROCKS["stone"]) * 5
        self.assertEqual(agent.cave_sample_vote(rock), "stone")
        for index in range(600):
            agent.cave_sample_vote(index.to_bytes(15, "big"))
        info = agent.cave_sample_vote.cache_info()
        self.assertEqual(info.currsize, 512)
        self.assertEqual(agent.cave_sample_vote(rock), "stone")
        self.assertEqual(agent.cave_sample_vote.cache_info().misses, info.misses + 1)
