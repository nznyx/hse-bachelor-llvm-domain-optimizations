fetch_source(libcsv https://codeload.github.com/rgamble/libcsv/tar.gz/b1d5212831842ee5869d99bc208a21837e4037d5
  328ccd918edeeeea52164f7c43500d3ce2f039594c0c81b0aa2e6041bce88ec4)
include_directories("${libcsv_SOURCE_DIR}")
benchmark(DRIVER benchmark.cpp PARSER "${libcsv_SOURCE_DIR}/libcsv.c")
