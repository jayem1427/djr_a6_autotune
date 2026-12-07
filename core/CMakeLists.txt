# SPDX-License-Identifier: GPL-3.0-or-later
# DJR A6 Autotune real-time core: libdjr_a6_autotune_rt (.so / .dll).
#
#   cmake -S core -B core/build
#   cmake --build core/build
#   ctest --test-dir core/build --output-on-failure
#
# The library is copied to djr_a6_autotune/lib/ where the Python binding
# (djr_a6_autotune/bus/rt.py) looks for it.
cmake_minimum_required(VERSION 3.28) # SOEM v2 needs 3.28
project(djr_a6_autotune_rt VERSION 0.1.0 LANGUAGES C)

option(DJR_A6_AUTOTUNE_WITH_SOEM "Build the EtherCAT transport on SOEM (GPLv3). OFF = simulator only" ON)
option(DJR_A6_AUTOTUNE_BUILD_TESTS "Build the C tests" ON)
option(DJR_A6_AUTOTUNE_SANITIZE "Build with AddressSanitizer + UBSan" OFF)
option(DJR_A6_AUTOTUNE_COPY_LIB "Copy the library into the Python package" ON)
set(DJR_A6_AUTOTUNE_SOEM_TAG "v2.0.1" CACHE STRING "SOEM git tag")

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE RelWithDebInfo CACHE STRING "" FORCE)
endif()

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_C_VISIBILITY_PRESET hidden)

if(DJR_A6_AUTOTUNE_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=undefined)
  add_link_options(-fsanitize=address,undefined)
endif()

set(RD_SOURCES
  src/rd_core.c
  src/rd_rt.c
  src/rd_pdo.c
  src/rd_platform.c
  src/sim/rd_sim.c
)

if(DJR_A6_AUTOTUNE_WITH_SOEM)
  include(FetchContent)
  set(SOEM_BUILD_SAMPLES OFF CACHE BOOL "" FORCE)
  set(BUILD_SHARED_LIBS OFF)
  FetchContent_Declare(soem
    GIT_REPOSITORY https://github.com/OpenEtherCATsociety/SOEM.git
    GIT_TAG ${DJR_A6_AUTOTUNE_SOEM_TAG}
    GIT_SHALLOW TRUE
    EXCLUDE_FROM_ALL
  )
  FetchContent_MakeAvailable(soem)
  list(APPEND RD_SOURCES src/rd_soem.c)
endif()

add_library(djr_a6_autotune_rt SHARED ${RD_SOURCES})
target_include_directories(djr_a6_autotune_rt PUBLIC include PRIVATE src)
target_compile_definitions(djr_a6_autotune_rt PRIVATE DJR_A6_AUTOTUNE_RT_BUILD)
set_target_properties(djr_a6_autotune_rt PROPERTIES C_VISIBILITY_PRESET hidden)

if(MSVC)
  target_compile_options(djr_a6_autotune_rt PRIVATE /W3 /D_CRT_SECURE_NO_WARNINGS)
  # C11 atomics are not needed on MSVC: rd_platform.h uses Interlocked there.
else()
  target_compile_options(djr_a6_autotune_rt PRIVATE
    -Wall -Wextra -Wshadow -Wstrict-prototypes -Wmissing-prototypes -Wpointer-arith -Wformat=2)
endif()

if(DJR_A6_AUTOTUNE_WITH_SOEM)
  target_compile_definitions(djr_a6_autotune_rt PRIVATE RD_WITH_SOEM)
  target_link_libraries(djr_a6_autotune_rt PRIVATE soem)
  if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    # keep SOEM's symbols out of our export table
    target_link_options(djr_a6_autotune_rt PRIVATE -Wl,--exclude-libs,ALL)
  endif()
endif()

if(WIN32)
  target_link_libraries(djr_a6_autotune_rt PRIVATE winmm)
  if(DJR_A6_AUTOTUNE_WITH_SOEM AND MSVC)
    # Npcap is only needed to talk to real drives. Delay-loading its DLLs lets
    # the library (and so the simulator) load on a PC that does not have it;
    # rd_packet_driver_ready() checks before anything calls into them.
    target_link_libraries(djr_a6_autotune_rt PRIVATE delayimp)
    target_link_options(djr_a6_autotune_rt PRIVATE /DELAYLOAD:wpcap.dll /DELAYLOAD:Packet.dll /IGNORE:4199)
  endif()
else()
  find_package(Threads REQUIRED)
  target_link_libraries(djr_a6_autotune_rt PRIVATE Threads::Threads m)
  if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    target_link_libraries(djr_a6_autotune_rt PRIVATE rt)
  endif()
endif()

if(DJR_A6_AUTOTUNE_COPY_LIB)
  set(RD_LIB_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../djr_a6_autotune/lib")
  add_custom_command(TARGET djr_a6_autotune_rt POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E make_directory "${RD_LIB_DIR}"
    COMMAND ${CMAKE_COMMAND} -E copy "$<TARGET_FILE:djr_a6_autotune_rt>" "${RD_LIB_DIR}/"
    COMMENT "Copying $<TARGET_FILE_NAME:djr_a6_autotune_rt> to djr_a6_autotune/lib")
endif()

# Test-only twin of the library: the same sources and the same SOEM, with the
# raw packet socket redirected into an emulated EtherCAT segment
# (tests/emu/rd_esc_emu.c). Opened as interface "emu0" by tests/core/test_emu_*.py.
# Never copied into the Python package.
if(DJR_A6_AUTOTUNE_BUILD_TESTS AND DJR_A6_AUTOTUNE_WITH_SOEM AND CMAKE_SYSTEM_NAME STREQUAL "Linux")
  add_library(djr_a6_autotune_rt_emu SHARED ${RD_SOURCES} tests/emu/rd_esc_emu.c)
  target_include_directories(djr_a6_autotune_rt_emu PUBLIC include PRIVATE src tests/emu)
  target_compile_definitions(djr_a6_autotune_rt_emu PRIVATE DJR_A6_AUTOTUNE_RT_BUILD RD_WITH_SOEM)
  target_compile_options(djr_a6_autotune_rt_emu PRIVATE -Wall -Wextra)
  target_link_libraries(djr_a6_autotune_rt_emu PRIVATE soem Threads::Threads m rt)
  target_link_options(djr_a6_autotune_rt_emu PRIVATE
    -Wl,--exclude-libs,ALL
    -Wl,--wrap=socket,--wrap=setsockopt,--wrap=ioctl,--wrap=bind,--wrap=send,--wrap=recv,--wrap=close)
endif()

if(DJR_A6_AUTOTUNE_BUILD_TESTS)
  enable_testing()
  add_executable(test_core tests/test_core.c)
  target_link_libraries(test_core PRIVATE djr_a6_autotune_rt)
  if(NOT WIN32)
    target_link_libraries(test_core PRIVATE m)
  endif()
  add_test(NAME core_sim COMMAND test_core)
  set_tests_properties(core_sim PROPERTIES TIMEOUT 300)
endif()
