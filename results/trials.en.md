# Selecting pass parameters

[Русский](trials.md) · [Comparison with PGO](README.en.md#parameter-selection) · [Raw measurements](intel-trials.csv.gz) · [Pass implementations](../passes/README.en.md)

I selected one setting per pass across all programs using only the `train` files. For example, every JSON library parsed `citm_catalog.json` for selection. I used `canada.json` and `twitter.json` to test that choice.

Gray bars show the selection score on `train`. Blue bars show the mean speedup on the held-out inputs `a` and `b`. Both use `-O3` as the baseline. The **bold** label marks the setting selected on `train`. The first row shows the default. Higher values mean faster parsing.

## ErrorHeuristic

I fixed the weight of the error branch at one and varied the weight of the normal path. For example, 1:10 gives the compiler an estimated error probability of 1/11. All variants parse the same files.

The default **1:2000** won on `train` and averaged +0.18% on the test inputs.

![Branch weights in ErrorHeuristic](intel-trials-error.en.svg)

## ParserInlineV1

The first number is the LLVM cost budget. With a frequency threshold of 1/8, I halved and doubled the default budget. I then fixed the budget at 3000 and varied the frequency threshold. Calls leaving the region require eight times the displayed frequency. The rule that blocks inlining of rare calls stayed unchanged.

The default **3000 and 1/8** won on `train`, giving +1.95% on the test inputs. With the same budget, a threshold of 1/16 gave +2.26% on the test inputs. I kept the training winner for combinations.

![Budget and frequency threshold in ParserInlineV1](intel-trials-inline-v1.en.svg)

## ParserInlineV2

This pass applies the higher budget only if the standard `-O3` model declined the call on cost grounds. I repeated the same budget and frequency changes as for the first version.

A budget of **3000 and a threshold of 1/16** won on `train`. This setting gave +2.04% on the test inputs, compared with +1.48% for the default. A threshold of 1/4 gave +2.34% on the test inputs despite trailing 1/16 on the training files.

![Budget and frequency threshold in ParserInlineV2](intel-trials-inline-v2.en.svg)

## TransitionSplit

Each row lists the weights for the full-row table first and the sparse table second. Each pair gives the weight of the fast path followed by that of the original lookup. Table bounds and the conditions for entering the short loop stayed unchanged.

With weights of **10:1 and 5:1**, mean test speedup rose from +9.18% to +12.75%. For jq, speedup rose from 128.45% to 236.68% on `utf8-truncate.jq` and from 23.59% to 28.77% on `builtin.jq`.

![Fast path and fallback weights in TransitionSplit](intel-trials-transition-split.en.svg)

## Selection method

I ran a separate experiment on an Intel Core i7-8700 with LLVM 23.1.6, using CPUs 1 and 3. The linker stripped debug sections from all builds. I measured each pass separately alongside `-O3` and PGO. Each program used its own `train` file for PGO.

I calibrated the repeat count for about 10 ms of baseline time per file and core. I computed [paired speedups](README.en.md#reading-the-percentages) over `-O3` in each round, then took the median of 50 rounds per input and core.

For selection I averaged the `train` medians across cores, then across programs. If several settings of a pass produced identical executables for a program, they shared the mean of their scores on that program. Binaries identical to `-O3` scored zero. I chose the highest unrounded score, breaking ties in row order.

The test results on `a` and `b` retain the measured timing variation even for identical binaries. Small differences may reflect this variation. To assess the effect of a setting, compare it with the first row in the same experiment.

## Reproduction

The following commands read the saved journal. Use `--metric train` for the selection scores and `--all-trials --metric inputs` to see each input for every setting.

```sh
file=results/intel-trials.csv.gz
python3 results/report.py "$file" --metric train
python3 results/report.py "$file" --all-trials --metric inputs
python3 results/report.py "$file" --svg results/intel-trials.svg
```

To collect new measurements on [Linux with LLVM 23.1](../bench/README.en.md#on-linux), choose two distinct physical cores. The settings are listed in [bench/trials.py](../bench/trials.py).

```sh
./run measure all --cpus 1 3 --tune
python3 results/report.py build/trials.csv.gz --svg build/trials.svg
./run measure all --cpus 1 3 --trials build/trials.csv.gz
```

For a quick check, replace `all` with a parser name such as `cjson`. Selection will then use that parser alone. Use a different `--output` filename for each run.
