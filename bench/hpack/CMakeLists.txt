fetch_source(nghttp2 https://codeload.github.com/nghttp2/nghttp2/tar.gz/e93691b67a422db1045527c004915e403c50dc7b
  bc7754ea0ddf128ed3bd24e23d1466864ae2c8b6cd0701d136da138a95bea64a)
set(lib "${nghttp2_SOURCE_DIR}/lib")
set(PACKAGE_VERSION 1.71.0-DEV)
set(PACKAGE_VERSION_NUM 0x014700)
configure_file("${lib}/includes/nghttp2/nghttp2ver.h.in" nghttp2/nghttp2ver.h @ONLY)

set(sources nghttp2_hd.c nghttp2_hd_huffman.c nghttp2_hd_huffman_data.c
  nghttp2_buf.c nghttp2_helper.c nghttp2_mem.c nghttp2_rcbuf.c)
list(TRANSFORM sources PREPEND "${lib}/")
include_directories("${lib}/includes" "${CMAKE_CURRENT_BINARY_DIR}")
add_compile_definitions(NGHTTP2_STATICLIB HAVE_ARPA_INET_H)
benchmark(DRIVER ../main.cpp benchmark.cpp PARSER ${sources})
