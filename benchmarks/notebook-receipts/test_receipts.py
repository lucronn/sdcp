"""Check accepted, ambiguous and explicitly rejected action feedback."""
import unittest

from action_receipt import applied


class ReceiptTests(unittest.TestCase):
    def test_valid(self):
        for tool in ("click", "press_key"):
            for run in range(5, 9):
                for received in range(run, 9):
                    receipt = dict(tool=tool, ok=True, run_frame=run, received_frame=received, frame=8)
                    self.assertTrue(applied(receipt, tool, 4, 8))

    def test_rejected(self):
        receipt = dict(tool="click", ok=True, run_frame=5, received_frame=6, frame=8)
        for key in receipt:
            with self.subTest(missing=key):
                self.assertFalse(applied({k: v for k, v in receipt.items() if k != key}, "click", 4, 8))
        for override in (
            dict(tool="press_key"), dict(ok=False), dict(ok=1), dict(frame=12),
            dict(dropped=True), dict(replaced=True), dict(notice="late"), dict(error="refused"),
            dict(run_frame=4), dict(received_frame=4), dict(received_frame=9),
            dict(run_frame=5.0), dict(received_frame=6.0),
        ):
            with self.subTest(override=override):
                self.assertFalse(applied(receipt | override, "click", 4, 8))


if __name__ == "__main__":
    unittest.main()
