import unittest
from practice_grid import decision_grid


def rows(run=6, counted=8, latency=0.155, end=12, fps=20, **changes):
    receipt = dict(
        frame=end,
        tool="skip",
        ok=True,
        run_frame=run,
        received_frame=counted,
        wall_latency_s=latency,
    )
    receipt.update(changes)
    return [
        dict(frame=4, grid_frames=4, fps=fps, tool="skip"),
        dict(frame=end, grid_frames=4, fps=fps, previous=receipt),
    ]


class GridReceipts(unittest.TestCase):
    def one(self, **changes):
        return decision_grid(rows(**changes))["gap_receipts"][0]

    def test_one_frame_ahead_shortens_wall_budget(self):
        r = self.one()
        self.assertEqual(
            (r["already_rendered"], r["wall_clock_only"], r["unresolved"]), (0, 1, 0)
        )
        self.assertEqual(r["handout_frame_range"], [5, 5])
        self.assertEqual(r["wall_limit_ms_range"], [150, 150])

    def test_render_wall_and_unexplained_tail(self):
        r = self.one(run=9, counted=14, end=20, latency=0.455)
        self.assertEqual(
            (r["already_rendered"], r["wall_clock_only"], r["unresolved"]), (1, 1, 1)
        )

    def test_rendered_alone_does_not_establish_handoff(self):
        r = self.one(run=8, counted=8, latency=None)
        self.assertEqual(r["already_rendered"], 1)
        self.assertNotIn("handout_frame_range", r)

    def test_rounding_at_frame_edge_preserves_two_possible_handoffs(self):
        r = self.one(run=7, counted=8, latency=0.150)
        self.assertEqual(r["handout_frame_range"], [5, 6])
        self.assertEqual(r["wall_limit_ms_range"], [100, 150])

    def test_missing_fps_and_unavailable_wall_anchor(self):
        self.assertNotIn("wall_limit_ms_range", self.one(fps=None))
        self.assertEqual(self.one(fps=None)["wall_clock_only"], 1)
        self.assertEqual(self.one(latency=None)["unresolved"], 1)
        self.assertEqual(self.one(latency=float("nan"))["unresolved"], 1)
        t = rows()
        t[1]["fps"] = 30
        self.assertNotIn("wall_limit_ms_range", decision_grid(t)["gap_receipts"][0])

    def test_broken_or_impossible_receipt(self):
        for kw in [
            dict(tool="other"),
            dict(ok=False),
            dict(notice="reload"),
            dict(error="failed"),
            dict(dropped=True),
            dict(replaced=True),
            dict(counted=12),
            dict(run=9, counted=8),
            dict(run=True),
            dict(run=3),
            dict(latency=2.0),
        ]:
            with self.subTest(kw=kw):
                self.assertEqual(self.one(**kw)["unresolved"], 1)

    def test_counts_uncapped_but_examples_are_bounded(self):
        t = [
            dict(frame=i * 12, grid_frames=4, fps=20, tool="skip", previous={})
            for i in range(12)
        ]
        r = decision_grid(t)
        self.assertEqual(r["missed_points"]["unresolved"], 22)
        self.assertEqual(len(r["gap_receipts"]), 8)
        self.assertIsNone(
            decision_grid([dict(frame=4, grid_frames=4), dict(frame=9, grid_frames=4)])
        )
