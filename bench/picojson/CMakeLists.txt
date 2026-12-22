fetch_source(picojson https://codeload.github.com/kazuho/picojson/tar.gz/111c9be5188f7350c2eac9ddaedd8cca3d7bf394
  671f89832a17e9e71398f80c0a326afa2ebe81f4c26d5a9992e1fcd0888ae151)
include_directories("${picojson_SOURCE_DIR}")
benchmark(DATASET json DRIVER ../main.cpp benchmark.cpp PARSER parser.cpp)
