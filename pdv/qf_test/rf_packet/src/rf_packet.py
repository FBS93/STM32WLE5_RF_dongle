# ==============================================================================
# @brief Packet qualification.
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
from qf_test_common import MSK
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


## @brief Compare both directions and selected framing/filtering variants.
def check_packets(devices):
  a, b = devices
  for profile in (
    LORA,
    LORA | {"lora_header_mode": "implicit"},
    LORA
    | {"lora_invert_iq": "inverted", "lora_synchronization_word": "public"},
    FSK,
  ):
    for device in devices:
      configure(device, profile)
    transfer(a, b, bytes(range(32)), profile["packet_type"])
    transfer(b, a, bytes(reversed(range(32))), profile["packet_type"])

  # Maximum-length variable GFSK; matched CRC and whitening on both nodes.
  gfsk = FSK | {
    "generic_payload_length_mode": "variable",
    "payload_length_bytes": "255",
    "generic_pulse_shape": "gaussian_bt_0_5",
    "generic_crc_type": "crc16_inverted",
    "generic_whitening_enabled": "enabled",
    "operation_timeout": "disabled",
  }
  for device in devices:
    configure(device, gfsk)
  transfer(a, b, bytes(range(255)), "fsk")
  transfer(a, b, b"short", "fsk")

  for filtering in ("node", "node_and_broadcast"):
    profile = gfsk | {
      "payload_length_bytes": "254",
      "generic_address_filtering": filtering,
      "operation_timeout": "5",
      "rx_mode": "continuous",
    }
    for device in devices:
      configure(device, profile)
    with Follow(b, "rx") as active:
      active.state(2)
      transmit(a, b"node")
      packet(active.reports("rx_packet")[0], b"node", "fsk")
      configure(a, profile | {"generic_node_address": "41"})
      transmit(a, b"unmatched")
      active.collect(0.5)
      assert len(record_lines(active.output)) == 1, active.output
      expected = (
        b"broadcast"
        if filtering == "node_and_broadcast"
        else b"recovery"
      )
      configure(
        a,
        profile
        | {
          "generic_node_address": (
            "255" if filtering == "node_and_broadcast" else "42"
          )
        },
      )
      transmit(a, expected)
      packet(active.reports("rx_packet", 2)[1], expected, "fsk")
      active.inject(8)
      active.finish()
    bench.idle(b)

  # A too-short TX timeout is only a recovery oracle, not measured RF cutoff.
  for device in devices:
    configure(device, LORA | {"operation_timeout": "0.000015625"})
  transmit(a, bytes(range(32)))
  bench.idle(a)
  for device in devices:
    configure(device, LORA)
  transfer(a, b, bytes(range(32)), "lora")

  # MSK/GMSK control only: no claim about the emitted modulation or frame.
  for shape in ("none", "gaussian_bt_0_5"):
    configure(a, MSK | {"generic_pulse_shape": shape})
    transmit(a, b"control")
    bench.idle(a)


## @brief Independently flash A and execute the packet qualification scenario.
def test_rf_packet():
  run(check_packets)
