# Parser benchmarks

[Русский](README.md) · [Project](../README.en.md) · [Passes](../passes/README.en.md) · [Datasets](../datasets/README.en.md) · [Results](../results/README.en.md)

Each benchmark runs different builds of the same parser on the same input file. I vary how I compile the library and keep the code that times the parser and checks its output unchanged.

## On Linux

The [run script](../run) requires CMake 3.27+, Make or Ninja, Python 3.10+, LLVM 23.1.x with development headers, Clang, LLD and compiler-rt. The ITCH benchmark needs `patch` and the gzip benchmark needs GNU gzip. The script looks for `llvm-config-23`, then `llvm-config`. Set `LLVM_CONFIG` to specify another path. If you use Ninja, run `export CMAKE_GENERATOR=Ninja` before the first build.

Run these commands from the project root. The cJSON example compares versions of the inlining pass. The jq example tests passes individually, together and against profile-guided optimization (PGO).

```sh
./run test
./run bench cjson a O3 inline-v1 inline-v2
./run bench jq b O3 transition-split inline-v1 inline-v2 transition-split+inline-v1 transition-split+inline-v2 PGO
```

### Checking the output

The cJSON example reads `canada.json` from `datasets/inputs/json/a`. The `ms` column gives the total time for 50 parses. The expected `control` value in this example is `150`. The script checks that all builds return the same value.

You can replace `a` with `b` or a path to your own file. Use `./run bench jq a all` to compare all available modes on one input, or `./run test all` to run the tests for every benchmark. Run `./run bench --help` to list the parsers and modes.

On the first run, the script downloads library sources to `build/_deps/` and prepares the [inputs](../datasets/README.en.md) in `datasets/inputs/`. When you use `./run` directly, binaries stay in `build/bin/<parser>/` and the build log is in `build/build.log`.

To [compare pass settings](../results/trials.en.md), run `./run measure all --cpus 1 3 --tune` with the IDs of two different physical cores. The command records timings on `train`, `a` and `b` in `build/trials.csv.gz`.

After tuning, run `./run measure all --cpus 1 3`. It selects the winners on `train` from `build/trials.csv.gz` and uses them both individually and in combinations. For quick checks, `./run bench` and `./run test all` use the [included trials](../results/intel-trials.csv.gz). All three commands accept `--trials` to use your own tuning log.

## What each benchmark parses

Use the name in parentheses with `./run bench`. Each link opens the code that calls the library and checks its output.

### Network protocols and exchange feeds

| Library | Work inside the timer |
|---|---|
| [Boost.Beast](beast/benchmark.cpp) (`beast`) | Reads HTTP/1.1 request lines and headers without bodies. The driver visits the fields and adds up the lengths of names and values. |
| [picohttpparser](picohttpparser/benchmark.cpp) (`picohttpparser`) | Returns views into the same HTTP/1.1 requests as Boost.Beast. The driver allows up to 128 headers per request and computes the same checksum. |
| [hffix](fix/benchmark.cpp) (`fix`) | Locates FIX message boundaries, verifies each checksum and iterates over fields in the original buffer. |
| [CppTrader](itch/benchmark.cpp) (`itch`) | Decodes Nasdaq ITCH 5.0 messages. The handler uses the type, timestamp and identifiers. All builds use the same [fix for six-byte timestamps](itch/timestamp.patch). |
| [nghttp2](hpack/benchmark.cpp) (`hpack`) | Reconstructs HTTP/2 headers from HPACK blocks. A later block can refer to an earlier field, so the decoder keeps a dynamic table for the entire story. |
| [nghttp3](qpack/benchmark.cpp) (`qpack`) | Reads HTTP/3 headers and QPACK table updates. The decoder resumes blocked requests when the missing entries arrive. |

### Compression and documents

| Library | Work inside the timer |
|---|---|
| [zlib](gzip/benchmark.cpp) (`gzip`) | Decompresses one gzip stream and checks its CRC32 and length. The uncompressed data is the same as in the libcsv benchmark. |
| [libcsv](libcsv/benchmark.cpp) (`libcsv`) | Calls field and row callbacks in strict mode. They count fields and rows during timing. The driver computes a checksum before the timer starts. |
| [libyaml](libyaml/benchmark.cpp) (`libyaml`) | Reads Kubernetes manifests as a stream of YAML events. The driver counts events and sums the lengths of scalar values. |
| [pugixml](pugixml/benchmark.cpp) (`pugixml`) | Builds an XML tree, reads the names of the root and its immediate children, then frees the tree. One input uses UTF-16. |

### JSON parsers

Each library parses the same documents. The timer includes building and freeing the document tree. Input `a` contains the geometry of Canada in GeoJSON and input `b` contains Twitter messages. The control sum includes the number of elements in the root array or fields in the root object.

| Library | How I call the parser |
|---|---|
| [cJSON](cjson/benchmark.cpp) (`cjson`) | I pass the buffer size and require a terminating null byte after the document. |
| [Parson](parson/benchmark.cpp) (`parson`) | I pass a null-terminated string and count array elements or object fields separately. |
| [picojson](picojson/benchmark.cpp) (`picojson`) | I pass the start and end of the range, then check that only whitespace follows the document. |
| [json11](json11/benchmark.cpp) (`json11`) | I pass a `std::string` by reference. I prepare it before starting the timer. |
| [Jansson](jansson/benchmark.cpp) (`jansson`) | I call `json_loadb` with the buffer length and use a fixed seed for key hashing. |
| [Boost.JSON](boost-json/benchmark.cpp) (`boost-json`) | I call `boost::json::parse`, check the error code and inspect the type of the root value. |

### Table-driven lexers

I measured tokenization through the end of the file without building a syntax tree. The control sum depends on token types and lengths.

| Lexer | What it reads |
|---|---|
| [CMake](cmake/scan.c) (`cmake`) | Commands and arguments from `Tests/CMakeLists.txt` and the `FindBoost.cmake` module. |
| [Graphviz](graphviz/scan.c) (`graphviz`) | Descriptions of directed and undirected graphs in DOT. |
| [jq](jq/scan.c) (`jq`) | Source text of jq filters without executing them. |
| [libconfig](libconfig/scan.c) (`libconfig`) | Names, values and delimiters in self-contained configuration files. |
