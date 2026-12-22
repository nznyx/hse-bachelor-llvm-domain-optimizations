include(FetchContent)
find_program(LLD NAMES ld.lld ld.lld-23 HINTS "${LLVM_TOOLS_BINARY_DIR}" REQUIRED)

if(NOT CMAKE_C_COMPILER_ID STREQUAL "Clang" OR NOT CMAKE_CXX_COMPILER_ID STREQUAL "Clang" OR
   NOT CMAKE_C_COMPILER_VERSION MATCHES "^23[.]1[.]" OR NOT CMAKE_CXX_COMPILER_VERSION MATCHES "^23[.]1[.]")
  message(FATAL_ERROR "Use clang and clang++ from LLVM 23.1")
endif()

# Fetch sources without building the upstream tools or their own test suites.
function(fetch_source name url sha256)
  message(STATUS "Preparing ${name}")
  FetchContent_Declare(${name} URL "${url}" URL_HASH "SHA256=${sha256}" SOURCE_SUBDIR unused ${ARGN})
  FetchContent_MakeAvailable(${name})
  set(${name}_SOURCE_DIR "${${name}_SOURCE_DIR}" PARENT_SCOPE)
endfunction()

if("beast" IN_LIST BENCHMARKS OR "boost-json" IN_LIST BENCHMARKS)
  fetch_source(boost_headers https://archives.boost.io/release/1.90.0/source/boost_1_90_0.tar.bz2
    49551aff3b22cbc5c5a9ed3dbc92f0e23ea50a0f7325b0d198b705e8ee3fc305)
  set(BOOST_HEADERS "${boost_headers_SOURCE_DIR}")
endif()

function(benchmark)
  cmake_parse_arguments(B "" "DATASET" "DRIVER;PARSER;LIBRARIES" ${ARGN})
  if(NOT B_DATASET)
    set(B_DATASET "${bench}")
  endif()

  # Compile the timer and the consumer once, even when building all modes.
  add_library(${bench}-driver OBJECT ${B_DRIVER})
  target_compile_options(${bench}-driver PRIVATE -O3 -g -fno-lto)

  set(parser_sources)
  foreach(unit IN LISTS B_PARSER)
    cmake_path(ABSOLUTE_PATH unit OUTPUT_VARIABLE path)
    list(APPEND parser_sources "${path}")
  endforeach()

  set(variants ${MODES})
  if("PGO" IN_LIST variants)
    list(PREPEND variants train)
  endif()
  foreach(mode IN LISTS variants)
    # OBJECT_DEPENDS on a profile or plugin must apply only to this variant.
    add_subdirectory("${PROJECT_SOURCE_DIR}/bench/variant" "${mode}")
  endforeach()
endfunction()
