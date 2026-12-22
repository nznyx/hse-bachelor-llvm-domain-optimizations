"""Exercise selection on a balanced run where train and the test files disagree."""
import csv
import gzip
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.trials import TRIAL_MODES
from results.report import selected, summarize


def samples():
    for split in ("train", "a", "b"):
        for cpu in (1, 3):
            for index in range(len(TRIAL_MODES)):
                for pos, mode in enumerate(TRIAL_MODES[index:] + TRIAL_MODES[:index], 1):
                    ms = 100
                    if mode == "error-w10":
                        ms = {"train": 50, "a": 200, "b": 100}[split]
                    if mode == "error-w100" and split != "train":
                        ms = 25
                    yield dict(bench="jq", input=split, cpu=cpu, round=index + 1,
                               position=pos, mode=mode, repeats=10, control="30", ms=ms,
                               input_sha256=split, binary_sha256=mode, bytes=42)


def read(rows):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "trials.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        names, _, data, _ = summarize(path)
        return selected(names, data), data


class TrialTests(unittest.TestCase):
    def test_select_only_on_train_and_report_both_inputs(self):
        winners, data = read(list(samples()))
        self.assertEqual(winners, ["error-w10", "inline-v1", "inline-v2", "transition-split"])
        result = data["jq", "error-w10"]
        self.assertEqual([result[k] for k in ("train", "a", "b", "mean")], [100, -50, 0, -25])
        self.assertEqual(data["jq", "error-w100"]["mean"], 300)

    def test_identical_executables_share_train_score_only(self):
        rows = list(samples())
        for row in rows:
            if row["mode"] == "error-w10":
                row["binary_sha256"] = "error"
        winners, data = read(rows)
        self.assertEqual(winners[0], "error")
        self.assertEqual(data["jq", "error"]["train"], 50)
        self.assertEqual(data["jq", "error-w10"]["mean"], -25)

    def test_reject_reused_training_input(self):
        rows = list(samples())
        for row in rows:
            if row["input"] == "a":
                row["input_sha256"] = "train"
        with self.assertRaisesRegex(ValueError, "duplicate input"):
            read(rows)


if __name__ == "__main__":
    unittest.main()
