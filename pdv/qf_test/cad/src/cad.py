# ==============================================================================
# @brief CAD qualification.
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
import sys
from pathlib import Path

# ------------------------------------------------------------------------------
# External library imports
# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------
# Project-specific imports
# ------------------------------------------------------------------------------
sys.path.insert(
  0, str(Path(__file__).resolve().parents[2] / "qf_test_common/src")
)

from qf_test_common import LORA
from qf_test_common import Follow
from qf_test_common import configure
from qf_test_common import packet
from qf_test_common import run
from qf_test_common import transmit

# isort: split
import sys_test_common as bench

# ==============================================================================
# CONSTANTS
# ==============================================================================

# ==============================================================================
# CLASSES
# ==============================================================================

# ==============================================================================
# FUNCTIONS
# ==============================================================================


## @brief Exercise CAD detection, packet/timeout resume and interruption paths.
def check_cad(devices):
  a, b = devices
  profile = LORA | {"preamble_length": "128", "cad_timeout": "2"}
  for device in devices:
    configure(device, profile)

  with Follow(b, "cad") as active:
    active.state(3)
    active.collect(0.6)
    assert not active.output and active.result is None, active.events
    try:
      bench.command(a, "tx-continuous-preamble")
      active.reports("cad_detected")
      assert active.finish() == "event=cad_detected\n"
      assert ("wire", bench.product_cli.encode_frame(8)) not in active.events
    finally:
      bench.command(a, "stop")
  bench.idle(a)
  bench.idle(b)

  configure(b, profile | {"cad_exit_mode": "receive_on_detection"})
  with Follow(b, "cad") as active:
    active.state(3)
    for index in range(2):
      expected = bytes((index,)) + bytes(range(31))
      transmit(a, expected)
      rows = active.reports("rx_packet", index + 1)
      packets = [row for row in rows if row["event"] == "rx_packet"]
      packet(packets[index], expected, "lora")
      assert sum(row["event"] == "cad_detected" for row in rows) == index + 1
      bench.idle(a)
      active.state(3)
      assert active.result is None

    try:
      bench.command(a, "tx-continuous-preamble")
      active.reports("cad_detected", 3)
    finally:
      bench.command(a, "stop")
    # No packet stimulus: wait beyond finite receive timeout, then establish
    # resumed scanning by a fresh detection followed by exact packet reception.
    active.collect(2.3)
    assert active.output.count("event=rx_packet") == 2, active.output
    assert active.result is None
    expected = bytes(reversed(range(32)))
    transmit(a, expected)
    rows = active.reports("rx_packet", 3)
    packet(
      [row for row in rows if row["event"] == "rx_packet"][2], expected, "lora"
    )
    assert active.output.count("event=cad_detected") >= 4, active.output
    active.inject(8)
    active.finish()
  bench.idle(b)

  # STOP, different-operation preemption and Ctrl-C, in quiet scans and in a
  # receive window held open with preamble. Each peer emission has a finally.
  for receiving in (False, True):
    for ending in ("stop", "preempt", "interrupt"):
      configure(
        b,
        profile
        | {
          "cad_exit_mode": "receive_on_detection",
          "cad_timeout": "8",
        },
      )
      with Follow(b, "cad") as active:
        active.state(3)
        try:
          if receiving:
            bench.command(a, "tx-continuous-preamble")
            active.reports("cad_detected")
          if ending == "interrupt":
            active.interrupt()
          else:
            active.inject(8 if ending == "stop" else 6)
            active.finish()
        finally:
          bench.command(a, "stop")
      expected_state = "continuous_wave_tx" if ending == "preempt" else "idle"
      assert (
        bench.diagnostic_state(bench.command(b, "get-diagnostics"))
        == expected_state
      )
      bench.command(b, "stop")
      bench.idle(b)


## @brief Independently flash A and execute CAD qualification.
def test_cad():
  run(check_cad)
