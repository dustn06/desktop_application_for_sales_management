cmake_minimum_required(VERSION 3.16)
project(storepos_vietqr LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(storepos_payment src/money.cpp src/vietqr_url.cpp)
target_include_directories(storepos_payment PUBLIC include)

add_executable(vietqr-url src/vietqr_url.cpp)
target_compile_definitions(vietqr-url PRIVATE STOREPOS_QR_CLI)
target_include_directories(vietqr-url PRIVATE include)

include(CTest)
if(BUILD_TESTING)
  add_executable(payment_test tests/payment_test.cpp src/money.cpp)
  target_include_directories(payment_test PRIVATE include)
  add_test(NAME payment_test COMMAND payment_test)
endif()
