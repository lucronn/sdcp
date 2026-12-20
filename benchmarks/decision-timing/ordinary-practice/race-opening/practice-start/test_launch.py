"""An input time is meaningful only on the same clock and notebook session."""

import unittest

from check import HERE, observed, read


class LaunchClockTest(unittest.TestCase):
    def setUp(self):
        self.folder = HERE / "linux"
        self.launch = read(self.folder / "launches.json")["01-control"]
        self.hashes = {"control": self.launch["runner"]}

    def test_different_host_clock_is_rejected(self):
        launch = dict(self.launch, clock="another system clock")
        with self.assertRaises(AssertionError):
            observed(self.folder, "01-control", launch, self.hashes)

    def test_receipt_from_another_process_is_rejected(self):
        clock = dict(self.launch["profile_clock"], session="different notebook session")
        launch = dict(self.launch, profile_clock=clock)
        with self.assertRaises(AssertionError):
            observed(self.folder, "01-control", launch, self.hashes)

    def test_launch_after_the_game_has_finished_is_rejected(self):
        launch = dict(self.launch, start_ns=self.launch["end_ns"])
        with self.assertRaises(AssertionError):
            observed(self.folder, "01-control", launch, self.hashes)
