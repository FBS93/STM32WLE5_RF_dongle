# QUALIFICATION_TEST_6

## calibration overview

Validate host-visible readiness after a calibration request and a subsequent known LoRa transfer.

Upstream traceability:
- [REQ_PRODUCT_1](../../../req/req_product.md#req_product_1)
- [REQ_INTERFACE_1](../../../req/req_interfaces.md#req_interface_1), [REQ_INTERFACE_2](../../../req/req_interfaces.md#req_interface_2)
- [REQ_CLI_2](../../../req/req_cli.md#req_cli_2), [REQ_CLI_4](../../../req/req_cli.md#req_cli_4), [REQ_CLI_7](../../../req/req_cli.md#req_cli_7)
- [REQ_PARAMETER_38](../../../req/req_parameters.md#req_parameter_38), [REQ_PARAMETER_39](../../../req/req_parameters.md#req_parameter_39), [REQ_PARAMETER_46](../../../req/req_parameters.md#req_parameter_46), [REQ_PARAMETER_47](../../../req/req_parameters.md#req_parameter_47)

Status: approved

## Use case

Steps:
1. Apply matching LoRa profiles to A/B at 868 MHz and -9 dBm.
2. Request calibration on A over the representable interval 864–872 MHz and observe eventual idle with no recorded radio errors.
3. Transfer a known 32-byte LoRa payload from A to B, compare every received byte and observe both devices idle afterward.

## Verification scope

Readiness and functional LoRa transfer after the request, not proof of correct calibration execution or physical calibration quality. Polling need not catch the transient calibration state. Calibration payload encoding and invalid-interval rejection are covered by [config_cli](../../config_cli/doc/config_cli.md).
