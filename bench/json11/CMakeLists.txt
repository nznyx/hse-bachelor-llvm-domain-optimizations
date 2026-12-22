fetch_source(json11 https://codeload.github.com/dropbox/json11/tar.gz/2df9473fb3605980db55ecddf34392a2e832ad35
  59d65d8a15df1494d8f26c034f0d8fc89a18d5e376c4a23fab0705ca2ad7867f)
include_directories("${json11_SOURCE_DIR}")
add_compile_definitions(BENCH_STRING_INPUT)
benchmark(DATASET json DRIVER ../main.cpp benchmark.cpp PARSER "${json11_SOURCE_DIR}/json11.cpp")
