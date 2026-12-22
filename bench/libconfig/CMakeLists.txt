fetch_source(libconfig_lexer https://hyperrealm.github.io/libconfig/dist/libconfig-1.8.3.tar.gz
  0ed3e37db12e38b6fd7ca85775283412043069da2edcdb0c0ddcf9160a5dcc71)

set(lib "${libconfig_lexer_SOURCE_DIR}/lib")
include_directories("${lib}")
benchmark(DRIVER ../main.cpp ../lexer.cpp scan.c
  PARSER "${lib}/scanner.c" "${lib}/scanctx.c" "${lib}/strbuf.c" "${lib}/strvec.c"
  "${lib}/util.c" "${lib}/wincompat.c")
