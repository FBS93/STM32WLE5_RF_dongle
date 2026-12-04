# ==============================================================================
# @brief Configuration and CLI qualification.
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

from qf_test_common import BPSK
from qf_test_common import FSK
from qf_test_common import LORA
from qf_test_common import MSK
from qf_test_common import Follow
from qf_test_common import configure
from qf_test_common import options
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


## @brief Validate actual CLI writes independently on a host pseudo-terminal.
def check_cli_encoding():
  import binascii
  import contextlib
  import io
  import os
  import pty
  import select
  import struct
  import time

  cli = bench.product_cli
  master, slave = pty.openpty()
  device = os.ttyname(slave)

  ## @brief Require a complete wire request before the request_sent record.
  class WireOutput(io.StringIO):
    ## @brief Observe bytes already transmitted when stdout is written.
    def write(self, text):
      if text.startswith("event=request_sent"):
        self.wire = bytearray()
        deadline = time.monotonic() + 1
        while not self.wire or self.wire[-1] != 0:
          remaining = deadline - time.monotonic()
          assert remaining > 0, self.wire.hex()
          assert select.select([master], [], [], remaining)[0]
          self.wire.extend(os.read(master, 4096))
      return super().write(text)

  # Independent baseline fixtures in REQ_INTERFACE_1 payload order. Keep the
  # literal encodings separate from the product's descriptor/encoder tables.
  common = "00004036 20 f7"
  framing = "20 1234567800000000 00 2a ff 02 ffff 2110 00 ff01 02"
  rx = "00 00c409 000000 d00700"
  fixtures = (
    (
      LORA,
      "01 " + common + " 07 04 01 00 0800 00 01 00 2414"
      " 00e204 00 02 02 16 0a 00 a00f00 " + rx,
    ),
    (
      FSK,
      "00 "
      + common
      + " 50c300 008000 00 1a 4000 00e204 00 05 "
      + framing
      + " "
      + rx,
    ),
    (MSK, "03 " + common + " e80300 00 4000 00e204 00 " + framing),
    (BPSK, "02 " + common + " aa0a1a 00e204"),
  )
  # REQ_PARAMETER_2/35 endpoints, confined to this locally created PTY.
  # These copies never reach configure(), restoration or any radio operation.
  fixtures += (
    (
      FSK
      | {
        "generic_bit_rate_bps": "44383",
        "fsk_receive_bandwidth_k_hz": "117.3",
      },
      fixtures[1][1].replace("50c300 008000 00 1a", "5fad00 008000 00 0b", 1),
    ),
    (
      LORA | {"rf_frequency_hz": "150000000", "tx_output_power_dbm": "-9"},
      fixtures[0][1].replace(common, "00006009 20 f7", 1),
    ),
    (
      LORA | {"rf_frequency_hz": "960000000", "tx_output_power_dbm": "22"},
      fixtures[0][1].replace(common, "0000003c 20 16", 1),
    ),
  )
  try:
    # Independent byte expectations from REQ_INTERFACE_1; no RF or acceptance
    # is inferred from this deliberately host-only transport observation.
    # Do not use the hardware options() helper: it deliberately forbids power
    # above -9 dBm. Keep that guard unchanged and serialize these local copies.
    cases = [
      (
        (
          "set-config",
          *[
            part
            for key, value in profile.items()
            for part in ("--" + key.replace("_", "-"), value)
          ],
        ),
        1,
        bytes.fromhex(raw),
      )
      for profile, raw in fixtures
    ]
    cases += [
      (("stop",), 8, b""),
      (("tx-continuous-wave",), 6, b""),
      (("tx-continuous-preamble",), 7, b""),
      (
        (
          "calibrate",
          "--image-calibration-lower-frequency-hz",
          "864000000",
          "--image-calibration-upper-frequency-hz",
          "872000000",
        ),
        2,
        b"\xd8\xda",
      ),
      (("tx-packet", "--tx-packet-data", ""), 3, b""),
      (
        ("tx-packet", "--tx-packet-data", bytes(range(255)).hex()),
        3,
        bytes(range(255)),
      ),
    ]
    for args, request, payload in cases:
      output, errors = WireOutput(), io.StringIO()
      with (
        contextlib.redirect_stdout(output),
        contextlib.redirect_stderr(errors),
      ):
        code = cli.main(["--device", device, *args])
      assert code == 0 and not errors.getvalue(), (code, errors.getvalue())
      assert output.getvalue() == f"event=request_sent command={args[0]}\n"
      wire = bytes(output.wire)
      assert wire[-1:] == b"\x00" and b"\x00" not in wire[:-1], wire.hex()
      # Independent COBS decoding, not the product's decoder as its own oracle.
      encoded = wire[:-1]
      decoded = bytearray()
      position = 0
      while position < len(encoded):
        count = encoded[position]
        assert count and position + count <= len(encoded), wire.hex()
        decoded.extend(encoded[position + 1 : position + count])
        position += count
        if count < 255 and position < len(encoded):
          decoded.append(0)
      expected = struct.pack("<HH", request, len(payload)) + payload
      expected += struct.pack("<H", binascii.crc_hqx(expected, 0))
      assert bytes(decoded) == expected, (decoded.hex(), expected.hex())
  finally:
    os.close(master)
    os.close(slave)

  # Instrument access, not successful replies: invalid arguments must never
  # reach open_serial, even when a real device path was explicitly provided.
  original = cli.open_serial
  accessed = []

  ## @brief Fail if rejected CLI input reaches the transport.
  def forbidden_open(path):
    accessed.append(path)
    raise AssertionError("Invalid arguments reached device access")

  cli.open_serial = forbidden_open
  try:
    bad_profiles = (
      LORA | {"tx_output_power_dbm": "-10"},
      LORA | {"lora_spreading_factor": "4"},
      LORA | {"lora_spreading_factor": "5", "preamble_length": "8"},
      LORA | {"rf_frequency_hz": "300000000", "lora_bandwidth_k_hz": "500"},
      LORA
      | {
        "rx_mode": "duty_cycle",
        "rx_duty_cycle_rx_period": "0.000015625",
        "rx_duty_cycle_sleep_period": "0",
      },
      FSK | {"generic_bit_rate_bps": "300001"},
      FSK | {"fsk_receive_bandwidth_k_hz": "4.8"},
      FSK
      | {
        "generic_bit_rate_bps": "44384",
        "fsk_receive_bandwidth_k_hz": "117.3",
      },
      FSK
      | {"payload_length_bytes": "255", "generic_address_filtering": "node"},
      FSK | {"generic_sync_word": "AB"},
      FSK | {"generic_frequency_deviation_hz": "25000.1"},
    )
    cases = [["get-config"], ["--device", device, "unsupported"]]
    cases += [
      [
        "--device",
        device,
        "set-config",
        *[
          part
          for key, value in profile.items()
          for part in ("--" + key.replace("_", "-"), value)
        ],
      ]
      for profile in bad_profiles
    ]
    cases += [
      ["--device", device, "tx-packet", "--tx-packet-data", value]
      for value in ("AB", "0", "00 ", "00" * 256)
    ]
    cases += [
      [
        "--device",
        device,
        "calibrate",
        "--image-calibration-lower-frequency-hz",
        lower,
        "--image-calibration-upper-frequency-hz",
        upper,
      ]
      for lower, upper in (
        ("872000000", "864000000"),
        ("148000000", "872000000"),
      )
    ]
    for args in cases:
      output, errors = io.StringIO(), io.StringIO()
      with (
        contextlib.redirect_stdout(output),
        contextlib.redirect_stderr(errors),
      ):
        code = cli.main(args)
      assert code != 0 and not output.getvalue() and errors.getvalue(), args
    assert not accessed, accessed
  finally:
    cli.open_serial = original


