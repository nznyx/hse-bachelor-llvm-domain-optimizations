"""Exercise selection on a balanced run where train and the test files disagree."""
import csv
import gzip
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.trials import MODES, TRIAL_MODES, configured
from results.report import selected, summarize


def samples():
    for split in ("train", "a", "b"):
        for cpu in (1, 3):
            for index in range(50):
                start = index % len(TRIAL_MODES)
                for pos, mode in enumerate(TRIAL_MODES[start:] + TRIAL_MODES[:start], 1):
                    ms = 100
                    if mode == "error-w10":
                        ms = {"train": 50, "a": 200, "b": 100}[split]
                    if mode == "error-w100" and split != "train":
                        ms = 25
                    yield dict(bench="jq", input=split, cpu=cpu, round=index + 1,
                               position=pos, mode=mode, repeats=10, control="30", ms=ms,
                               input_sha256=split, binary_sha256=mode, bytes=42)


def read_run(rows):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "measurements.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        return summarize(path)


def read(rows):
    names, _, data, _ = read_run(rows)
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

    def test_combined_modes_keep_the_selected_settings(self):
        winners = ["error-w10", "inline-v1-b1500-f8", "inline-v2-b3000-f16", "transition-split-w100"]
        modes = configured(MODES, winners)
        self.assertIn("error-w10+transition-split-w100+inline-v2-b3000-f16", modes)
        self.assertIn("transition-split-w100+inline-v1-b1500-f8", modes)
        self.assertFalse(any("inline-v1" in m and "inline-v2" in m for m in modes))
        rows = []
        template = next(samples())
        for split in ("a", "b"):
            for cpu in (1, 3):
                for i in range(50):
                    start = i % len(modes)
                    for pos, mode in enumerate(modes[start:] + modes[:start], 1):
                        rows.append(dict(template, input=split, input_sha256=split, cpu=cpu,
                                         round=i + 1, position=pos, mode=mode, binary_sha256=mode))
        self.assertEqual(read_run(rows)[1], list(modes[1:]))
        for row in rows:
            row["mode"] = row["mode"].replace("error-w10+", "error+")
        with self.assertRaisesRegex(ValueError, "inconsistent pass settings"):
            read_run(rows)

    def test_reject_incomplete_or_unbalanced_last_rotation(self):
        rows = list(samples())
        with self.assertRaisesRegex(ValueError, "round count"):
            read([row for row in rows if row["round"] < 50])
        # Repeat round 49 instead of rotating the order for the last round.
        for row in rows:
            if row["round"] == 50:
                row["position"] = row["position"] % len(TRIAL_MODES) + 1
        with self.assertRaisesRegex(ValueError, "unbalanced"):
            read(rows)

    def test_reject_reused_training_input(self):
        rows = list(samples())
        for row in rows:
            if row["input"] == "a":
                row["input_sha256"] = "train"
        with self.assertRaisesRegex(ValueError, "duplicate input"):
            read(rows)


if __name__ == "__main__":
    unittest.main()
