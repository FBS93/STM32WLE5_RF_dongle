# SYS_INTEGRATION_TEST_1

## usb_control overview

Validate the real host CLI/controller USB control exchange: complete representative configuration writes, exact configuration responses and error-free idle diagnostics, including STOP. No RF transmission is requested.

Upstream traceability:
- [SYS_ARCH_COMPONENT_1 — controller](../../../arch/sys_components.md#sys_arch_component_1)
- [SYS_ARCH_COMPONENT_2 — host CLI](../../../arch/sys_components.md#sys_arch_component_2)
- [SYS_ARCH_INTERFACE_1 — USB](../../../arch/sys_interfaces.md#sys_arch_interface_1)
- [USB control dynamic view — request with/without response](../../../arch/sys_usb_control_sequence_diagram.md#diagram)
- [SYS_ARCH_DESIGN_1 — system modes](../../../arch/sys_designs.md#sys_arch_design_1): IDLE configuration/query/STOP self-transitions only.
- [SYS_ARCH_PARAMETER_46 — active operation](../../../arch/sys_parameters.md#sys_arch_parameter_46)
- [SYS_ARCH_PARAMETER_47 — radio errors](../../../arch/sys_parameters.md#sys_arch_parameter_47)

The complete LoRa readback covers [SYS_ARCH_PARAMETER_1](../../../arch/sys_parameters.md#sys_arch_parameter_1), [2](../../../arch/sys_parameters.md#sys_arch_parameter_2), [3](../../../arch/sys_parameters.md#sys_arch_parameter_3), [4](../../../arch/sys_parameters.md#sys_arch_parameter_4), [5](../../../arch/sys_parameters.md#sys_arch_parameter_5), [6](../../../arch/sys_parameters.md#sys_arch_parameter_6), [7](../../../arch/sys_parameters.md#sys_arch_parameter_7), [13](../../../arch/sys_parameters.md#sys_arch_parameter_13), [14](../../../arch/sys_parameters.md#sys_arch_parameter_14), [15](../../../arch/sys_parameters.md#sys_arch_parameter_15), [16](../../../arch/sys_parameters.md#sys_arch_parameter_16), [17](../../../arch/sys_parameters.md#sys_arch_parameter_17), [30](../../../arch/sys_parameters.md#sys_arch_parameter_30), [31](../../../arch/sys_parameters.md#sys_arch_parameter_31), [32](../../../arch/sys_parameters.md#sys_arch_parameter_32), [33](../../../arch/sys_parameters.md#sys_arch_parameter_33), [34](../../../arch/sys_parameters.md#sys_arch_parameter_34), [35](../../../arch/sys_parameters.md#sys_arch_parameter_35), [36](../../../arch/sys_parameters.md#sys_arch_parameter_36) and [37](../../../arch/sys_parameters.md#sys_arch_parameter_37), as configuration transport/storage, not exhaustive RF semantics.

Status: approved

## Use case

Steps (CLI commands must succeed without stderr diagnostics):
1. Apply the full [representative profile](../../sys_test_common/src/sys_test_common.py), first with public LoRa synchronization word, read/compare every field and confirm error-free idle.
2. Apply the complete intended profile (private synchronization word), read/compare every field and confirm error-free idle.
3. Send STOP, confirm error-free idle and verify the full profile is still unchanged.

## Verification scope

Representative LoRa configuration transport/storage and IDLE configuration/query/STOP self-transitions; no RF transmission, parameter-boundary sweep or active-mode validation.
