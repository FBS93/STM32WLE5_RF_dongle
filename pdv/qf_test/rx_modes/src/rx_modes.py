# ==============================================================================
# @brief RX lifetime qualification.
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

from qf_test_common import FSK
from qf_test_common import LORA
from qf_test_common import Follow
from qf_test_common import configure
from qf_test_common import packet
from qf_test_common import record_lines
from qf_test_common import run
from qf_test_common import transfer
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


## @brief Exercise finite, infinite, repeated and interrupted reception.
def check_rx(devices):
  import os
  import time

  a, b = devices
  for baseline in (LORA, FSK):
    packet_type = baseline["packet_type"]
    for device in devices:
      configure(device, baseline)
    transfer(a, b, bytes(range(32)), packet_type)

    configure(b, baseline | {"rx_timeout_control": "0.25"})
    with Follow(b, "rx") as active:
      assert active.finish() == ""
    bench.idle(b)

    configure(b, baseline | {"rx_timeout_control": "no_timeout"})
    with Follow(b, "rx") as active:
      active.state(2)
      active.collect(0.6)
      assert active.result is None and not active.output, active.events
      active.interrupt()
    bench.idle(b)
    transfer(a, b, bytes(reversed(range(32))), packet_type)

    for mode, period in (
      ("continuous", "until_packet"),
      ("duty_cycle", "0.25"),
      ("duty_cycle", "until_packet"),
    ):
      configure(
        b,
        baseline
        | {
          "rx_mode": mode,
          "rx_duty_cycle_rx_period": period,
          "rx_duty_cycle_sleep_period": "0.03125",
        },
      )
      with Follow(b, "rx") as active:
        active.state(2)
        for index in range(2):
          expected = bytes((index,)) + bytes(range(31))
          # Repeat across listening opportunities, but never count duplicates
          # as a distinct successful payload. This is not a timing measurement.
          deadline = time.monotonic() + 4
          while True:
            transmit(a, expected)
            bench.idle(a)
            active.collect(0.15)
            reports = record_lines(active.output)
            if any(
              row.get("rx_packet_data") == expected.hex() for row in reports
            ):
              break
            assert time.monotonic() < deadline, active.events
          packet(
            next(
              row for row in reports if row["rx_packet_data"] == expected.hex()
            ),
            expected,
            packet_type,
          )
          active.state(2)
          assert active.result is None, active.events
        active.inject(8)
        active.finish()
      bench.idle(b)

    # Different-operation preemption; only the existing reader owns B.
    configure(b, baseline | {"rx_mode": "continuous"})
    with Follow(b, "rx") as active:
      active.state(2)
      active.inject(6)
      active.finish()
    assert (
      bench.diagnostic_state(bench.command(b, "get-diagnostics"))
      == "continuous_wave_tx"
    )
    bench.command(b, "stop")
    bench.idle(b)
    with Follow(b, "rx") as active:
      active.state(2)
      active.interrupt()
    bench.idle(b)

    # Keep one protocol owner while checking silence after STOP.
    with Follow(b, "rx") as active:
      active.state(2)
      active.inject(8)
      active.finish()
    fd = bench.product_cli.open_serial(b)
    try:
      reader = bench.product_cli.FrameReader(fd)
      transmit(a, bytes(reversed(range(32))))
      try:
        report = reader.read(time.monotonic() + 0.3)
      except TimeoutError:
        pass
      else:
        raise AssertionError(("Unexpected idle report", report))
    finally:
      os.close(fd)
    configure(b, baseline)
    transfer(a, b, bytes(reversed(range(32))), packet_type)


## @brief Independently flash A and execute RX qualification.
def test_rx_modes():
  run(check_rx)
