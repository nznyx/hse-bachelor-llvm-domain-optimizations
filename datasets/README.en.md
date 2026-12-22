# Input data

[Русский](README.md) · [Project](../README.en.md) · [Benchmarks](../bench/README.en.md) · [Measurement method](../results/method.en.md)

Each dataset lives in `datasets/inputs/<dataset>/`. I collect the PGO profile on `train` and time the parser on `a` and `b`. The JSON parsers share `datasets/inputs/json/`. For example, selecting input `a` gives both cJSON and Jansson the same `canada.json` document.

Boost.Beast and picohttpparser share the HTTP requests in `datasets/inputs/beast/`. Run `python3 datasets/prepare.py picohttpparser` to prepare and verify that dataset.

The preparation script creates `inputs/` locally. This directory is listed in [`.gitignore`](../.gitignore). The project includes the [OurAirports files](ourairports/). The script downloads the remaining data on first use.

Run these commands from the project root. Preparing the inputs requires Python 3.10+ and GNU gzip. It works without LLVM.

```sh
python3 datasets/prepare.py cjson
python3 datasets/prepare.py
python3 datasets/prepare.py --check
```

The first command prepares `datasets/inputs/json/{train,a,b}`. The second prepares all datasets. To verify just one dataset, include the name, for example `python3 datasets/prepare.py cjson --check`. The `--check` option compares the files against the [SHA-256 hashes from the experiment](SHA256SUMS) offline. The script reports mismatches and leaves modified files in place. To restore an input, move the modified file elsewhere and prepare that dataset again.

`./run bench` prepares the selected dataset automatically. You can also supply your own file, for example `./run bench cjson ./example.json O3 inline-v2`. If you select `PGO`, training still uses the standard `train` input.

## Files and sources

The first column gives the directory name under `datasets/inputs/` and links to the source. [prepare.py](prepare.py) pins each version and implements the conversions.

| Dataset | train | a | b |
|---|---|---|---|
| [beast](https://github.com/qpackers/qifs/tree/da52cd936b3e34dac7ac12aa8066fc57676af106/qifs) | First fifth of the Facebook requests | Remaining Facebook requests | NetBSD requests |
| [fix](https://github.com/jamesdbrock/hffix/tree/797ce7db0bd1c240acee88fad297b69bec428778/test/data) | `fix.5.0.set.2` | `fix.5.0.set.1` | `fix.4.1.set.1` |
| [itch](https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/) | Messages 1–119,934 | 119,935–239,868 | 239,869–359,802 |
| [hpack](https://github.com/http2jp/hpack-test-case/tree/8a1406e7d14bfcb6c046021f13cc15cfb162726d/nghttp2) | Story 21 | Story 20 | Story 30 |
| [qpack](https://github.com/qpackers/qifs/tree/da52cd936b3e34dac7ac12aa8066fc57676af106/encoded/qpack-05/nghttp3) | Facebook responses | Facebook requests | NetBSD requests |
| [gzip](ourairports/) | Compressed `navaids.csv` | Compressed `airports.csv` | Compressed `runways.csv` |
| [libcsv](ourairports/) | `navaids.csv` | `airports.csv` | `runways.csv` |
| [libyaml](https://github.com/kubernetes-sigs/gateway-api/tree/v1.2.0/config/crd/standard) | [libyaml Travis CI configuration](https://github.com/yaml/libyaml/blob/2c891fc7a770e8ba2fec34fc6b545c672beb37e6/.travis.yml) | Kubernetes Gateway | Kubernetes HTTPRoute |
| [pugixml](https://github.com/zeux/pugixml/tree/db78afc2b7d8f043b4bc6b185635d949ea2ed2a8) | `tree.xml` | `large.xml` | `weekly-utf-16.xml` |
| [json](https://github.com/miloyip/nativejson-benchmark/tree/478d5727c2a4048e835a29c65adecc7d795360d5/data) | `citm_catalog.json` | `canada.json` | `twitter.json` |
| [cmake](https://github.com/Kitware/CMake/tree/v3.31.6) | `CMakeLists.txt` | `Tests/CMakeLists.txt` | `Modules/FindBoost.cmake` |
| [graphviz](https://gitlab.com/graphviz/graphviz/-/tree/12.2.1/graphs) | `jsort.gv` | `awilliams.gv` | `ngk10_4.gv` |
| [jq](https://github.com/jqlang/jq/tree/jq-1.8.1) | `tests/modules/c/c.jq` | `src/builtin.jq` | `tests/utf8-truncate.jq` |
| [libconfig](https://github.com/hyperrealm/libconfig/tree/v1.8.3) | `nesting.cfg` | `example.cfg` | `test.cfg` |

## Stream formats

- **HTTP.** I reconstructed the HTTP/1.1 request line and headers from QIF. When a record lacks a `Host` header, the converter uses `:authority`. The requests have no bodies.
- **ITCH.** The script requests the first 4 MiB of the compressed Nasdaq capture from January 30, 2019. A two-byte length precedes each message. The three splits start and end on message boundaries. The server must support HTTP Range.
- **HPACK.** Block order matters because the decoder keeps a dynamic table within a story. The script prefixes each block from the `wire` field with its four-byte big-endian length.
- **QPACK.** The nghttp3 records come from files ending in `.out.4096.100.1`. Each record starts with an eight-byte stream ID and a four-byte length. In the source archive, `qpack-06` is a symlink to `qpack-05`.
- **CSV and gzip.** [ourairports/](ourairports/) contains public-domain samples of 512 records each from [OurAirports](https://ourairports.com/data/). I compressed those files with `gzip -n -6 -c` for zlib. GNU gzip and the system gzip on macOS can produce different bytes.