## @brief Exercise complete blocks and invalid requests without disturbing RX.
def check_config(devices):
  import binascii

  a, b = devices
  check_cli_encoding()
  for profile in (LORA, FSK, MSK, BPSK):
    configure(a, profile)
  # BPSK frame construction has no specified frame format in the requirement;
  # do not invent one. Both rates are read back without pretending RF evidence.
  for rate in ("100", "600"):
    configure(a, BPSK | {"bpsk_bit_rate_bps": rate})
  # Targeted valid changes exercise inactive fields too, without a power sweep.
  configure(
    a,
    LORA
    | {
      "lora_spreading_factor": "12",
      "lora_bandwidth_k_hz": "7.81",
      "lora_coding_rate": "4/8",
      "lora_low_data_rate_optimize": "enabled",
      "lora_payload_crc_enabled": "disabled",
      "lora_symbol_timeout": "255",
      "tx_ramp_time_us": "3400",
      "cad_scan_symbol_count": "16",
      "cad_detection_peak_threshold": "255",
      "cad_detection_minimum_threshold": "0",
      "rx_timeout_control": "no_timeout",
      "rx_duty_cycle_sleep_period": "0",
    },
  )
  for device in devices:
    configure(device, LORA | {"rx_mode": "continuous"})

  cli = bench.product_cli
  profile = LORA | {"rx_mode": "continuous"}
  payload = cli.parse_arguments(
    ["--device", b, "set-config", *options(profile)]
  ).payload
  invalid_config = bytearray(payload)
  # SF4 is invalid; complete length and frame CRC remain valid.
  invalid_config[7] = 4
  bad_crc = bytearray(cli.cobs_decode(cli.encode_frame(0)[:-1]))
  bad_crc[-1] ^= 1
  bad_length = b"\x00\x00\x01\x00"
  bad_length += binascii.crc_hqx(bad_length, 0).to_bytes(2, "little")
  malformed = (
    b"\x05\x01\x00",  # Truncated COBS block.
    cli.cobs_encode(bad_crc) + b"\x00",
    cli.cobs_encode(bad_length) + b"\x00",
    cli.encode_frame(0, b"unexpected payload"),
    cli.encode_frame(1, invalid_config),
    cli.encode_frame(0x7FFF),
  )
  with Follow(b, "rx") as active:
    active.state(2)
    for index, frame in enumerate(malformed):
      start = len(active.events)
      active.pipe.send(("inject", frame))
      active.collect(0.15)
      assert all(
        event[0] != "response" or event[1] == 0x8002
        for event in active.events[start:]
      ), active.events[start:]
      active.inject(0)
      active.until(
        lambda: any(
          event[0] == "response" and event[1] == 0x8001
          for event in active.events[start:]
        )
      )
      replies = [
        event[2]
        for event in active.events[start:]
        if event[0] == "response" and event[1] == 0x8001
      ]
      assert replies == [payload], replies
      active.state(2)
      expected = bytes((index,)) + bytes(range(31))
      transmit(a, expected)
      packet(active.reports("rx_packet", index + 1)[index], expected, "lora")
      bench.idle(a)

    replacement = LORA | {"lora_synchronization_word": "public"}
    valid = cli.parse_arguments(
      ["--device", b, "set-config", *options(replacement)]
    ).payload
    active.inject(1, valid)
    active.finish()
  bench.idle(b)
  assert bench.command(b, "get-config") == [{"event": "config"} | replacement]


## @brief Independently flash A and execute configuration qualification.
def test_config_cli():
  run(check_config, (check_cli_encoding,))
