#!/usr/bin/env python3
"""Prepare the exact train/a/b byte streams used in the experiments."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import zlib

ROOT = Path(__file__).resolve().parent
INPUTS = ROOT / "inputs"
SPLITS = ("train", "a", "b")
JSON_PARSERS = ("cjson", "parson", "picojson", "json11", "jansson", "boost-json")
GITHUB = "https://raw.githubusercontent.com"
QIFS = f"{GITHUB}/qpackers/qifs/da52cd936b3e34dac7ac12aa8066fc57676af106"
HPACK = f"{GITHUB}/http2jp/hpack-test-case/8a1406e7d14bfcb6c046021f13cc15cfb162726d/nghttp2"
YAML = f"{GITHUB}/kubernetes-sigs/gateway-api/v1.2.0/config/crd/standard/gateway.networking.k8s.io"
NASDAQ = "https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/01302019.NASDAQ_ITCH50.gz"
# Within each tuple the order is train, a, b.
FILES = {
    "fix": (f"{GITHUB}/jamesdbrock/hffix/797ce7db0bd1c240acee88fad297b69bec428778/test/data",
            "fix.5.0.set.2", "fix.5.0.set.1", "fix.4.1.set.1"),
    "json": (f"{GITHUB}/miloyip/nativejson-benchmark/478d5727c2a4048e835a29c65adecc7d795360d5/data",
             "citm_catalog.json", "canada.json", "twitter.json"),
    # In this revision qpack-06 is a symlink to qpack-05.
    "qpack": (f"{QIFS}/encoded/qpack-05/nghttp3", "fb-resp.out.4096.100.1",
              "fb-req.out.4096.100.1", "netbsd.out.4096.100.1"),
    "pugixml": (f"{GITHUB}/zeux/pugixml/db78afc2b7d8f043b4bc6b185635d949ea2ed2a8",
                "docs/samples/tree.xml", "tests/data/large.xml", "docs/samples/weekly-utf-16.xml"),
    "cmake": (f"{GITHUB}/Kitware/CMake/v3.31.6", "CMakeLists.txt",
              "Tests/CMakeLists.txt", "Modules/FindBoost.cmake"),
    "graphviz": ("https://gitlab.com/graphviz/graphviz/-/raw/12.2.1/graphs",
                 "directed/jsort.gv", "directed/awilliams.gv", "undirected/ngk10_4.gv"),
    "jq": (f"{GITHUB}/jqlang/jq/jq-1.8.1", "tests/modules/c/c.jq",
           "src/builtin.jq", "tests/utf8-truncate.jq"),
    "libconfig": (f"{GITHUB}/hyperrealm/libconfig/v1.8.3", "tests/testdata/nesting.cfg",
                  "examples/c/example.cfg", "test.cfg"),
}


def download(url):
    print(f"  {url}", file=sys.stderr)
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def http_requests(capture):
    for block in capture.strip().split(b"\n\n"):
        if not block.strip():
            continue
        fields = [line.split(b"\t", 1) for line in block.splitlines()
                  if line and not line.startswith(b"#")]
        pseudo = {k: v for k, v in fields if k.startswith(b":")}
        headers = [(k, v) for k, v in fields if not k.startswith(b":")]
        if not any(k.lower() == b"host" for k, v in headers):
            headers.insert(0, (b"Host", pseudo[b":authority"]))
        start = pseudo[b":method"] + b" " + pseudo[b":path"] + b" HTTP/1.1\r\n"
        yield start + b"".join(k + b": " + v + b"\r\n" for k, v in headers) + b"\r\n"


def itch_capture():
    # The complete file is over 4 GB. Only request the first 4 MiB.
    length = 4 * 1024 * 1024
    request = urllib.request.Request(NASDAQ, headers={"Range": f"bytes=0-{length - 1}"})
    with urllib.request.urlopen(request, timeout=90) as response:
        if response.status != 206 or not response.headers.get("Content-Range", "").startswith(
                f"bytes 0-{length - 1}/"):
            raise ValueError("Nasdaq did not return the requested first 4 MiB")
        compressed = response.read(length + 1)
    if hashlib.sha256(compressed).hexdigest() != "30815549461f9b9ff6291ac108dc78e3126be1e8ab758c6a0cc99ee2a2e32304":
        raise ValueError("unexpected ITCH capture")
    data = zlib.decompressobj(wbits=31).decompress(compressed)
    offset = 0
    for _ in SPLITS:
        start = offset
        for _ in range(119934):
            size = int.from_bytes(data[offset:offset + 2], "big")
            offset += 2 + size
            if not size or offset > len(data):
                raise ValueError("truncated ITCH message")
        yield data[start:offset]


def build(name):
    if name in FILES:
        prefix, *files = FILES[name]
        for file in files:
            yield download(f"{prefix}/{file}")
    elif name in ("libcsv", "gzip"):
        for stem in ("navaids", "airports", "runways"):
            csv = ROOT / "ourairports" / f"{stem}.csv"
            yield csv.read_bytes() if name == "libcsv" else subprocess.check_output(
                ["gzip", "-n", "-6", "-c", csv])
    elif name == "libyaml":
        yield download(f"{GITHUB}/yaml/libyaml/2c891fc7a770e8ba2fec34fc6b545c672beb37e6/.travis.yml")
        yield download(f"{YAML}_gateways.yaml")
        yield download(f"{YAML}_httproutes.yaml")
    elif name == "beast":
        requests = list(http_requests(download(f"{QIFS}/qifs/fb-req.qif")))
        n = len(requests) // 5
        if not n or set(requests[:n]).intersection(requests[n:]):
            raise ValueError("invalid HTTP training split")
        yield b"".join(requests[:n])
        yield b"".join(requests[n:])
        yield b"".join(http_requests(download(f"{QIFS}/qifs/netbsd.qif")))
    elif name == "hpack":
        for number in (21, 20, 30):
            cases = json.loads(download(f"{HPACK}/story_{number}.json"))["cases"]
            blocks = (bytes.fromhex(case["wire"]) for case in cases)
            yield b"".join(len(block).to_bytes(4, "big") + block for block in blocks)
    elif name == "itch":
        yield from itch_capture()


def dataset_for(parser):
    if parser == "picohttpparser":
        return "beast"
    return "json" if parser in JSON_PARSERS else parser


def prepare(name, check=False):
    hashes = {path: digest for digest, path in
              (line.split() for line in (ROOT / "SHA256SUMS").read_text().splitlines())}
    folder = INPUTS / name
    paths = [folder / split for split in SPLITS]
    if check or all(p.is_file() for p in paths):
        data = [p.read_bytes() for p in paths]
    else:
        data = list(build(name))
    for path, content in zip(paths, data, strict=True):
        if hashlib.sha256(content).hexdigest() != hashes[f"{name}/{path.name}"]:
            hint = " (use GNU gzip)" if name == "gzip" else ""
            raise ValueError(f"{path}: SHA-256 mismatch{hint}")
    if not check:
        folder.mkdir(parents=True, exist_ok=True)
        for path, content in zip(paths, data):
            if not path.exists():
                path.write_bytes(content)
            elif path.read_bytes() != content:
                raise ValueError(f"{path}: refusing to overwrite a modified input")
    print(f"{name}: train, a, b verified", file=sys.stderr)


if __name__ == "__main__":
    groups = sorted([*FILES, "libcsv", "gzip", "libyaml", "beast", "hpack", "itch"])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", default="all", choices=["all", *groups, "picohttpparser", *JSON_PARSERS])
    parser.add_argument("--check", action="store_true", help="verify existing files without downloading")
    args = parser.parse_args()
    selected = dataset_for(args.name)
    for dataset in groups if selected == "all" else [selected]:
        try:
            prepare(dataset, args.check)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            sys.exit(f"{dataset}: {error}")
