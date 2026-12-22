#!/usr/bin/env python3
"""Check paired measurements and print a table. Only SVG export needs Matplotlib."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import math
from pathlib import Path
from statistics import mean, median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.trials import MODES, ROUNDS, TRIAL_MODES, TRIALS, base_mode, configured

PARSERS = {
    "beast": "Boost.Beast", "picohttpparser": "picohttpparser", "fix": "hffix", "itch": "CppTrader", "hpack": "nghttp2",
    "qpack": "nghttp3", "gzip": "zlib", "libcsv": "libcsv", "libyaml": "libyaml",
    "pugixml": "pugixml", "cjson": "cJSON", "parson": "Parson", "picojson": "picojson",
    "json11": "json11", "jansson": "Jansson", "boost-json": "Boost.JSON",
    "cmake": "CMake", "graphviz": "Graphviz", "jq": "jq", "libconfig": "libconfig",
}
MODE_NAMES = {
    "O2": "-O2",
    "error": "ErrorHeuristic",
    "inline-v1": "ParserInlineV1",
    "inline-v2": "ParserInlineV2",
    "transition-split": "TransitionSplit",
    "PGO": "PGO",
}
SPLIT_PAIRS = {"transition-split+inline-v1", "transition-split+inline-v2"}
INTEL_MODES = {"O2", "error", "inline-v1", "inline-v2", "transition-split", "PGO"} | SPLIT_PAIRS


def setting(mode):
    if mode.startswith("inline-"):
        budget, divisor = mode.split("-b")[1].split("-f") if "-b" in mode else ("3000", "8")
        return f"{budget} · 1/{divisor}"
    weight = int(mode.split("-w")[1]) if "-w" in mode else 2000
    if mode.startswith("transition-split"):
        return f"{weight}:1 · {weight // 2}:1"
    return f"1:{weight}"


def label(mode):
    return " + ".join(MODE_NAMES[part] for part in base_mode(mode).split("+"))


def trial_label(mode):
    if mode == "PGO":
        return mode
    base = next(base for base, group in TRIALS.items() if mode in group)
    return f"{MODE_NAMES[base]}\n{setting(mode)}"


def trial_settings():
    return {base: {mode: setting(mode) for mode in group} for base, group in TRIALS.items()}


def selected(names, values):
    """Select one setting per pass from train only, preferring defaults on ties."""
    def score(mode):
        return mean(values[name, mode]["train"] for name in names)
    return [max(group, key=score) for group in TRIALS.values()]


def valid_design(modes, rounds):
    # Older series used two full rotations. The early Intel exports omit
    # configurations that ran both versions of the inliner in one build.
    if rounds == 12:
        return modes == SPLIT_PAIRS | {"PGO"}
    if rounds == 20:
        # Older exports also omitted TransitionSplit + ParserInlineV1.
        return modes in (INTEL_MODES, INTEL_MODES - {"transition-split+inline-v1"})
    if rounds in (22, 24):
        previous = set(MODES[1:]) - {"error+inline-v1", "error+transition-split+inline-v1"}
        if rounds == 22:
            previous.remove("transition-split+inline-v1")
        return modes == previous
    return modes == set(MODES[1:]) and rounds in (2 * len(MODES), ROUNDS)


def summarize(path, *, samples_out=None):
    settings = {}
    groups = defaultdict(dict)
    binaries = {}
    inputs = {}
    controls = {}
    positions = defaultdict(Counter)
    machines = set()
    with gzip.open(path, "rt", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            machines.add((row.get("cpu_model", ""), row.get("architecture", "")))
            name, split, cpu = row["bench"], row["input"], int(row["cpu"])
            mode = row["mode"]
            key = name, split, cpu, int(row["round"])
            if name not in PARSERS or split not in ("train", "a", "b") or base_mode(mode) not in MODES:
                raise ValueError(f"unknown parser, input or mode: {key}, {mode}")
            ms = float(row["ms"])
            if mode in groups[key] or not math.isfinite(ms) or ms <= 0:
                raise ValueError(f"duplicate or invalid timing: {key}, {mode}")
            if inputs.setdefault((name, split), row["input_sha256"]) != row["input_sha256"]:
                raise ValueError(f"input changed: {name}/{split}")
            binary = row["binary_sha256"], int(row["bytes"])
            if binaries.setdefault((name, mode), binary) != binary:
                raise ValueError(f"binary changed: {name}, {mode}")
            control = int(row["repeats"]), row["control"]
            if control[0] <= 0 or not control[1] or controls.setdefault(key[:3], control) != control:
                raise ValueError(f"mismatched controls: {key}, {mode}")
            groups[key][mode] = row
            positions[name, split, cpu, mode][int(row["position"])] += 1

    tuning = any(split == "train" for _, split in inputs)
    splits = ("train", "a", "b") if tuning else ("a", "b")
    names = [name for name in PARSERS if any((name, split) in inputs for split in splits)]
    observed = {mode for _, mode in binaries}
    if tuning:
        modes = list(TRIAL_MODES[1:])
    else:
        for mode in observed:
            for part in mode.split("+"):
                if settings.setdefault(base_mode(part), part) != part:
                    raise ValueError(f"inconsistent pass settings: {mode}")
        order = configured(MODES[1:], [settings.get(k, k) for k in TRIALS])
        modes = [m for m in order if m in observed]
    cpus = {key[2] for key in groups}
    if not names or not modes or len(cpus) != 2:
        raise ValueError("expected measurements on two CPUs")
    if len(machines) != 1:
        raise ValueError("CPU model or architecture changed within the run")
    rounds = max(key[3] for key in groups)
    if tuning:
        if observed != set(TRIAL_MODES) or rounds not in (len(TRIAL_MODES), ROUNDS):
            raise ValueError("unexpected trial settings or round count")
    elif not valid_design(set(map(base_mode, modes)), rounds):
        raise ValueError("unexpected set of modes or round count")
    # Legacy exports omitted some modes but retained their original positions.
    width = len(observed) if tuning or rounds == ROUNDS else rounds // 2
    full, extra = divmod(rounds, width)
    expected = [full] * (width - extra) + [full + 1] * extra
    if (len(groups) != len(names) * len(splits) * len(cpus) * rounds
            or any(set(v) != set(range(1, width + 1)) or sorted(v.values()) != expected
                   for v in positions.values())):
        raise ValueError("incomplete or unbalanced series")
    for name in names:
        if len({inputs[name, split] for split in splits}) != len(splits):
            raise ValueError(f"{name}: duplicate input SHA-256")

    paired = defaultdict(list)
    for (name, split, cpu, index), group in groups.items():
        key = name, split, cpu, index
        if set(group) != {"O3", *modes} or not 1 <= index <= rounds:
            raise ValueError(f"incomplete round: {key}")
        if len({int(row["position"]) for row in group.values()}) != len(group):
            raise ValueError(f"duplicate position: {key}")
        ref = group["O3"]
        for mode, row in group.items():
            if mode != "O3":
                paired[name, mode, split, cpu].append(100 * (float(ref["ms"]) / float(row["ms"]) - 1))

    if samples_out is not None:
        samples_out.update(paired)

    values = {}
    for name in names:
        for mode in modes:
            samples = {split: [median(paired[name, mode, split, cpu]) for cpu in cpus]
                       for split in ("a", "b")}
            medians = samples["a"] + samples["b"]
            size = 100 * (binaries[name, mode][1] / binaries[name, "O3"][1] - 1)
            values[name, mode] = {"a": mean(samples["a"]), "b": mean(samples["b"]),
                                  "mean": mean(medians), "worst": min(medians), "size": size}
        if tuning:
            # Pool replicas of identical executables within a pass on train.
            # Keep both held-out inputs unchanged, including timing noise.
            for group in TRIALS.values():
                scores = defaultdict(list)
                for mode in group:
                    for cpu in cpus:
                        scores[binaries[name, mode]].append(median(paired[name, mode, "train", cpu]))
                for mode in group:
                    binary = binaries[name, mode]
                    values[name, mode]["train"] = (0.0 if binary == binaries[name, "O3"]
                                                   else mean(scores[binary]))
    return names, modes, values, machines.pop()


def fmt(number):
    return f"{number:+.2f}" if abs(number) >= 0.005 else "0.00"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path, nargs="?", help="compressed CSV, defaults to the Intel data")
    cli.add_argument("--metric", choices=("mean", "inputs", "worst", "size", "train"), default="mean",
                     help="speedup averaged over both inputs, per input, worst input/CPU, ELF size change, or selection scores")
    cli.add_argument("--all-trials", action="store_true", help="show all settings on the two test inputs")
    cli.add_argument("--svg", type=Path, metavar="FILE.svg",
                     help="plot mean speedup in Russian (FILE.svg) and English (FILE.en.svg) with Matplotlib 3.6+")
    args = cli.parse_args()
    if args.svg and args.metric != "mean":
        cli.error("--svg plots mean speedup only, omit --metric")
    if args.svg:
        try:
            from heatmap import draw, draw_trials
        except ModuleNotFoundError as error:
            if error.name != "matplotlib":
                raise
            cli.error("--svg requires Matplotlib 3.6 or newer")
    try:
        path = args.file or Path(__file__).with_name("intel.csv.gz")
        names, modes, values, machine = summarize(path)
        tuning = "train" in values[names[0], modes[0]]
        if tuning:
            winners = selected(names, values)
            if args.metric == "train":
                modes = [m for m in modes if m != "PGO"]
            elif not args.all_trials:
                modes = [*winners, "PGO"]
            labels = [trial_label(m) for m in modes]
        else:
            if args.metric == "train" or args.all_trials:
                cli.error("this option requires a --tune series")
            labels = [label(mode) for mode in modes]
        keys = ("a", "b") if args.metric == "inputs" else (args.metric,)
        rows = []
        for name in names:
            for key in keys:
                row_name = PARSERS[name] if args.metric != "inputs" else f"{PARSERS[name]} / {key}"
                rows.append((row_name, [values[name, mode][key] for mode in modes]))
    except (ValueError, KeyError, OSError, EOFError) as error:
        cli.error(str(error))
    rows.append(("Mean", [mean(column) for column in zip(*(row for _, row in rows))]))
    metric = {
        "mean": "Mean speedup over -O3, % (a and b)",
        "inputs": "Parser / input · speedup over -O3, %",
        "worst": "Lowest median speedup over -O3, %",
        "size": "ELF size change from -O3, %",
        "train": "Selection score on train, %",
    }[args.metric]
    print(f"| {metric} | " + " | ".join(" ".join(label.splitlines()) for label in labels) + " |")
    print("|---|" + "---:|" * len(labels))
    for row_name, numbers in rows:
        print(f"| {row_name} | " + " | ".join(map(fmt, numbers)) + " |")
    if args.svg:
        if not tuning and len(modes) == len(MODES) - 1:
            for combined in (False, True):
                indices = [i for i, m in enumerate(modes) if ("+" in m) == combined or m == "PGO"]
                target = args.svg.with_name(args.svg.stem + "-mixes.svg") if combined else args.svg
                draw(target, machine, [labels[i] for i in indices],
                     [(name, [numbers[i] for i in indices]) for name, numbers in rows])
        else:
            draw(args.svg, machine, labels, rows)
        if tuning:
            draw_trials(args.svg, machine, names, values, winners, trial_settings(), MODE_NAMES)


if __name__ == "__main__":
    main()
