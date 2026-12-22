# How I measured speedup

[Русский](method.md) · [Results and raw data](README.en.md) · [Benchmarks](../bench/README.en.md) · [Datasets](../datasets/README.en.md)

I compare builds of the same parser on the same input. For cJSON, for instance, I time the parsing of `canada.json` with and without a pass. These numbers cannot tell you which JSON library is fastest.

## Experiments on x86-64

I ran each program on a single thread on an Intel Core i7-8700 with LLVM 23.1.6. I first [selected settings](trials.en.md) for each pass on `train`. I then built and timed individual passes and combinations with those settings. Each build uses at most one inlining policy because both versions can change the same call site.

| Log | Inputs | Logical CPUs | Rounds per input and core |
|---|---|---|---:|
| [Tuning](intel-trials.csv.gz) | `train`, `a`, `b` | 1 and 3 | 50 |
| [Comparison with -O3, -O2 and PGO](intel.csv.gz) | `a`, `b` | 1 and 3 | 50 |
| [Repeat on different cores](intel-mix.csv.gz) | `a`, `b` | 2 and 4 | 50 |

Each CSV row records the actual settings in `mode`. For example, `transition-split-w10+inline-v1` uses weights of 10:1 and 5:1 for `TransitionSplit` and the defaults for `ParserInlineV1`. The repeat keeps the inputs and binaries and changes the cores and run order. I report the two runs separately.

## Running the experiment

On Linux, choose two available CPUs on different cores. This example uses 1 and 3. The [Linux setup guide](../bench/README.en.md#on-linux) lists the build requirements.

```sh
lscpu -e=CPU,CORE,SOCKET
./run measure all --cpus 1 3 --tune
./run test all --trials build/trials.csv.gz
./run measure all --cpus 1 3 --trials build/trials.csv.gz
./run measure all --cpus 2 4 --trials build/trials.csv.gz --output build/repeat.csv.gz
python3 results/report.py build/timings.csv.gz
```

For a single parser, replace `all` with its name, for example `jq`. The build uses two jobs by default. Set `JOBS` to change this. Timing is single-threaded. [bench/trials.py](../bench/trials.py) defines the available modes. If the output file already exists, choose another path.

Each CSV row records one invocation of a mode. It includes the parser, input, logical CPU number, round, position within the round, mode, repetition count, milliseconds, control value, SHA-256 hashes of the input and binary, and file size in bytes.

`./run measure` saves the processor model (`cpu_model`) and architecture (`architecture`) in the same CSV. The plot reads its label from that file, so you can generate it on another machine. If Linux reports no model or lists several different models, the plot shows only the architecture.

## What changes between builds

The driver reads the file, passes the buffer to the parser, times the work and checks the result. I compile the [driver objects](../bench/Benchmark.cmake) once at `-O3` and reuse them across all modes. File I/O happens before the timer starts. The timed work includes parsing and consuming the result, such as iterating over HTTP fields or freeing a JSON tree.

For each mode I compile the parser into a [separate static library](../bench/variant/CMakeLists.txt) and link it with the same driver. I disable link-time optimization (LTO). For header-only libraries, a separate source file defines the boundary, as in [hffix](../bench/fix/parser.cpp) and [picojson](../bench/picojson/parser.cpp). The `DRIVER` and `PARSER` lists in each `bench/<parser>/CMakeLists.txt` show the exact split.

- **O3 and O2.** Only the library's optimization level changes.
- **Passes.** I add one `-fpass-plugin` flag per pass to `-O3 -g`. I use the name-based rule for `ErrorHeuristic` and leave `BEAST_ERRORS` off.
- **PGO.** I compile the library with `-fprofile-generate` and run the driver on `train` with 12 repetitions. Then I merge the counters with `llvm-profdata merge` and rebuild the library with `-O3 -fprofile-use`. The profile includes any parses the driver performs to validate its input. The test inputs `a` and `b` stay out of training.

I use `-g` in all builds so [ErrorHeuristic](../passes/README.en.md) can recover variable names. At link time I pass `--strip-debug` to LLD to remove debug sections.

## Reading the numbers

I time each build in 50 separate runs per parser, input and core. The number of parses per run depends on the file size and parser speed.

1. For each input and core I run the `-O3` binary three times with eight repetitions each. I use the median to choose a repetition count that will take about 10 ms for the baseline. All modes use the same count for that input and core.
2. In each round I run every build once. I shuffle the builds and rotate the list one position per round. After a full rotation I shuffle again. The last rotation is partial, so position counts differ by at most one. Before recording a time I check that the control values match `-O3`.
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

Each program has equal weight. To estimate uncertainty in the mean speedup on this suite, I bootstrap 10,000 samples. For each program, input and core I resample whole rounds with replacement. This keeps each `-O3` timing paired with its original variants. I recompute round medians and the suite mean in each sample. The 2.5th and 97.5th percentiles give the 95% interval. It describes measurement variation on fixed inputs. Sustained background load can violate the independence assumption.

The [script](uncertainty.py) requires NumPy.

```sh
python3 results/uncertainty.py
python3 results/uncertainty.py results/intel-mix.csv.gz
python3 results/report.py --metric worst
python3 results/report.py --metric size
```

The last command shows the change in total executable size after removing debug sections. It includes both code and data such as transition tables.

## Heatmaps

The script saves separate heatmaps for individual passes and combinations (suffix `-mixes`), each in Russian and English. Export requires Matplotlib 3.6+.

```sh
python3 -m pip install "matplotlib>=3.6"
python3 results/report.py results/intel.csv.gz --svg results/intel.svg
```

[theme.py](theme.py) sets the built-in Matplotlib style `seaborn-v0_8-whitegrid` and the `RdBu` scale for all plots. To plot a new run, use `python3 results/report.py build/timings.csv.gz --svg build/timings.svg`.
