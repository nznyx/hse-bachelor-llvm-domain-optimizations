# How I measured speedup

[Русский](method.md) · [Results and raw data](README.en.md) · [Benchmarks](../bench/README.en.md) · [Datasets](../datasets/README.en.md)

I compare builds of the same parser on the same input. For cJSON, for instance, I time the parsing of `canada.json` with and without a pass. These numbers cannot tell you which JSON library is fastest.

## Experiments on x86-64

I used an Intel Core i7-8700 with LLVM 23.1.6. Each run was single-threaded. I used CPUs 2 and 4 for the main run and the repeat. I rebuilt all variants for the [parameter trials](trials.en.md) and used CPUs 1 and 3 on the same processor.

| Data | Builds compared with `-O3` | Rounds per input and core |
|---|---|---:|
| [Main experiment](intel.csv.gz) | `-O2`, individual passes, `TransitionSplit + ParserInlineV1`, `TransitionSplit + ParserInlineV2` and PGO | 20 |
| [Pass combinations](intel-mix.csv.gz) | `TransitionSplit + ParserInlineV1`, `TransitionSplit + ParserInlineV2` and PGO | 12 |
| [Parameter trials](intel-trials.csv.gz) | Alternative settings for each individual pass and PGO | 18 |

For the first two exports I kept the original round numbers and positions and omitted builds that ran both inlining passes together. The input and binary SHA-256 hashes match for the modes those two experiments share. I calculate each experiment’s results separately.

## Running the experiment

