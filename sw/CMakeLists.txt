option(SW_U_TEST "Build product software unit tests" OFF)
option(SW_I_TEST "Build product software integration tests" OFF)
option(SYS_I_TEST "Register product system integration tests" OFF)
option(QF_TEST "Register product qualification tests" OFF)

if((SW_U_TEST OR SW_I_TEST OR SYS_I_TEST OR QF_TEST) AND NOT ECF_TEST_UTILITIES)
  message(FATAL_ERROR "Project tests require ECF_TEST_UTILITIES=ON.")
endif()

if(ECF_TARGET_PLATFORM STREQUAL "stm32wle5c8u6_platform")
  # Add project-specific target platform CMake configuration.
  include(src/${ECF_TARGET_PLATFORM}/cmake/platform.cmake)
  add_subdirectory(src/${ECF_TARGET_PLATFORM})

  # Add third-party source files.
  set(SX126X_ENABLE_BPSK ON)
  add_subdirectory(third_party)
endif()

add_subdirectory(ecf)

if(
  NOT DEFINED ECF_TARGET_PLATFORM
  OR ECF_TARGET_PLATFORM STREQUAL "stm32wle5c8u6_platform"
)
  # Add project-specific source files.
  add_subdirectory(src/rf_types)
  add_subdirectory(src/events)
  add_subdirectory(src/host_command_manager)
  add_subdirectory(src/error_handler)
  add_subdirectory(src/rf_manager)
  add_subdirectory(src/main)

  if(SW_I_TEST)
    add_subdirectory(src/i_test)
  endif()
endif()

if(SYS_I_TEST)
  add_subdirectory(../sys/i_test "${CMAKE_CURRENT_BINARY_DIR}/../sys/i_test")
endif()

if(QF_TEST)
  add_subdirectory(../pdv/qf_test "${CMAKE_CURRENT_BINARY_DIR}/../pdv/qf_test")
endif()
