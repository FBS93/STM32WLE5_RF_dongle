# QUALIFICATION_TEST_4

## cad overview

Validate LoRa CAD scanning, both detection exit modes and the associated blocking CLI behavior using controlled peer activity.

Upstream traceability:
- [REQ_PRODUCT_1](../../../req/req_product.md#req_product_1)
- [REQ_INTERFACE_1](../../../req/req_interfaces.md#req_interface_1), [REQ_INTERFACE_2](../../../req/req_interfaces.md#req_interface_2)
- [REQ_CLI_4](../../../req/req_cli.md#req_cli_4), [REQ_CLI_6](../../../req/req_cli.md#req_cli_6), [REQ_CLI_7](../../../req/req_cli.md#req_cli_7)
- [REQ_PARAMETER_34](../../../req/req_parameters.md#req_parameter_34), [REQ_PARAMETER_41](../../../req/req_parameters.md#req_parameter_41), [REQ_PARAMETER_42](../../../req/req_parameters.md#req_parameter_42), [REQ_PARAMETER_46](../../../req/req_parameters.md#req_parameter_46)

Status: approved

## Use case

Steps:
1. Apply a matched LoRa profile with explicit CAD settings. With the peer quiet, start CAD and observe continued blocking and diagnostic operation `cad` without detection reports (REQ_INTERFACE_1, REQ_CLI_6). This does not directly observe individual scans.
2. In `stop_on_detection`, provide a detectable LoRa preamble from the peer. Observe `event=cad_detected`, idle and successful CLI termination without a STOP request.
3. In `receive_on_detection`, send a packet with sufficient preamble for detection and reception. Observe detection followed by the exact packet report, then resumed scanning and continued CLI blocking. Repeat to establish that subsequent detections/reports remain visible.
4. Start LoRa continuous preamble on the peer, observe detection, then STOP the peer before the configured finite CAD receive timeout, with no packet transmitted. Observe no packet report and continued CLI blocking; after the timeout, send a complete packet and observe a new detection and exact packet report to establish resumed scanning (REQ_INTERFACE_1, REQ_CLI_6). Choose a timeout long enough for host-controlled STOP; manual attenuation is not a timed stimulus.
5. During quiet scanning, stop or preempt CAD with a different operation/configuration through serialized request injection into the existing session; observe CLI termination (REQ_CLI_6). Repeat during a receive window held open by peer continuous preamble and a sufficiently long CAD timeout. Do not open a second CLI reader. Interrupt with Ctrl-C and capture STOP before nonzero process exit, then query idle after device release. Check detection/packet record formats against REQ_CLI_4.

## Verification scope

Functional CAD behavior for selected scan/threshold settings, including receive packet/timeout paths and interruption. This does not characterize detection probability, thresholds across all RF conditions or scan timing. See the [common setup](../../README.md) for the bench reference.
