# SW_INTEGRATION_TEST_10

## stack_watermark overview

Measure the product MSP stack watermark through J-Link/SWD under bounded [CLI](../../../../cli/cli.md) operations and real LoRa/FSK packet reception.

Upstream traceability:
- [SW_ARCH_DESIGN_2](../../../../arch/sw_designs.md#sw_arch_design_2)

Status: approved

## Use case

Use the common [development setup](../../../../../README.md#development-setup): `RF_DONGLE_A` is the debugger-connected DUT; `RF_DONGLE_B` is the preprogrammed CLI peer. Select distinct FT230X product VCPs, not the logging UART, and leave other debug/UART clients inactive. Only A is programmed.

Steps:
1. Load and verify the product ELF without firmware instrumentation; establish the watermark at `main` entry.
2. Without intermediate halts, run three cycles of LoRa and FSK configuration/readback, finite single RX timeout and calibration.
3. For each profile and cycle, receive one packet in single RX and two distinct packets each in continuous and duty-cycle RX (`until_packet`), with STOP/idle between modes. The peer sends 255-byte packets (the maximum [payload length](../../../../../pdv/req/req_parameters.md#req_parameter_3), address filtering disabled) at verified −9 dBm; the DUT never transmits. Require RX readiness, exact reported length/content and error-free expected state after reception.
4. STOP both nodes and confirm error-free idle before halting the DUT and capturing the stack.
5. Report capacity, used/free bytes and free percentage; require at least 30% free. Resume/disconnect the DUT and confirm both nodes idle.

## Verification scope

The 30% margin is a test acceptance criterion, not an architecture requirement. Capacity is derived from the ELF; initially unpainted and final MSP-reserved bytes count as used. Packet failures fail the test independently of stack margin.

Startup before `main`, unwritten transient reservations and writes identical to the pattern are not measured. RX loads are representative, not exhaustive RF qualification or a worst-case stack bound. Debug overhead remains; RF idle does not establish internal quiescence.
