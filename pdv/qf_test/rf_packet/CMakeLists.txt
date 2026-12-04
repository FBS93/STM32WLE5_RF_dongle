add_test(
  NAME qf_test_rf_packet
  COMMAND
    ${CMAKE_COMMAND} -E env
    "QF_PRODUCT_ELF=$<TARGET_FILE:stm32wle5_rf_dongle>" python3 -m pytest -q
    -s ${CMAKE_CURRENT_SOURCE_DIR}/src/rf_packet.py
)
set_tests_properties(
  qf_test_rf_packet
  PROPERTIES RESOURCE_LOCK hil_target TIMEOUT 300
)
