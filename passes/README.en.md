# LLVM passes for parsers

[Русский](README.md) · [Project](../README.en.md) · [Benchmarks](../bench/README.en.md) · [Results](../results/README.en.md)

A parser reads fields, checks their values and decides what to do next. In LLVM's intermediate representation (IR), these operations appear as loads, comparisons and branches. I look for patterns in these instructions to identify opportunities to simplify parsing.

Each pass builds as a Clang plugin. The [parameter trials](../results/trials.en.md) compare branch weights and inlining thresholds. Use the short names in the headings with `./run bench`.

## [ErrorHeuristic](error/ErrorHeuristic.cpp) · `error`

An HTTP parser may check an error code after reading a header. The comparison alone is ambiguous because a nonzero byte count usually means success. In [Jansson](https://github.com/akheron/jansson/blob/684e18c927e89615c2d501737e90018f4930d6c5/src/load.c#L95), `error` points to an optional diagnostic buffer. Its name can mislead this heuristic.

I treat the branch where the error code is nonzero as unlikely. For `if (error != 0)` that is the `then` branch. For `if (error == 0)` it is the `else` branch. The pass recognizes these checks using names in LLVM IR and debug information. By default it assigns branch weights of 1 to 2000 and leaves existing weights intact.

In `int error = parse()`, the function name gives no hint about errors. Even if Clang drops names from the IR, `-g` lets the pass associate `error` with the variable's address or value using `#dbg_declare`, [`#dbg_assign`](https://llvm.org/docs/AssignmentTracking.html) and `#dbg_value`. By link time LLVM has already used the branch weights. The [benchmark build](../bench/variant/CMakeLists.txt) passes `--strip-debug` to LLD to omit the debug sections from the executable.

## [ParserInlineV1](inline-v1/ParserInlineV1.cpp) · `inline-v1`

In [cJSON](https://github.com/DaveGamble/cJSON/blob/c859b25da02955fef659d658b8f324b5cde87be3/cJSON.c#L1363), `parse_value` dispatches on the first character of a string, array or object. [CppTrader](https://github.com/chronoxor/CppTrader/blob/3815893630abe5cd2281c9fd3c6775808820b763/source/trader/providers/nasdaq/itch_handler.cpp#L110) dispatches on a message type byte. Both patterns leave a byte load and a branch in the IR. A standalone `switch` can also occur outside parsers.

Inlining the handler lets LLVM simplify its code using what the caller already knows about the byte.

The first version looks for a byte load followed by a check, or a `switch` with at least three cases. It then finds nearby functions in the call graph. It raises the inlining cost threshold for frequent calls and prevents large functions from being inlined on rare paths. LLVM estimates these frequencies from the code.

## [ParserInlineV2](inline-v2/ParserInlineV2.cpp) · `inline-v2`

The UTF-16 decoder in [pugixml](https://github.com/zeux/pugixml/blob/db78afc2b7d8f043b4bc6b185635d949ea2ed2a8/src/pugixml.cpp#L1724) reads a 16-bit code unit and checks whether it needs another one. This can qualify the function for analysis even without a `switch`.

In the second version, a `switch` alone no longer qualifies. I look for a load and a check on an integer field up to 32 bits wide, such as a two-byte message length. I excluded loads from local stack allocations and global objects.

The pass checks the cost of inlining a frequent call with the usual `-O3` budget. If the call costs too much, it asks LLVM to try again with a larger budget. It marks the call for inlining only if this second check succeeds.

## [TransitionSplit](transition-split/TransitionSplit.cpp) · `transition-split`

The target is a **table-driven finite-state lexer**, such as a Flex scanner with compressed transition tables. The CMake, Graphviz, jq and libconfig scanners in this suite recognize tokens such as identifiers and numbers. The pass looks for an IR loop that follows fallback rows in constant tables or searches a sparse row. It does not check the generator name. Handwritten character comparisons alone do not provide such a lookup.

In a table-driven lexer, the current state and the next byte determine the next state. When this takes several table lookups, the compiler can do some of the work in advance. The pass keeps the original lookup for the remaining transitions.

At compile time, the pass determines which bytes leave the lexer in the same state and builds a short loop for them. At runtime, this loop can consume several letters in a name like `total_price` without repeating the full lookup for each letter. The lexer's original code handles the first byte outside that set.

## LLVM IR and machine code examples

After `./run test`, run `sh tests/show-passes.sh`. This writes transformed IR (`.ll`) and x86-64 assembly (`.s`) for each pass with its default parameters to `build/examples/`. Compare with the inputs in [tests/ir](../tests/ir) and [tests/transition/check.ll](../tests/transition/check.ll). The script isolates a compilation step. The full `-O3` pipeline can produce different code.

## Combining the passes

The benchmark uses the same settings selected on [training inputs](../results/trials.en.md) for individual passes and combinations. Building a plugin manually without tuning uses its original defaults.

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
