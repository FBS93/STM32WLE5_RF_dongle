# ==============================================================================
# @brief Bidirectional real RF packet test.
#
# @copyright
# Copyright (c) 2026 FBS93.
# See the LICENSE file of this project for license details.
# This notice shall be retained in all copies or substantial portions
# of the software.
#
# @warning
# This software is provided "as is", without any express or implied warranty.
# The user assumes all responsibility for its use and any consequences.
# ==============================================================================

# ==============================================================================
# IMPORTS
# ==============================================================================

# ------------------------------------------------------------------------------
# Standard library imports
# ------------------------------------------------------------------------------
import os
import sys
import time
from pathlib import Path

# ------------------------------------------------------------------------------
# External library imports
# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------
# Project-specific imports
# ------------------------------------------------------------------------------
sys.path.insert(
  0, str(Path(__file__).resolve().parents[2] / "sys_test_common/src")
)

from sys_test_common import command
from sys_test_common import configure
from sys_test_common import diagnostic_state
from sys_test_common import idle
from sys_test_common import product_cli
from sys_test_common import records
from sys_test_common import run_remote

# ==============================================================================
# CONSTANTS
# ==============================================================================

# ==============================================================================
# CLASSES
# ==============================================================================

# ==============================================================================
# FUNCTIONS
# ==============================================================================


##
# @brief Prepare both nodes and transfer one known packet per direction.
# @param[in] devices Explicit, distinct product VCPs A and B.
##
def check_rf(devices):
  for device in devices:
    configure(device)

  a, b = devices
  # Distinct directional payloads help reject stale reports after swapping
  # roles.
  for sender, receiver, expected in (
    (a, b, bytes(range(32))),
    (b, a, bytes(reversed(range(32)))),
  ):
    print(f"RF direction: {sender} -> {receiver}; {expected.hex()}", flush=True)

    # The stock one-shot `rx` CLI has no ready notification. Use its actual
    # transport/decoder in one owner, not a competing get-diagnostics process.
    serial_fd = product_cli.open_serial(receiver)
    try:
      reader = product_cli.FrameReader(serial_fd)
      request, packet_response = product_cli.COMMANDS["rx"]
      diag_request, diag_response = product_cli.COMMANDS["get-diagnostics"]

      product_cli.write_frame(serial_fd, product_cli.encode_frame(request))
      started = time.monotonic()
      ready_deadline = started + 2

      # Observe RX before transmitting; a successful USB write is not readiness.
      while True:
        assert time.monotonic() < ready_deadline, "RX readiness deadline"
        product_cli.write_frame(
          serial_fd, product_cli.encode_frame(diag_request)
        )

        response, payload = reader.read(ready_deadline)
        assert response == diag_response, ("Unexpected pre-TX report", response)
        text = product_cli.response_record(response, payload)
        print(f"RX readiness: {text}", flush=True)

        state = diagnostic_state(records(text))
        if state == "rx":
          break
        assert state == "idle", state
        time.sleep(0.02)

      assert command(
        sender, "tx-packet", "--tx-packet-data", expected.hex()
      ) == [{"event": "request_sent", "command": "tx-packet"}]

      # Absolute per-direction receive budget, never renewed by input fragments.
      response, payload = reader.read(started + 12)
      assert response == packet_response, (response, payload.hex())

      text = product_cli.packet_record(payload, "lora")
      print(text, flush=True)

      report = records(text)[0]
      assert report["event"] == "rx_packet", report
      assert int(report["received_packet_length_bytes"]) == len(expected), (
        report
      )
      assert bytes.fromhex(report["rx_packet_data"]) == expected, report
    finally:
      os.close(serial_fd)

    # RX descriptor is closed before the CLI can open that VCP again.
    idle(receiver)
    idle(sender)

  print("Bidirectional RF assertions complete; cleanup follows", flush=True)


## @brief Independently execute the RF packet test through existing HiL SSH.
def test_rf_packet():
  run_remote(check_rf, ("RF_DONGLE_A", "RF_DONGLE_B"))
