fetch_source(jq_lexer https://github.com/jqlang/jq/releases/download/jq-1.8.1/jq-1.8.1.tar.gz
  2be64e7129cecb11d5906290eba10af694fb9e3e7f9fc208a311dc33ca837eb0)

set(src "${jq_lexer_SOURCE_DIR}/src")
set(runtime jv.c jv_alloc.c jv_aux.c jv_dtoa.c jv_dtoa_tsd.c jv_parse.c jv_print.c jv_unicode.c util.c)
list(TRANSFORM runtime PREPEND "${src}/")
include_directories("${src}" "${jq_lexer_SOURCE_DIR}/vendor")
add_compile_definitions(USE_DECNUM HAVE_PTHREAD_KEY_CREATE HAVE_PTHREAD_ONCE HAVE_ATEXIT)
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
  add_compile_definitions(_GNU_SOURCE HAVE_MEMMEM)
  # util.c serves both the lexer and the interpreter. Drop the unused CLI
  # functions even when profile instrumentation keeps their object file alive.
  add_compile_options(-ffunction-sections -fdata-sections)
  add_link_options("LINKER:--gc-sections")
endif()
if(CMAKE_C_BYTE_ORDER STREQUAL "BIG_ENDIAN")
  add_compile_definitions(IEEE_MC68k)
else()
  add_compile_definitions(IEEE_8087)
endif()
find_package(Threads REQUIRED)
benchmark(DRIVER ../main.cpp ../lexer.cpp scan.c
  PARSER "${src}/lexer.c" ${runtime} "${jq_lexer_SOURCE_DIR}/vendor/decNumber/decContext.c"
  "${jq_lexer_SOURCE_DIR}/vendor/decNumber/decNumber.c" LIBRARIES m Threads::Threads)
