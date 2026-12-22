fetch_source(picohttpparser https://codeload.github.com/h2o/picohttpparser/tar.gz/dd573d8fa9264c646a400e96ce9f07dea6f156e4
  242e0de712cbaf326a507028101916ab8310b34fd4eef112339c71fcbb02a753)
include_directories("${picohttpparser_SOURCE_DIR}")
benchmark(DATASET beast DRIVER ../main.cpp benchmark.cpp PARSER "${picohttpparser_SOURCE_DIR}/picohttpparser.c")
