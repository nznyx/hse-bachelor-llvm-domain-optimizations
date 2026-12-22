include_directories("${BOOST_HEADERS}")
benchmark(DATASET json DRIVER ../main.cpp benchmark.cpp PARSER parser.cpp)
