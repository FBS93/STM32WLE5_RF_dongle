# ==============================================================================
# @brief Common remote access and public CLI helpers for system integration.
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
import contextlib
import glob
import inspect
import io
import os
import shlex
import subprocess
import sys
import time
import types
from pathlib import Path

# ------------------------------------------------------------------------------
# External library imports
# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------
# Project-specific imports
# ------------------------------------------------------------------------------

# ==============================================================================
# CONSTANTS
# ==============================================================================

## @brief Explicit FT230X product identities; never select the logging UART.
PRODUCT_PATTERN = "/dev/serial/by-id/usb-FTDI_FT230X_Basic_UART_*-if00-port0"
## @brief Complete representative LoRa profile, including inactive fields.
PROFILE = {
  "packet_type": "lora",
  "rf_frequency_hz": "868000000",
  "payload_length_bytes": "32",
  "tx_output_power_dbm": "-9",
  "lora_spreading_factor": "7",
  "lora_bandwidth_k_hz": "125",
  "lora_coding_rate": "4/5",
  "lora_low_data_rate_optimize": "disabled",
  "preamble_length": "8",
  "lora_header_mode": "explicit",
  "lora_payload_crc_enabled": "enabled",
  "lora_invert_iq": "standard",
  "lora_synchronization_word": "private",
  "operation_timeout": "5",
  "lora_symbol_timeout": "0",
  "tx_ramp_time_us": "40",
  "cad_scan_symbol_count": "4",
  "cad_detection_peak_threshold": "22",
  "cad_detection_minimum_threshold": "10",
  "cad_exit_mode": "stop_on_detection",
  "cad_timeout": "0.0625",
  "rx_mode": "single",
  "rx_timeout_control": "10",
  "rx_duty_cycle_rx_period": "until_packet",
  "rx_duty_cycle_sleep_period": "0.03125",
}
## @brief Namespace loaded with the unchanged CLI source on the VCP host.
product_cli = types.ModuleType("product_cli")

# ==============================================================================
# CLASSES
# ==============================================================================

# ==============================================================================
# FUNCTIONS
# ==============================================================================


##
# @brief Require an explicit bench setting before contacting the Raspberry Pi.
# @param[in] name Environment variable name.
# @return Configured nonempty value.
##
def required(name):
  value = os.getenv(name)
  assert value, f"Missing required environment variable: {name}"
  return value


##
# @brief Stream the actual CLI and test source over bounded SSH.
# @param[in] scenario Remote assertion function, using only shared helpers.
# @param[in] settings Environment variable names selecting product VCPs.
##
def run_remote(scenario, settings):
  peer = required("RPI_USER") + "@" + required("RPI_HOST")
  devices = [required(name) for name in settings]
  elf = Path(required("SYS_PRODUCT_ELF")).resolve()
  assert elf.is_file(), f"Build the sys_i_test preset first; missing ELF: {elf}"
  port = int(required("GDB_PORT"))
  assert 0 < port < 65536
  latency = float(required("NETWORK_LATENCY_TIMEOUT_S"))
  assert latency > 0, "Network deadline must be positive"
  required("GDB_SERVER_RUN_CMD")

  root = Path(__file__).resolve().parents[4]
  common = Path(__file__).read_text()
  # CTest's hil_target resource lock covers programming and scenario cleanup.
  flash_product(root, elf, port, latency)
  execute_remote(peer, devices, scenario, root, common)


##
# @brief Program A once through the configured GDB server and start the product.
# @param[in] root Workspace root.
# @param[in] elf Existing target Release ELF.
# @param[in] port Fixed bench GDB port connected only to A.
# @param[in] latency Network deadline budget.
##
def flash_product(root, elf, port, latency):
  subprocess.run(
    [str(root / ".vscode/tasks/run_target_gdb_server.sh")],
    check=True,
    timeout=15 + latency,
  )
  print(
    f"Flash node A: {elf}; debugger {required('RPI_HOST')}:{port}", flush=True
  )
  # J-Link reset halts the CPU; go starts it without a blocking GDB continue.
  # Detach releases the connection before the public USB scenario takes over.
  # fmt: off
  command = [
    "arm-none-eabi-gdb", "-nx", "-batch", str(elf),
    "-ex", f"target remote {required('RPI_HOST')}:{port}",
    "-ex", "monitor reset",
    "-ex", "monitor halt",
    "-ex", "load",
    "-ex", "monitor reset",
    "-ex", "monitor go",
    "-ex", "detach",
  ]
  # fmt: on
  subprocess.run(command, check=True, timeout=60)


