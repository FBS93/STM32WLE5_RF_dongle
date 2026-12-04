# SYS_INTEGRATION_TEST_2

## rf_packet overview

Validate packet transfer across the controller RF ports and the host-visible RX result, once in each direction between two dongles. Verify exact packet length/bytes, then error-free idle on both nodes.

Upstream traceability:
- [SYS_ARCH_COMPONENT_1 — controller](../../../arch/sys_components.md#sys_arch_component_1), instantiated as A and B.
- [SYS_ARCH_COMPONENT_2 — host CLI](../../../arch/sys_components.md#sys_arch_component_2)
- [SYS_ARCH_INTERFACE_1 — USB](../../../arch/sys_interfaces.md#sys_arch_interface_1)
- [SYS_ARCH_INTERFACE_2 — half-duplex RF](../../../arch/sys_interfaces.md#sys_arch_interface_2)
- [RF operation dynamic view — TX and RX alternatives, including RX response to host](../../../arch/sys_rf_operation_sequence_diagram.md#diagram)
- [SYS_ARCH_DESIGN_1 — system modes](../../../arch/sys_designs.md#sys_arch_design_1): IDLE→RX/TX→IDLE for packet operations; STOP and configuration preparation.
- [SYS_ARCH_PARAMETER_40 — TX bytes](../../../arch/sys_parameters.md#sys_arch_parameter_40)
- [SYS_ARCH_PARAMETER_41 — RX length](../../../arch/sys_parameters.md#sys_arch_parameter_41)
- [SYS_ARCH_PARAMETER_42 — RX bytes](../../../arch/sys_parameters.md#sys_arch_parameter_42)
- [SYS_ARCH_PARAMETER_46 — active operation](../../../arch/sys_parameters.md#sys_arch_parameter_46)
- [SYS_ARCH_PARAMETER_47 — radio errors](../../../arch/sys_parameters.md#sys_arch_parameter_47)

Status: approved

## Use case

Steps:
1. Apply the complete [LoRa profile](../../sys_test_common/src/sys_test_common.py) separately on both nodes, read/compare every field and confirm error-free idle.
2. Start single RX on B and query its diagnostics until `active_rf_operation=rx` with zero errors, within 2 seconds; reject unexpected pre-TX reports.
3. A sends one 32-byte packet with bytes `00 01 … 1f`. B must report exactly 32 bytes and that sequence within 12 seconds from RX start. Log RSSI/SNR without imposing link-quality thresholds.
4. Require B and A to return to idle with zero errors.
5. Invert roles: A receives, B transmits `1f 1e … 00`, using the same readiness, exact-byte and final-state checks.

## Verification scope

One LoRa packet per direction, single RX only; no CAD, continuous RX, stress or RF characterization. Transient TX-state diagnostics are not verified.
