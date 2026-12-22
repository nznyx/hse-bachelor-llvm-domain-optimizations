fetch_source(beast https://codeload.github.com/boostorg/beast/tar.gz/b4160b21f8aa9e5305d8befd5051bbfbda5eaef8
  fab61fe799b6bbec2edfb6c8a231c4dd933841014b99d85ac9f65336d75e8ca3)
set(beast_SOURCE_DIR "${beast_SOURCE_DIR}" PARENT_SCOPE)
include_directories("${beast_SOURCE_DIR}/include" "${BOOST_HEADERS}")
add_compile_definitions(BOOST_BEAST_SEPARATE_COMPILATION)
benchmark(DRIVER ../main.cpp benchmark.cpp PARSER parser.cpp)
