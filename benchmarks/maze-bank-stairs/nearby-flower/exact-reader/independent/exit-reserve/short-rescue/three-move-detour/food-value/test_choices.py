"""Exercise the score and charge boundaries in the materialized contest agent."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent


class FlowerValue(unittest.TestCase):
    def test_charge_window(self):
        self.assertEqual([agent.flower_outvalues_stairs(11, 10, c) for c in (1, 2, 6, 7, 8)],
                         [False, True, True, True, False])

    def test_score_factors(self):
        for floor, nutrients, expected in ((11, 10, True), (10, 10, False), (9, 10, False),
                                          (72, 96, False), (53, 79, False), (65, 97, False), (1, 0, False)):
            with self.subTest(floor=floor, nutrients=nutrients):
                self.assertEqual(agent.flower_outvalues_stairs(floor, nutrients, 6), expected)


if __name__ == "__main__":
    runtime = Path(sys.argv.pop(1)).resolve()
    sys.path.insert(0, str(runtime))
    import agent
    assert Path(agent.__file__).resolve() == runtime / "agent.py"
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == json.loads(
        (HERE / "identity.json").read_bytes())["agent_sha256"]
    unittest.main()
