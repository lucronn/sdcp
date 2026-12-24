from types import SimpleNamespace
import unittest

from agent import FailedRoadApproaches, reachable_retry_refill


class RememberedRoadTests(unittest.TestCase):
    car = (100, 160, .4)
    marks = ((90, 100, 98, 108), (130, 60, 138, 68))

    def packet(self, frame, ok=True, program=()):
        return SimpleNamespace(frame=frame, info={"grid_frames": 4}, program=program,
                               last_action={"ok": ok})

    def drive(self, memory, frame, **options):
        return memory.observe(self.packet(frame, **options), self.car, self.marks, 6)

    def learned(self):
        memory = FailedRoadApproaches()
        self.assertFalse(self.drive(memory, 4))
        self.assertFalse(self.drive(memory, 8))
        memory.finish(self.packet(12), True)
        return memory

    def test_confirmed_result_and_two_successive_pictures_required(self):
        memory = self.learned()
        self.assertFalse(self.drive(memory, 40))
        self.assertTrue(self.drive(memory, 44))
        for confirmed, at in ((False, 12), (True, 16)):
            fresh = FailedRoadApproaches()
            self.drive(fresh, 4)
            self.drive(fresh, 8)
            fresh.finish(self.packet(at), confirmed)
            self.assertFalse(fresh.losses)

    def test_gap_refusal_missing_car_and_changed_committed_motion_break_match(self):
        memory = self.learned()
        self.drive(memory, 40)
        self.assertFalse(self.drive(memory, 48))
        self.assertFalse(self.drive(memory, 52, ok=False))
        self.assertFalse(self.drive(memory, 56))
        self.assertFalse(memory.observe(self.packet(60), None, self.marks, 6))
        self.assertFalse(self.drive(memory, 64))
        right = [{"start_frame": 68, "end_frame": 72, "keys": ["ArrowRight"]}]
        self.assertFalse(self.drive(memory, 68, program=right))

    def test_history_and_completed_lives_stay_bounded(self):
        memory = FailedRoadApproaches()
        for life in range(6):
            start = 1000*life
            for frame in range(start+4,start+160,4):
                self.drive(memory, frame)
            self.assertEqual(len(memory.recent), 16)
            memory.finish(self.packet(start+160), True)
        self.assertEqual(len(memory.losses), 3)

    def test_refill_must_be_visible_at_arrival_and_every_cell_clear(self):
        shifts = [4, 5, 6, 7]
        safe = {15: 0, 14: 0, 13: 0}
        for column in (1, 7):
            refill = {13: 1 << column}
            self.assertTrue(reachable_retry_refill(column, 4, 20, shifts, safe, refill))
            self.assertFalse(reachable_retry_refill(column, 4, 20, shifts, {15:0}, refill))
            self.assertFalse(reachable_retry_refill(column, 4, 20, shifts, safe, {14:1 << column}))
            self.assertFalse(reachable_retry_refill(column, 4, 20, shifts, {**safe,13:1 << column}, refill))
