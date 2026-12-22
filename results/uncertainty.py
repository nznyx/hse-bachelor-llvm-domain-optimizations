"""Paired bootstrap of the measured rounds, conditional on the parsers, inputs and cores."""
import argparse
from pathlib import Path
from statistics import mean

import numpy as np

import report


def bootstrap(paired, names, modes, draws=10000):
    """Each resampled round retains its O3 reference and all its variants."""
    rng = np.random.default_rng(20261222)
    cpus = sorted({key[3] for key in paired})
    averages = np.zeros((draws, len(modes)))
    for name in names:
        for split in ("a", "b"):
            for cpu in cpus:
                block = np.array([paired[name, mode, split, cpu] for mode in modes])
                rounds = block.shape[1]
                indices = rng.integers(rounds, size=(draws, rounds))
                for i, samples in enumerate(block):
                    averages[:, i] += np.median(samples[indices], axis=1, overwrite_input=True)
    return averages / (len(names) * 2 * len(cpus))


def summarize(path):
    paired = {}
    names, modes, values, _ = report.summarize(path, samples_out=paired)
    if "train" in values[names[0], modes[0]]:
        modes = [*report.selected(names, values), "PGO"]
    samples = bootstrap(paired, names, modes)
    bounds = np.percentile(samples, (2.5, 97.5), axis=0).T
    return names, modes, values, dict(zip(modes, bounds))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path, nargs="?", default=Path(__file__).with_name("intel.csv.gz"))
    names, modes, values, bounds = summarize(cli.parse_args().file)
    print("mode | mean, % | 95% CI")
    for mode in modes:
        avg = mean(values[name, mode]["mean"] for name in names)
        low, high = bounds[mode]
        print(f"{mode} | {avg:+.2f} | [{low:+.2f}, {high:+.2f}]")
