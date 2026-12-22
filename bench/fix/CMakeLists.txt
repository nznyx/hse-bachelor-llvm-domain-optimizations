fetch_source(hffix https://codeload.github.com/jamesdbrock/hffix/tar.gz/797ce7db0bd1c240acee88fad297b69bec428778
  5a082b822fa22bc41df48d3db274832eabf709c57f637aeccd14d5d1dbc3da94)
include_directories("${hffix_SOURCE_DIR}/include")
benchmark(DRIVER ../main.cpp benchmark.cpp PARSER parser.cpp)
