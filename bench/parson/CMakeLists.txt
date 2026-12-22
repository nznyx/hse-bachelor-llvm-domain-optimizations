fetch_source(parson https://codeload.github.com/kgabis/parson/tar.gz/ec53fb6528b45811df9db0db22cab96a94a96a11
  9ca55b19539a019dd86234543a965be4533be600a8d2539d0046322888df4a41)
include_directories("${parson_SOURCE_DIR}")
benchmark(DATASET json DRIVER ../main.cpp benchmark.cpp PARSER "${parson_SOURCE_DIR}/parson.c")
