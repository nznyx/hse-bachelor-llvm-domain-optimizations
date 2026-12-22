# Domain-Specific Compiler Optimizations

[Русский](README.md) · [Draft PDF](https://nznyx.github.io/hse-bachelor-llvm-domain-optimizations/thesis.pdf) · [Thesis](thesis/README.en.md) · [Passes](passes/README.en.md) · [Benchmarks](bench/README.en.md) · [Datasets](datasets/README.en.md) · [Results](results/README.en.md)

**Aleksei Tokarev** · Applied Mathematics and Computer Science, HSE University, St Petersburg · 2027

Spectral::Technologies commissioned this project for my bachelor's thesis. My goal is to speed up message parsing by changing how existing libraries are compiled, without editing their source code.

I write LLVM passes that analyze and transform the program's intermediate representation (LLVM IR) before the compiler generates machine code. The passes make their decisions from the parser code alone, without an execution profile.

For example, a parser reads a `type` field and uses its value to select a message handler. One of my passes looks for checks like this and raises the inlining threshold for frequent calls nearby. LLVM can then inline the handler into a branch where the value of `type` is already known and remove a redundant check.

## Experiments

I test whether the same passes help with both text and binary formats. For example, Boost.Beast reads HTTP/1.1 requests as text, while CppTrader decodes binary Nasdaq ITCH market data messages.

For each parser, I measure how fast it runs with and without my passes. I use `-O3` as the baseline and also test `-O2` and profile-guided optimization (PGO).

The same pass can affect two JSON parsers differently. Across [the same set of JSON documents](results/README.en.md#results-by-parser), the first version of my inlining pass sped up Jansson by 16.28% on average and slowed down cJSON by 2.70%.

The [parameter trials](results/trials.en.md) vary branch weights and inlining thresholds. I choose one setting per pass on the training files and compare it with PGO on two held-out inputs.

## Quick start

You only need Python 3.10+ to recompute the [x86-64 results](results/README.en.md#reading-the-percentages). The table shows each parser's mean speedup over `-O3`. Higher is better.

```sh
python3 results/report.py
```

To try the pass on [Linux with LLVM 23.1](bench/README.en.md#on-linux), run both parsers on a single file, `twitter.json` (input `b`).

```sh
./run bench jansson b O3 inline-v1
./run bench cjson b O3 inline-v1
```
