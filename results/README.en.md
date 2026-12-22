# Parser speedups on x86-64

[Русский](README.md) · [Project](../README.en.md) · [Passes](../passes/README.en.md) · [Inputs](../datasets/README.en.md#files-and-sources) · [Method and reproduction](method.en.md)

The target servers use x86-64. I measured parsing speed for individual libraries on an Intel Core i7-8700 with LLVM 23.1.6.

## Reading the percentages

**Higher is faster.** Zero means the same speed as `-O3`. Negative values mean a slowdown.

In each round I compare the time to parse the same file with `-O3` (`t₀`) and with the chosen optimization (`t`). The percentage speedup is `100 × (t₀ / t − 1)`. If parsing time falls from 100 to 40 ms, the parser is 2.5 times as fast. That is a **150%** increase in speed.

## Results by parser

Each cell shows the **mean speedup**. I take the median across rounds for each input on each core, then average those medians. This gives both inputs equal weight even when one takes longer to parse.

Blue means faster and red means slower. Colors saturate at ±20%. The numbers show the full values.

`ErrorHeuristic` marks error paths as unlikely. `TransitionSplit` simplifies transitions in table-driven lexers. `ParserInlineV1` and `ParserInlineV2` change inlining decisions.

### Parameter selection

I selected one setting per pass using the `train` files across programs. The chart compares those settings with PGO on the two held-out inputs in a fresh run. The headings show branch weight ratios or the inlining budget and the frequency threshold inside the selected region.

![Selected settings and PGO on inputs a and b](intel-trials.en.svg)

`TransitionSplit` had the highest mean speedup (+13.30% versus +5.77% for PGO). The gains came from the table-driven lexers. For the other programs, the binaries were identical to `-O3`. PGO had the higher median (+5.29% versus +0.06%).

[Per-pass comparisons and commands](trials.en.md) · [Raw measurements](intel-trials.csv.gz)

### Default settings and pass combinations

![Mean parser speedup over -O3 on an Intel Core i7-8700, in percent](intel.en.svg)

In the [main experiment](intel.csv.gz), table-driven lexers saw the largest mean speedup with `TransitionSplit + ParserInlineV1`. Profile-guided optimization (PGO) had the highest mean on the remaining parsers.

| Mode | Table-driven lexers | Other parsers | All programs |
|---|---:|---:|---:|
| `TransitionSplit + ParserInlineV1` | +64.30% | +3.93% | +16.64% |
| `TransitionSplit + ParserInlineV2` | +52.40% | +3.46% | +13.76% |
| PGO | +13.18% | +7.02% | +8.31% |

**Why is the jq speedup above 100%?** Averaged over both files, `TransitionSplit + ParserInlineV1` achieved **+145.91%** in the main experiment and **+146.52%** in a [separate run of pass combinations](intel-mix.csv.gz). The result on `utf8-truncate.jq` drove up the mean. Almost the entire file consists of 4,074 consecutive `a` characters that the lexer can read in a tight loop.

## Recomputing the tables

These commands print tables from the saved measurements. Run them from the project root with Python 3.10 or later.

```sh
python3 results/report.py
python3 results/report.py results/intel-mix.csv.gz
python3 results/report.py results/intel-trials.csv.gz
```

Use `./run measure` to [run the experiment on your own processor](method.en.md#running-the-experiment).

[Summary and binary sizes](method.en.md#summary-by-parser) · [Generating the plots](method.en.md#heatmaps)
