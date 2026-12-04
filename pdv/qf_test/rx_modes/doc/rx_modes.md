# QUALIFICATION_TEST_3

## rx_modes overview

Validate the observable lifetime of configured LoRa/FSK reception and its blocking CLI command, including packet completion, timeout, repeated reception and interruption.

Upstream traceability:
- [REQ_PRODUCT_1](../../../req/req_product.md#req_product_1)
- [REQ_INTERFACE_1](../../../req/req_interfaces.md#req_interface_1), [REQ_INTERFACE_2](../../../req/req_interfaces.md#req_interface_2)
- [REQ_CLI_4](../../../req/req_cli.md#req_cli_4), [REQ_CLI_5](../../../req/req_cli.md#req_cli_5), [REQ_CLI_7](../../../req/req_cli.md#req_cli_7)
- [REQ_PARAMETER_30](../../../req/req_parameters.md#req_parameter_30), [REQ_PARAMETER_31](../../../req/req_parameters.md#req_parameter_31), [REQ_PARAMETER_32](../../../req/req_parameters.md#req_parameter_32), [REQ_PARAMETER_46](../../../req/req_parameters.md#req_parameter_46)

Status: approved

## Use case

Steps:
1. For LoRa and FSK, start `single` RX with a finite timeout: send one known packet and observe one report, idle and successful CLI termination. Repeat without transmission and observe termination without a packet record. With `no_timeout`, observe that RX remains blocked until a packet or explicit interruption.
2. In `continuous`, send multiple distinct packets and observe each report while the command remains blocked (REQ_CLI_5). Observe its diagnostic queries and RX responses on the same session; do not start a second CLI reader. Noninterfering configuration queries are checked separately in config_cli.
3. In `duty_cycle`, choose finite listening/sleep periods satisfying the applicable preamble/header or sync constraint. Schedule repeated peer transmissions to span listening opportunities; observe multiple reports and continued RX. Also exercise the named `until_packet` listening value. Treat actual listening/sleep timing as separate physical evidence, not as proven by packet reception.
4. Stop active RX, then repeat with preemption by continuous-wave TX at the unchanged −9 dBm profile (REQ_INTERFACE_1, REQ_CLI_5). Use serialized request injection into the existing session, not a second CLI reader; observe original-command termination and the resulting operation. For Ctrl-C, capture STOP transmission before nonzero process exit, then query idle after the process releases the device. Send a peer packet while idle and observe no new RX report before starting a fresh RX exchange. Reports already in transit before STOP do not constitute a failure.

## Verification scope

Functional single/continuous/duty-cycle behavior and CLI termination, for representative LoRa/FSK profiles. Packet arrival alone does not establish duty-cycle timing or timeout precision. LoRa symbol-timeout behavior (REQ_PARAMETER_33) is not exercised or validated here; linked interface requirements do not imply USB electrical or RF-topology coverage. Same-type replacement between diagnostic polls is not used as a preemption oracle. Setup is described in the [README](../../README.md).
