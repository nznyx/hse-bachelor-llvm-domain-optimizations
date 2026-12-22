fetch_source(graphviz_lexer https://gitlab.com/api/v4/projects/4207231/packages/generic/graphviz-releases/12.2.1/graphviz-12.2.1.tar.xz
  85e34b5c982777c30f01dfab9ea7c713b4335a2f584e62c0abb9868413eb915b)

set(lib "${graphviz_lexer_SOURCE_DIR}/lib")
file(GLOB cdt "${lib}/cdt/*.c")
file(GLOB cgraph "${lib}/cgraph/*.c")
list(REMOVE_ITEM cgraph "${lib}/cgraph/scan.c")
file(CONFIGURE OUTPUT config.h CONTENT "/* cgraph without optional Graphviz components. */\n")
include_directories("${lib}" "${lib}/cdt" "${lib}/cgraph" "${CMAKE_CURRENT_BINARY_DIR}")
benchmark(DRIVER ../main.cpp ../lexer.cpp scan.c
  PARSER "${lib}/cgraph/scan.c" ${cdt} ${cgraph} "${lib}/util/gv_fopen.c")
