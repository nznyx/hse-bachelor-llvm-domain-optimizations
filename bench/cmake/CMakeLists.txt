fetch_source(cmake_lexer https://codeload.github.com/Kitware/CMake/tar.gz/refs/tags/v3.31.6
  a325dc0566c1421c611dd7507dabd2706419081af8126273dc436d4b1066873c)

set(KWSYS_NAMESPACE cmsys)
set(KWSYS_NAME_IS_KWSYS 0)
set(KWSYS_BUILD_SHARED 0)
configure_file("${cmake_lexer_SOURCE_DIR}/Source/kwsys/Configure.h.in" cmsys/Configure.h @ONLY)
configure_file("${cmake_lexer_SOURCE_DIR}/Utilities/cmThirdParty.h.in" cmThirdParty.h)

include_directories("${cmake_lexer_SOURCE_DIR}/Source" "${cmake_lexer_SOURCE_DIR}/Utilities" "${CMAKE_CURRENT_BINARY_DIR}")
benchmark(DRIVER ../main.cpp ../lexer.cpp scan.c
  PARSER "${cmake_lexer_SOURCE_DIR}/Source/LexerParser/cmListFileLexer.c")
