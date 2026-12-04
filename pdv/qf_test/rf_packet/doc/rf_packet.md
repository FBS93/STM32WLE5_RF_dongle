# QUALIFICATION_TEST_2

## rf_packet overview

Validate packet TX/RX through the external RF ports in both directions, using LoRa and generic FSK/GFSK with a few representative framing variants, and host-visible MSK/GMSK TX control without peer reception.

Upstream traceability:
- [REQ_PRODUCT_1](../../../req/req_product.md#req_product_1)
- [REQ_INTERFACE_1](../../../req/req_interfaces.md#req_interface_1), [REQ_INTERFACE_2](../../../req/req_interfaces.md#req_interface_2)
- [REQ_CLI_2](../../../req/req_cli.md#req_cli_2), [REQ_CLI_4](../../../req/req_cli.md#req_cli_4), [REQ_CLI_7](../../../req/req_cli.md#req_cli_7)
- [REQ_PARAMETER_8](../../../req/req_parameters.md#req_parameter_8), [REQ_PARAMETER_10](../../../req/req_parameters.md#req_parameter_10)
- [REQ_PARAMETER_3](../../../req/req_parameters.md#req_parameter_3), [REQ_PARAMETER_14](../../../req/req_parameters.md#req_parameter_14), [REQ_PARAMETER_15](../../../req/req_parameters.md#req_parameter_15), [REQ_PARAMETER_16](../../../req/req_parameters.md#req_parameter_16), [REQ_PARAMETER_17](../../../req/req_parameters.md#req_parameter_17)
- [REQ_PARAMETER_18](../../../req/req_parameters.md#req_parameter_18), [REQ_PARAMETER_19](../../../req/req_parameters.md#req_parameter_19), [REQ_PARAMETER_20](../../../req/req_parameters.md#req_parameter_20), [REQ_PARAMETER_21](../../../req/req_parameters.md#req_parameter_21), [REQ_PARAMETER_22](../../../req/req_parameters.md#req_parameter_22), [REQ_PARAMETER_23](../../../req/req_parameters.md#req_parameter_23), [REQ_PARAMETER_24](../../../req/req_parameters.md#req_parameter_24), [REQ_PARAMETER_25](../../../req/req_parameters.md#req_parameter_25), [REQ_PARAMETER_26](../../../req/req_parameters.md#req_parameter_26), [REQ_PARAMETER_27](../../../req/req_parameters.md#req_parameter_27), [REQ_PARAMETER_28](../../../req/req_parameters.md#req_parameter_28), [REQ_PARAMETER_29](../../../req/req_parameters.md#req_parameter_29)
- [REQ_PARAMETER_37](../../../req/req_parameters.md#req_parameter_37), [REQ_PARAMETER_40](../../../req/req_parameters.md#req_parameter_40), [REQ_PARAMETER_41](../../../req/req_parameters.md#req_parameter_41), [REQ_PARAMETER_42](../../../req/req_parameters.md#req_parameter_42), [REQ_PARAMETER_43](../../../req/req_parameters.md#req_parameter_43), [REQ_PARAMETER_44](../../../req/req_parameters.md#req_parameter_44), [REQ_PARAMETER_45](../../../req/req_parameters.md#req_parameter_45)

Status: approved

## Use case

Steps:
1. Apply matching complete LoRa profiles to A/B and read them back. Use an explicit-header, CRC-enabled baseline, then an implicit-header variant with agreed length/coding/CRC. Include a matched inverted-IQ/public-sync variant to exercise settings that readback alone cannot validate.
2. Start single RX on B and establish readiness before A transmits a known byte pattern. Compare the received length and every byte, record RSSI and LoRa SNR, and observe return to idle. Reverse roles and use a distinct pattern so a stale report cannot satisfy the comparison.
3. Repeat both directions with FSK fixed-length framing. Exercise a variable-length GFSK variant in one direction with matched synchronization, CRC and whitening settings. Use a short payload and a maximum-length valid payload; respect the reduced maximum when address filtering is enabled. Check TX data lengths 0 and 255 in the independent request observations as well (REQ_PARAMETER_40), without multiplying the RF variants.
4. With FSK node filtering, send a node-addressed packet and then a nonmatching address; with node-and-broadcast filtering, also send a broadcast-addressed packet (REQ_PARAMETER_22/23/24). Compare the accepted packet content and length; observe no packet report for the nonmatching address, then demonstrate matched recovery. Use matched CRC and whitening settings in the valid framing variants (REQ_PARAMETER_25–29); a CRC mismatch is not a specified oracle for a particular report or error flag.
5. Exercise packet TX with timeout disabled and a finite timeout allowing completion (REQ_PARAMETER_37); verify exact peer reception, then idle. With a timeout shorter than packet airtime, observe eventual idle and a subsequent successful transfer. This checks recovery, not timeout enforcement or precise RF cutoff. Check RX length/data agreement, RSSI range/half-dB encoding, LoRa-only SNR range/quarter-dB signed encoding, and FSK-only status-bit representation (REQ_PARAMETER_41–45). Do not impose signal-quality thresholds or require every error flag to occur.
6. Configure MSK/GMSK TX with pulse shapes `none` and `gaussian_bt_0_5` at -9 dBm, submit the control payload and observe eventual idle with no recorded radio errors. This is TX control only: no reception, emitted-frame or pulse-shape validation is inferred.

## Verification scope

Functional bidirectional LoRa/FSK transfer, selected framing/filtering behavior and host-visible MSK/GMSK TX control, not an interoperability, sensitivity or full-band characterization. Report presence and encoding do not establish RSSI/SNR accuracy or coverage of every FSK status flag. MSK/GMSK waveform and emitted-frame correctness, BPSK physical TX and RF timing/range remain unverified. BPSK bit-rate readback is covered by [config_cli](../../config_cli/doc/config_cli.md).