##
# @brief Run the public CLI scenario only after successful flash/reset/start.
# @param[in] peer SSH destination.
# @param[in] devices Explicit product VCPs, A first.
# @param[in] scenario Remote assertion function.
# @param[in] root Workspace root.
# @param[in] common Shared remote source.
##
def execute_remote(peer, devices, scenario, root, common):
  source = (
    common
    + "\nexec("
    + repr((root / "sw/cli/cli.py").read_text())
    + ", product_cli.__dict__)\n"
    + inspect.getsource(scenario)
    + "\nwith owned_devices(sys.argv[1:]):\n"
    + f"  {scenario.__name__}(sys.argv[1:])\n"
  )

  command = [
    "flock",
    "-n",
    "/tmp/ew-hil-target.lock",
    "timeout",
    "--signal=INT",
    "--kill-after=20",
    "90",
    "python3",
    "-I",
    "-u",
    "-",
    *devices,
  ]

  print(f"Bench: {peer}; devices: {devices}", flush=True)
  try:
    result = subprocess.run(
      [
        "ssh",
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=10",
        peer,
        shlex.join(command),
      ],
      input=source,
      text=True,
      capture_output=True,
      timeout=125,
    )
  except subprocess.TimeoutExpired as error:
    print(f"SSH deadline: stdout={error.stdout!r} stderr={error.stderr!r}")
    raise

  print(result.stdout, end="", flush=True)
  print(result.stderr, end="", file=sys.stderr, flush=True)
  assert result.returncode == 0, f"Remote scenario failed: {result.returncode}"


##
# @brief Parse observable CLI records, retaining full output in the test log.
# @param[in] output CLI stdout.
# @return Parsed records.
##
def records(output):
  return [
    dict(field.split("=", 1) for field in line.split())
    for line in output.splitlines()
  ]


##
# @brief Execute the unmodified public CLI main, with no overlapping VCP owner.
# @param[in] device Explicit product VCP.
# @param[in] args Public command and options.
# @return Parsed stdout records; request_sent is only local transmission.
##
def command(device, *args):
  output = io.StringIO()
  errors = io.StringIO()

  print(f"CLI {device}: {shlex.join(args)}", flush=True)
  with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
    result = product_cli.main(["--device", device, *args])

  print(output.getvalue(), end="", flush=True)
  print(errors.getvalue(), end="", file=sys.stderr, flush=True)
  assert result == 0 and not errors.getvalue(), (
    result,
    output.getvalue(),
    errors.getvalue(),
  )
  return records(output.getvalue())


##
# @brief Require one error-free diagnostic record.
# @param[in] reply Parsed CLI diagnostic records.
# @return Observed RF operation.
##
def diagnostic_state(reply):
  assert len(reply) == 1, reply
  assert reply[0]["event"] == "diagnostics", reply
  assert reply[0]["radio_errors"] == "0000", reply
  return reply[0]["active_rf_operation"]


##
# @brief Await observable idle, not merely acceptance of a local write.
# @param[in] device Product VCP with no other owner.
##
def idle(device):
  deadline = time.monotonic() + 6
  while time.monotonic() < deadline:
    reply = command(device, "get-diagnostics", "--timeout", "1")
    if diagnostic_state(reply) == "idle":
      return
    time.sleep(0.05)

  raise AssertionError(f"Not idle: {device}; {reply}")


##
# @brief Apply all selected block fields and compare independent literal values.
# @param[in] device Product VCP.
# @param[in] profile Complete configuration, defaulting to representative LoRa.
##
def configure(device, profile=None):
  values = PROFILE if profile is None else profile
  options = [
    item
    for key, value in values.items()
    for item in ("--" + key.replace("_", "-"), value)
  ]

  assert command(device, "set-config", *options) == [
    {"event": "request_sent", "command": "set-config"}
  ]
  assert command(device, "get-config", "--timeout", "1") == [
    {"event": "config"} | values
  ]
  idle(device)


##
# @brief Await A's control VCP and observable firmware readiness after reset.
# @param[in] device Explicit A product VCP.
##
def wait_for_product(device):
  deadline = time.monotonic() + 15
  last_error = None
  while time.monotonic() < deadline:
    try:
      reply = command(device, "get-diagnostics", "--timeout", "1")
      if diagnostic_state(reply) == "idle":
        return
    except (AssertionError, OSError) as error:
      last_error = error
    time.sleep(0.1)
  raise AssertionError(f"Node A startup deadline: {device}; {last_error}")


##
# @brief STOP every owned node, including on readiness or scenario failure.
# @param[in] devices Explicit FT230X by-id paths on this host.
##
@contextlib.contextmanager
def owned_devices(devices):
  deadline = time.monotonic() + 15
  while not Path(devices[0]).is_char_device():
    assert time.monotonic() < deadline, "Node A USB availability deadline"
    time.sleep(0.1)

  available = glob.glob(PRODUCT_PATTERN)
  assert all(device in available for device in devices), (devices, available)

  resolved = [Path(device).resolve() for device in devices]
  assert len(set(resolved)) == len(devices), "Nodes must be distinct VCPs"

  for device, path in zip(devices, resolved, strict=True):
    assert path.is_char_device(), (device, path)
    busy = subprocess.run(
      ["fuser", str(path)], capture_output=True, text=True, timeout=3
    )
    assert busy.returncode == 1, (
      "VCP busy or fuser failed",
      device,
      busy.stdout,
      busy.stderr,
    )
    print(f"Selected: {device} -> {path}", flush=True)

  try:
    wait_for_product(devices[0])
    for device in devices:
      command(device, "stop")
      idle(device)

    yield
  finally:
    failed = sys.exc_info()[0] is not None
    failures = []

    for device in devices:
      try:
        command(device, "stop")
        idle(device)
      except BaseException as error:
        failures.append(f"{device}: {error}")

    # Report cleanup failures without replacing an existing scenario failure.
    if failures:
      print(f"STOP/idle cleanup FAILED: {failures}", flush=True)
      if not failed:
        raise AssertionError(failures)
