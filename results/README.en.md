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

I picked [one setting per pass](trials.en.md) on the training files and kept it for every parser and combination. This plot shows the selected settings on the two held-out inputs in the tuning experiment.

![Selected settings on the test inputs](intel-trials.en.svg)

### Individual passes and combinations

In the [main experiment](intel.csv.gz) I ran the selected passes, their combinations, `-O2`, `-O3` and PGO in the same rounds. Each heatmap uses the same PGO column. The two inlining policies are alternatives.

![Individual passes against -O3](intel.en.svg)

![Pass combinations against -O3](intel-mixes.en.svg)

The highest mean speedup came from `ErrorHeuristic + TransitionSplit + ParserInlineV2` at **+15.21%** ([95% confidence interval](method.en.md#summary-by-parser) from +15.15% to +15.27%). PGO achieved a mean of +4.51% and the highest median, **+5.35%**.

**Why does jq exceed 100%?** The three passes together gave +24.70% on `builtin.jq` and +257.74% on `utf8-truncate.jq`. The latter contains 4,074 consecutive `a` characters that the lexer can consume in a tight loop. The average across inputs was **+141.22%**. Without jq, the combination with `ParserInlineV1` leads at +9.58%, compared with +8.58% for the one with `ParserInlineV2`.

In the [repeat on different cores](intel-mix.csv.gz), the same three passes achieved +15.23% (95% interval from +15.16% to +15.29%). The input and executable hashes matched the main run.

## Recomputing results

These commands read the saved logs. Run them from the project root using Python 3.10+.

```sh
python3 results/report.py
python3 results/report.py results/intel-mix.csv.gz
python3 results/report.py results/intel-trials.csv.gz
```

Use `./run measure` to [run the experiment on your own processor](method.en.md#running-the-experiment).

[Summary and binary sizes](method.en.md#summary-by-parser) · [Generating the plots](method.en.md#heatmaps)
