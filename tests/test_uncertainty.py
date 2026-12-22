"""Check pairing and equal input weights in the bootstrap."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "results"))
from uncertainty import bootstrap


class BootstrapTests(unittest.TestCase):
    def test_rounds_stay_paired_and_inputs_are_equal_weight(self):
        paired = {}
        for cpu in (1, 3):
            for split, shift in (("train", 1000), ("a", -10), ("b", 10)):
                paired["jq", "left", split, cpu] = [shift + x for x in (-1, 0, 1)]
                paired["jq", "right", split, cpu] = [shift - x for x in (-1, 0, 1)]
        samples = bootstrap(paired, ["jq"], ["left", "right"], draws=100)
        self.assertTrue((samples[:, 0] == -samples[:, 1]).all())
        self.assertGreater(samples[:, 0].std(), 0)
        self.assertLessEqual(abs(samples).max(), 1)


if __name__ == "__main__":
    unittest.main()
