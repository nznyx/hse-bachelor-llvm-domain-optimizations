fetch_source(zlib https://codeload.github.com/madler/zlib/tar.gz/refs/tags/v1.3.1
  17e88863f3600672ab49182f217281b6fc4d3c762bde361935e436a95214d05c)
set(sources adler32.c crc32.c inffast.c inflate.c inftrees.c zutil.c)
list(TRANSFORM sources PREPEND "${zlib_SOURCE_DIR}/")
include_directories("${zlib_SOURCE_DIR}")
benchmark(DRIVER ../main.cpp benchmark.cpp PARSER ${sources})
