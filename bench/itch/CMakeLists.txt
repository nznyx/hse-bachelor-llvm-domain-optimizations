fetch_source(cpptrader https://codeload.github.com/chronoxor/CppTrader/tar.gz/3815893630abe5cd2281c9fd3c6775808820b763
  43c954dd801ab8c0fbe84b6fcc680b0d8924c2be738abc6d2df215968987fe3b
  PATCH_COMMAND patch --forward -p1 -i "${CMAKE_CURRENT_SOURCE_DIR}/timestamp.patch")
fetch_source(cppcommon https://codeload.github.com/chronoxor/CppCommon/tar.gz/9eba9ba6034a2b408a50fb84593adb8730e5e954
  3b942fe8b99da8ed9f3e4ac2faff2be0ae2ffed31733dd9ac4302e2444ddf846)
set(parser "${cpptrader_SOURCE_DIR}/source/trader/providers/nasdaq/itch_handler.cpp")
include_directories(SYSTEM "${cpptrader_SOURCE_DIR}/include" "${cppcommon_SOURCE_DIR}/include")
add_compile_definitions(NDEBUG)
benchmark(DRIVER ../main.cpp benchmark.cpp PARSER "${parser}")
