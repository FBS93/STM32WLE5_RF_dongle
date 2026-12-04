# QUALIFICATION_TEST_5

## continuous_tx overview

Validate continuous-wave and continuous-preamble transmission control, including nonintrusive queries, STOP and preemption.

Upstream traceability:
- [REQ_PRODUCT_1](../../../req/req_product.md#req_product_1)
- [REQ_INTERFACE_1](../../../req/req_interfaces.md#req_interface_1)
- [REQ_CLI_2](../../../req/req_cli.md#req_cli_2), [REQ_CLI_4](../../../req/req_cli.md#req_cli_4), [REQ_CLI_7](../../../req/req_cli.md#req_cli_7)
- [REQ_PARAMETER_46](../../../req/req_parameters.md#req_parameter_46), [REQ_PARAMETER_47](../../../req/req_parameters.md#req_parameter_47)

Status: approved

## Use case

Steps:
1. Apply each LoRa, FSK and MSK profile at -9 dBm. Start continuous-wave TX and observe diagnostic operation `continuous_wave_tx`.
2. Read configuration and diagnostics without changing the active operation. Compare the complete configuration with the requested profile, then STOP and observe idle with no recorded radio errors.
3. Restart continuous-wave TX, observe its active state and apply a complete configuration to preempt it. Require idle and matching readback; always STOP and check idle during cleanup.
4. Repeat the same query, STOP, preemption and cleanup checks for continuous-preamble TX with diagnostic operation `continuous_preamble_tx`.

## Verification scope

Host-visible continuous-TX control and stable diagnostic states. State and readback do not prove carrier presence or power, preamble waveform, modulation, PA ramp or RF-range compliance. Uninduced faults and short-lived states are not verified.
