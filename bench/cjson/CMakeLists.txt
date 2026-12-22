fetch_source(cjson https://codeload.github.com/DaveGamble/cJSON/tar.gz/c859b25da02955fef659d658b8f324b5cde87be3
  880a86445ad5cf38f877bac31198268d8fac5d2ce996ebf55d3066a4109ddd8d)
include_directories("${cjson_SOURCE_DIR}")
benchmark(DATASET json DRIVER ../main.cpp benchmark.cpp PARSER "${cjson_SOURCE_DIR}/cJSON.c")
