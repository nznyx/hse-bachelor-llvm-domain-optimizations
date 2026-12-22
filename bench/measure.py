"""Measure a fixed set of variants in balanced, paired rounds on Linux."""
import csv
import gzip
from hashlib import sha256
import math
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys

from bench.trials import TRIAL_MODES
from datasets.prepare import INPUTS, dataset_for

MODES = (
    "O3", "O2", "error", "inline-v1", "inline-v2", "transition-split",
    "transition-split+inline-v1", "transition-split+inline-v2",
    "error+inline-v2", "error+transition-split",
    "error+transition-split+inline-v2", "PGO",
)


def replay(binary, data, repeats):
    output = subprocess.check_output([binary, str(repeats), data], text=True)
    ms, *control = output.split()
    if not control or not math.isfinite(float(ms)) or float(ms) <= 0:
        raise ValueError(f"{binary}: invalid result {output!r}")
    return float(ms), " ".join(control)


def cpu_model():
    # On ARM, lscpu can decode the model even when /proc/cpuinfo only lists IDs.
    try:
        info = subprocess.check_output(["lscpu"], env={**os.environ, "LC_ALL": "C"}, text=True)
    except (OSError, subprocess.CalledProcessError):
        info = Path("/proc/cpuinfo").read_text()
    models = set()
    for line in info.splitlines():
        key, _, value = line.partition(":")
        if key.strip().lower() == "model name":
            models.add(" ".join(value.split()))
    if len(models) != 1 or "-" in models:
        return ""
    return models.pop()


def measure(bindir, parsers, cpus, output, *, tune=False):
    modes = TRIAL_MODES if tune else MODES
    splits = ("train", "a", "b") if tune else ("a", "b")
    rotations, target_ms = (1, 10) if tune else (2, 50)
    model, architecture = cpu_model(), os.uname().machine
    output.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(output, "xt", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("bench", "input", "cpu", "round", "position", "mode", "repeats",
                         "ms", "control", "input_sha256", "binary_sha256", "bytes",
                         "cpu_model", "architecture"))
        for cpu in cpus:
            os.sched_setaffinity(0, {cpu})
            rng = random.Random(20261203 + cpu)
            for name in parsers:
                print(f"CPU {cpu}, {name}", file=sys.stderr, flush=True)
                binaries = {mode: bindir / name / mode for mode in modes}
                hashes = {mode: sha256(path.read_bytes()).hexdigest() for mode, path in binaries.items()}
                for split in splits:
                    data = INPUTS / dataset_for(name) / split
                    digest = sha256(data.read_bytes()).hexdigest()
                    pilot = median(replay(binaries["O3"], data, 8)[0] for _ in range(3))
                    repeats = max(1, math.ceil(8 * target_ms / pilot))
                    _, expected = replay(binaries["O3"], data, repeats)
                    # Each rotation puts every mode in each position once.
                    for index in range(rotations * len(modes)):
                        offset = index % len(modes)
                        if not offset:
                            order = list(modes)
                            rng.shuffle(order)
                        for pos, mode in enumerate(order[offset:] + order[:offset], 1):
                            binary = binaries[mode]
                            ms, control = replay(binary, data, repeats)
                            if control != expected:
                                raise ValueError(f"{name}/{split}, {mode}: {control} != {expected}")
                            writer.writerow((name, split, cpu, index + 1, pos, mode, repeats, ms,
                                             control, digest, hashes[mode], binary.stat().st_size,
                                             model, architecture))
                    file.flush()
