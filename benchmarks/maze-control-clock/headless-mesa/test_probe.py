import unittest

from compare import check_probe


class RendererEvidence(unittest.TestCase):
    def check(self, renderer, game_renderer, *, checksum="binary", seconds=2):
        actual = {"architecture": "x86_64", "browser": "148", "renderer": renderer,
                  "wall_s": seconds, "browser_sha256": checksum}
        probe = {"workflow_run": "test", "stock": actual, "mesa": actual}
        game = {"browser": "148", "renderer": game_renderer}
        machine = {"browser_sha256": "binary"}
        result = {"arch": "x86_64", "runs": {"stock": game, "mesa": game},
                  "machines": {"stock": machine, "mesa": machine}}
        return check_probe(probe, result)["profiles"]["mesa"]

    def test_fallback_is_observed_even_with_mesa_packages(self):
        row = self.check("ANGLE SwiftShader", "ANGLE SwiftShader")
        self.assertTrue(row["passed_probe_rule"])

    def test_neither_unknown_family_nor_changed_binary_can_match(self):
        self.assertFalse(self.check(None, None)["matches_game"])
        self.assertFalse(self.check("ANGLE llvmpipe", "ANGLE SwiftShader")["matches_game"])
        self.assertFalse(self.check("ANGLE llvmpipe", "ANGLE llvmpipe", checksum="other")["matches_game"])

    def test_correct_but_slow_report_misses_its_target(self):
        row = self.check("ANGLE llvmpipe", "ANGLE llvmpipe", seconds=30.01)
        self.assertTrue(row["matches_game"])
        self.assertFalse(row["passed_probe_rule"])


if __name__ == "__main__":
    unittest.main()