On Linux, choose two available CPUs on different cores. This example uses 1 and 3. The [Linux setup guide](../bench/README.en.md#on-linux) lists the build requirements.

```sh
lscpu -e=CPU,CORE,SOCKET
./run test all
./run measure all --cpus 1 3 --output build/timings.csv.gz
python3 results/report.py build/timings.csv.gz
```

For a single parser, replace `all` with its name, for example `jq`. The build uses two jobs by default. Set `JOBS` to change this. Timing is single-threaded. The [measurement script](../bench/measure.py) lists the available modes in `MODES`. If the output file already exists, choose another path.

Each CSV row records one invocation of a mode. It includes the parser, input, logical CPU number, round, position within the round, mode, repetition count, milliseconds, control value, SHA-256 hashes of the input and binary, and file size in bytes. The original Intel run also records the utilization of the sibling SMT thread in `sibling_busy_pct`.

`./run measure` saves the processor model (`cpu_model`) and architecture (`architecture`) in the same CSV. The plot reads its label from that file, so you can generate it on another machine. If Linux reports no model or lists several different models, the plot shows only the architecture.

## What changes between builds

The driver reads the file, passes the buffer to the parser, times the work and checks the result. I compile the [driver objects](../bench/Benchmark.cmake) once at `-O3` and reuse them across all modes. File I/O happens before the timer starts. The timed work includes parsing and consuming the result, such as iterating over HTTP fields or freeing a JSON tree.

For each mode I compile the parser into a [separate static library](../bench/variant/CMakeLists.txt) and link it with the same driver. I disable link-time optimization (LTO). For header-only libraries, a separate source file defines the boundary, as in [hffix](../bench/fix/parser.cpp) and [picojson](../bench/picojson/parser.cpp). The `DRIVER` and `PARSER` lists in each `bench/<parser>/CMakeLists.txt` show the exact split.

- **O3 and O2.** Only the library's optimization level changes.
- **Passes.** I add one `-fpass-plugin` flag per pass to `-O3 -g`. I use the name-based rule for `ErrorHeuristic` and leave `BEAST_ERRORS` off.
- **PGO.** I compile the library with `-fprofile-generate` and run the driver on `train` with 12 repetitions. Then I merge the counters with `llvm-profdata merge` and rebuild the library with `-O3 -fprofile-use`. The profile includes any parses the driver performs to validate its input. The test inputs `a` and `b` stay out of training.

The main experiment and the repeat used executables with debug sections. I now compile all variants with `-g` and pass `--strip-debug` to LLD at link time. I also updated [`ErrorHeuristic`](../passes/README.en.md) to read `#dbg_assign` and fixed the branch weights for call results after `mem2reg`. The [new series](intel-trials.csv.gz) uses this updated pass.

In the original experiment, the libcsv driver checked errors and alternative delimiters before starting the timer. Those calls may have affected its PGO profile. I removed them from the current driver.

## Reading the numbers

The procedure below describes a regular run. The [parameter trials](trials.en.md) use a shorter timing interval and one rotation. The speedup calculation on test inputs stays the same.

1. For each input and core I run the `-O3` binary three times with eight repetitions each. I use the median to choose a repetition count that will take about 50 ms for the baseline. All modes use the same count for that input and core.
2. In each round I run every build once. I shuffle the order, then rotate it. Over the entire series, every mode occupies each position twice. Before recording a time I check that the control values match `-O3`.
3. I compute the percentage speedup in each round as `100 × (t₀ / t − 1)`.
4. I take the median speedup across rounds for each input and core. The graph and the default table show the equally weighted mean of those medians.
5. The final row is the mean across parsers. Each parser carries equal weight. Only the displayed values are rounded.

For a closer look, `--metric inputs` lists each input separately and `--metric worst` reports the lowest median across all input and core pairs.

### Time and speed

`t₀` is the parsing time with `-O3` and `t` is the parsing time with the build under test. For a fixed amount of data, the fraction of the original time is `t / t₀` and the speed ratio is `t₀ / t`. Here is an example with a baseline time of 100 ms.

| Parsing time | Share of original time | Speed relative to `-O3` | Speedup |
|---:|---:|---:|---:|
| 125 ms | 125% | 0.8× | −20% |
| 100 ms | 100% | 1× | 0% |
| 50 ms | 50% | 2× | +100% |
| 40 ms | 40% | 2.5× | +150% |

### Checking the output

A control value helps catch changes in output. For instance, if a decoder skips the last field, the sum of field lengths may change. Matching sums alone cannot prove correctness. The [driver tests](../tests/benchmark.py) also check small examples with known answers and verify that the drivers reject malformed inputs.

## Summary by parser

I took the mean and median of the individual parser results in the main x86-64 experiment. Each program carries equal weight. The table-driven lexers are CMake, Graphviz, jq and libconfig.

| Mode | Mean speedup | Median speedup | Parsers gaining ≥ 3% on every input and core | ELF size with debug info |
|---|---:|---:|---:|---:|
| `-O2` | +0.57% | −0.21% | 1 | −1.18% |
| `ErrorHeuristic` | −0.05% | +0.03% | 0 | +0.01% |
| `ParserInlineV1` | +3.97% | +1.64% | 6 | +71.19% |
| `ParserInlineV2` | +3.88% | +2.01% | 5 | +60.25% |
| `TransitionSplit` | +8.01% | −0.01% | 4 | +1.41% |
| `TransitionSplit + ParserInlineV1` | +16.64% | +5.05% | 9 | +72.59% |
| `TransitionSplit + ParserInlineV2` | +13.76% | +4.43% | 8 | +61.66% |
| `PGO` | +8.31% | +7.18% | 11 | −1.33% |

I counted a parser in the fourth column if its lowest median reached +3%. I used this threshold for comparison and did not test for statistical significance. The last column shows the mean change in the size of the whole file relative to `-O3`. These numbers cannot tell us how much the machine code grew.

```sh
python3 results/report.py --metric worst
python3 results/report.py --metric size
```

Outside the lexer group, `TransitionSplit` and `-O3` produced byte-for-byte identical programs. Adding `TransitionSplit` to either inlining pass also left those files unchanged. I timed every mode separately, so even identical binaries show slight differences in timing.

## Heatmaps

The `--svg` option creates two plots with identical values. The command below saves the Russian version as [intel.svg](intel.svg) and the English version as [intel.en.svg](intel.en.svg). SVG export requires Matplotlib 3.6 or newer. Run these commands from the project root in a Python virtual environment.

```sh
python3 -m pip install "matplotlib>=3.6"
python3 results/report.py results/intel.csv.gz --svg results/intel.svg
```

[theme.py](theme.py) sets the built-in Matplotlib style `seaborn-v0_8-whitegrid` and the `RdBu` scale for all plots. To plot a new run, use `python3 results/report.py build/timings.csv.gz --svg build/timings.svg`.
