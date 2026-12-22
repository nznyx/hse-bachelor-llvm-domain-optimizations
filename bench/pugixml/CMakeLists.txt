fetch_source(pugixml https://codeload.github.com/zeux/pugixml/tar.gz/db78afc2b7d8f043b4bc6b185635d949ea2ed2a8
  56e43bbe2733cc149c7d50a6d11a65b3c4ed080b16bfa6050154e09b1c320ed0)
include_directories("${pugixml_SOURCE_DIR}/src")
benchmark(DRIVER ../main.cpp benchmark.cpp PARSER "${pugixml_SOURCE_DIR}/src/pugixml.cpp")
