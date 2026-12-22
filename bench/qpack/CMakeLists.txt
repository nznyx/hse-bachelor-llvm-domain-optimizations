fetch_source(nghttp3 https://codeload.github.com/ngtcp2/nghttp3/tar.gz/4364fb1bd3ebeb3951df961a43ff22225aae0878
  5925b6fbc25e11ecb3763d02083c3a74daf68ac230c15edda351ed873bca34f3)
set(lib "${nghttp3_SOURCE_DIR}/lib")
set(PACKAGE_VERSION 1.20.0-DEV)
set(PACKAGE_VERSION_NUM 0x011400)
configure_file("${lib}/includes/nghttp3/version.h.in" nghttp3/version.h @ONLY)

set(sources nghttp3_qpack.c nghttp3_qpack_huffman.c nghttp3_qpack_huffman_data.c
  nghttp3_mem.c nghttp3_buf.c nghttp3_rcbuf.c nghttp3_ringbuf.c nghttp3_map.c
  nghttp3_ksl.c nghttp3_pq.c nghttp3_opl.c nghttp3_balloc.c nghttp3_objalloc.c nghttp3_str.c
  nghttp3_conv.c nghttp3_unreachable.c nghttp3_err.c)
list(TRANSFORM sources PREPEND "${lib}/")
set(examples "${nghttp3_SOURCE_DIR}/examples")
include_directories("${lib}/includes" "${examples}" "${CMAKE_CURRENT_BINARY_DIR}")
add_compile_definitions(NGHTTP3_STATICLIB HAVE_ARPA_INET_H)
benchmark(DRIVER ../main.cpp benchmark.cpp "${examples}/qpack_decode.cc" "${examples}/util.cc" PARSER ${sources})
