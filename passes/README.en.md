# LLVM passes for parsers

[Русский](README.md) · [Project](../README.en.md) · [Benchmarks](../bench/README.en.md) · [Results](../results/README.en.md)

A parser reads fields, checks their values and decides what to do next. In LLVM's intermediate representation (IR), these operations appear as loads, comparisons and branches. I look for patterns in these instructions to identify opportunities to simplify parsing.

Each pass builds as a Clang plugin. The [parameter trials](../results/trials.en.md) compare branch weights and inlining thresholds. Use the short names in the headings with `./run bench`.

## [ErrorHeuristic](error/ErrorHeuristic.cpp) · `error`

I treat the branch where the error code is nonzero as unlikely. For `if (error != 0)` that is the `then` branch. For `if (error == 0)` it is the `else` branch. The pass recognizes these checks using names in LLVM IR and debug information. By default it assigns branch weights of 1 to 2000 and leaves existing weights intact.

In `int error = parse()`, the function name gives no hint about errors. Even if Clang drops names from the IR, `-g` lets the pass associate `error` with the variable's address or value using `#dbg_declare`, [`#dbg_assign`](https://llvm.org/docs/AssignmentTracking.html) and `#dbg_value`. By link time LLVM has already used the branch weights. The [benchmark build](../bench/variant/CMakeLists.txt) passes `--strip-debug` to LLD to omit the debug sections from the executable.

## [ParserInlineV1](inline-v1/ParserInlineV1.cpp) · `inline-v1`

A parser reads a byte, checks it and calls a handler. Inlining the handler lets LLVM simplify its code using what the caller already knows about the byte.

The first version looks for a byte load followed by a check, or a `switch` with at least three cases. It then finds nearby functions in the call graph. It raises the inlining cost threshold for frequent calls and prevents large functions from being inlined on rare paths. LLVM estimates these frequencies from the code.

## [ParserInlineV2](inline-v2/ParserInlineV2.cpp) · `inline-v2`

In the second version, a `switch` alone no longer qualifies. I look for a load and a check on an integer field up to 32 bits wide, such as a two-byte message length. I excluded loads from local stack allocations and global objects.

The pass checks the cost of inlining a frequent call with the usual `-O3` budget. If the call costs too much, it asks LLVM to try again with a larger budget. It marks the call for inlining only if this second check succeeds.

## [TransitionSplit](transition-split/TransitionSplit.cpp) · `transition-split`

In a table-driven lexer, the current state and the next byte determine the next state. When this takes several table lookups, the compiler can do some of the work in advance. The pass keeps the original lookup for the remaining transitions.

At compile time, the pass determines which bytes leave the lexer in the same state and builds a short loop for them. At runtime, this loop can consume several letters in a name like `total_price` without repeating the full lookup for each letter. The lexer's original code handles the first byte outside that set.

## Combining the passes

`ParserInlineV2` builds on `ParserInlineV1`. Both versions can change the same call, so I test them in separate builds. The [measurement script](../bench/measure.py) pairs each version with `TransitionSplit`. The [jq results](../results/README.en.md) show how the combinations compare.

```sh
./run bench jq b O3 transition-split+inline-v1 transition-split+inline-v2
```

## Using the plugins with Clang

Run `./run test` to build the plugins in `build/`. Use one `-fpass-plugin` flag per plugin. For example, after running the [cJSON benchmark](../bench/README.en.md#on-linux), you can compile the library directly with `ErrorHeuristic` and `ParserInlineV2`.

```sh
clang-23 -O3 -g -fpass-plugin=build/ErrorHeuristic.so -fpass-plugin=build/ParserInlineV2.so \
  -c build/_deps/cjson-src/cJSON.c -o build/cjson.o
```

Each plugin takes its filename from the pass name, as in `TransitionSplit.so`. Use the same Clang installation that built the plugins.
