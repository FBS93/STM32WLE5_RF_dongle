# ==============================================================================
# @brief Qualification profiles, single-owner CLI observation and bench support.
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
import inspect
import io
import multiprocessing
import select
import sys
import time
from pathlib import Path

# ------------------------------------------------------------------------------
# External library imports
# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------
# Project-specific imports
# ------------------------------------------------------------------------------
if "sys_test_common" not in sys.modules:
  sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[4] / "sys/i_test/sys_test_common/src"),
  )

import sys_test_common as bench

# ==============================================================================
# CONSTANTS
# ==============================================================================

## @brief Lowest requested power supported by REQ_PARAMETER_35; all TX uses it.
TX_OUTPUT_POWER = "-9"
## @brief Independently specified FSK block, in interface payload order.
FSK = {
  "packet_type": "fsk",
  "rf_frequency_hz": "868000000",
  "payload_length_bytes": "32",
  "tx_output_power_dbm": TX_OUTPUT_POWER,
  "generic_bit_rate_bps": "50000",
  "generic_frequency_deviation_hz": "31250",
  "generic_pulse_shape": "none",
  "fsk_receive_bandwidth_k_hz": "156.2",
  "preamble_length": "64",
  "operation_timeout": "5",
  "generic_payload_length_mode": "fixed",
  "generic_preamble_detection_length_bits": "16",
  "generic_sync_word_length_bits": "32",
  "generic_sync_word": "1234567800000000",
  "generic_address_filtering": "disabled",
  "generic_node_address": "42",
  "generic_broadcast_address": "255",
  "generic_crc_type": "crc16",
  "generic_crc_initial_value": "65535",
  "generic_crc_polynomial": "4129",
  "generic_whitening_enabled": "disabled",
  "generic_whitening_initial_value": "511",
  "tx_ramp_time_us": "40",
  "rx_mode": "single",
  "rx_timeout_control": "10",
  "rx_duty_cycle_rx_period": "until_packet",
  "rx_duty_cycle_sleep_period": "0.03125",
}
## @brief Profiles never inherit a higher power, including inactive fields.
LORA = bench.PROFILE | {"tx_output_power_dbm": TX_OUTPUT_POWER}
MSK = {
  key: value
  for key, value in (
    FSK | {"packet_type": "msk", "generic_bit_rate_bps": "1000"}
  ).items()
  if key
  not in (
    "generic_frequency_deviation_hz",
    "fsk_receive_bandwidth_k_hz",
    "generic_preamble_detection_length_bits",
    "rx_mode",
    "rx_timeout_control",
    "rx_duty_cycle_rx_period",
    "rx_duty_cycle_sleep_period",
  )
}
BPSK = {
  "packet_type": "bpsk",
  "rf_frequency_hz": "868000000",
  "payload_length_bytes": "32",
  "tx_output_power_dbm": TX_OUTPUT_POWER,
  "bpsk_bit_rate_bps": "600",
  "operation_timeout": "5",
}

# ==============================================================================
# CLASSES
# ==============================================================================


## @brief Capture actual CLI record writes without another serial reader.
class RecordStream(io.StringIO):
  ## @brief Retain output and notify the observing parent.
  def __init__(self, pipe):
    super().__init__()
    self.pipe = pipe

  ## @brief Forward stdout writes; the parent awaits complete records.
  def write(self, text):
    result = super().write(text)
    if text:
      self.pipe.send(("stdout", text))
    return result


## @brief One child process owns the VCP, CLI reader and serialized injections.
class Follow:
  ## @brief Start the unchanged public CLI main in an isolated fork.
  def __init__(self, device, operation):
    self.device = device
    self.operation = operation
    self.events = []
    self.output = ""
    self.result = None
    context = multiprocessing.get_context("fork")
    self.pipe, child = context.Pipe()
    self.process = context.Process(
      target=follow_child, args=(child, device, operation)
    )
    self.process.start()
    child.close()

  ## @brief Return this owner for a bounded scenario.
  def __enter__(self):
    return self

  ## @brief Interrupt a still-active CLI before outer device STOP cleanup.
  def __exit__(self, *_):
    try:
      if self.process.is_alive():
        try:
          self.pipe.send(("interrupt", None))
        except BrokenPipeError:
          pass
        self.process.join(4)
      if self.process.is_alive():
        self.process.terminate()
        self.process.join(2)
        raise AssertionError("CLI did not release its VCP after interruption")
    finally:
      self.pipe.close()

  ## @brief Send through the child's VCP, never opening a second reader.
  def inject(self, request, payload=b""):
    self.pipe.send(("inject", bench.product_cli.encode_frame(request, payload)))

  ## @brief Collect activity for a bounded quiet-observation interval.
  def collect(self, seconds):
    deadline = time.monotonic() + seconds
    while self.pipe.poll(max(0, deadline - time.monotonic())):
      event = self.pipe.recv()
      self.events.append(event)
      if event[0] == "stdout":
        self.output += event[1]
      elif event[0] == "result":
        self.result = event[1:]
        break
      if time.monotonic() >= deadline:
        break

  ## @brief Collect messages up to an absolute deadline.
  def until(self, predicate, seconds=4):
    deadline = time.monotonic() + seconds
    while not predicate():
      assert time.monotonic() < deadline, (self.operation, self.events)
      assert self.pipe.poll(max(0, deadline - time.monotonic())), self.events
      event = self.pipe.recv()
      self.events.append(event)
      if event[0] == "stdout":
        self.output += event[1]
      elif event[0] == "result":
        self.result = event[1:]
        assert predicate(), (
          "CLI exited before expected observation",
          self.result,
          self.events,
        )
    return self.events

  ## @brief Observe a fresh diagnostic state on the existing session.
  def state(self, expected):
    start = len(self.events)
    self.inject(9)
    self.until(
      lambda: any(
        event[0] == "response"
        and event[1] == 0x8002
        and event[2] == bytes((expected, 0, 0))
        for event in self.events[start:]
      )
    )

  ## @brief Wait for N actual CLI event records and check formatting.
  def reports(self, event, count=1, seconds=5):
    self.until(
      lambda: (
        self.output.endswith("\n")
        and self.output.count("event=" + event) >= count
      ),
      seconds,
    )
    return record_lines(self.output)

  ## @brief Require process completion, stdout/stderr separation and status.
  def finish(self, success=True):
    self.until(lambda: self.result is not None, 5)
    self.process.join(2)
    code, output, errors = self.result
    print(output, end="", flush=True)
    print(errors, end="", file=sys.stderr, flush=True)
    assert (code == 0) == success, self.result
    assert output == self.output, self.result
    assert not errors if success else bool(errors), self.result
    record_lines(output)
    return output

  ## @brief Interrupt and require complete STOP transmission before exit.
  def interrupt(self):
    self.pipe.send(("interrupt", None))
    self.finish(False)
    stop = bench.product_cli.encode_frame(8)
    assert any(event == ("wire", stop) for event in self.events), self.events


# ==============================================================================
# FUNCTIONS
# ==============================================================================


## @brief Execute CLI with observational hooks; no simulated target responses.
def follow_child(pipe, device, operation):
  cli = bench.product_cli
  write = cli.write_frame
  read = cli.FrameReader.read
  start_frame = cli.encode_frame(cli.COMMANDS[operation][0])
  started = False

  ## @brief Record only fully transmitted requests.
  def observe_write(fd, frame):
    nonlocal started
    write(fd, frame)
    if frame == start_frame:
      started = True
    pipe.send(("wire", frame))

  ## @brief Mirror real decoded target responses to the observer.
  def observe_read(reader, deadline):
    response, payload = read(reader, deadline)
    pipe.send(("response", response, payload))
    return response, payload

  ## @brief Service control in the same thread that owns all serial writes.
  def wait(fd, writing, deadline):
    while time.monotonic() < deadline:
      # The CLI first reads configuration with a temporary FrameReader.
      # Do not pipeline probes into that exchange or orphan buffered replies.
      if not writing and started and pipe.poll():
        action, frame = pipe.recv()
        if action == "interrupt":
          raise KeyboardInterrupt
        observe_write(fd, frame)
      readable, writable, _ = select.select(
        [] if writing else [fd],
        [fd] if writing else [],
        [],
        min(0.02, max(0, deadline - time.monotonic())),
      )
      if readable or writable:
        return
    raise TimeoutError("CLI observation deadline")

  cli.write_frame = observe_write
  cli.FrameReader.read = observe_read
  cli.wait_ready = wait
  output = RecordStream(pipe)
  errors = io.StringIO()
  with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
    result = cli.main(["--device", device, operation, "--timeout", "1"])
  pipe.send(("result", result, output.getvalue(), errors.getvalue()))
  pipe.close()


## @brief Parse public record syntax, order and empty byte arrays.
def record_lines(output):
  assert not output or output.endswith("\n"), repr(output)
  result = []
  for line in output.splitlines():
    fields = [field.split("=", 1) for field in line.split(" ")]
    assert all(len(field) == 2 and field[0] for field in fields), line
    assert fields[0][0] == "event", line
    assert len({key for key, _ in fields}) == len(fields), line
    row = dict(fields)
    event = row["event"]
    schemas = {
      "request_sent": ["event", "command"],
      "cad_detected": ["event"],
      "diagnostics": ["event", "active_rf_operation", "radio_errors"],
    }
    if event == "config":
      profiles = {"lora": LORA, "fsk": FSK, "msk": MSK, "bpsk": BPSK}
      expected = ["event", *profiles[row["packet_type"]]]
    elif event == "rx_packet":
      expected = [
        "event",
        "received_packet_length_bytes",
        "rx_packet_data",
        "received_packet_rssi_dbm",
      ]
      expected += [
        "received_packet_snr_db"
        if "received_packet_snr_db" in row
        else "received_packet_status"
      ]
    else:
      expected = schemas[event]
    assert list(row) == expected, row
    result.append(row)
  return result


## @brief Form a complete configuration option list in payload order.
def options(profile):
  assert profile["tx_output_power_dbm"] == TX_OUTPUT_POWER, profile
  return [
    part
    for key, value in profile.items()
    for part in ("--" + key.replace("_", "-"), value)
  ]


## @brief Apply a safe complete profile and require exact real readback.
def configure(device, profile):
  options(profile)
  bench.configure(device, profile)


## @brief Assert exact packet data, ordered fields and encoded metric ranges.
def packet(report, expected, packet_type):
  keys = [
    "event",
    "received_packet_length_bytes",
    "rx_packet_data",
    "received_packet_rssi_dbm",
  ]
  keys += [
    "received_packet_snr_db"
    if packet_type == "lora"
    else "received_packet_status"
  ]
  assert list(report) == keys, report
  assert report["event"] == "rx_packet", report
  assert report["rx_packet_data"] == expected.hex(), report
  assert int(report["received_packet_length_bytes"]) == len(expected), report
  rssi = float(report["received_packet_rssi_dbm"])
  assert -127.5 <= rssi <= 0 and (rssi * 2).is_integer(), report
  if packet_type == "lora":
    snr = float(report["received_packet_snr_db"])
    assert -32 <= snr <= 31.75 and (snr * 4).is_integer(), report
  else:
    status = report["received_packet_status"]
    assert len(status) == 2 and bytes.fromhex(status).hex() == status, report


## @brief Transmit only after checking safe power readback on the sender.
def transmit(device, payload):
  reply = bench.command(device, "get-config", "--timeout", "1")[0]
  assert reply["tx_output_power_dbm"] == TX_OUTPUT_POWER, reply
  bench.command(device, "tx-packet", "--tx-packet-data", payload.hex())


## @brief Receive one peer packet using the real blocking CLI as sole owner.
def transfer(sender, receiver, expected, packet_type):
  with Follow(receiver, "rx") as active:
    active.state(2)
    transmit(sender, expected)
    reports = active.reports("rx_packet")
    packet(reports[0], expected, packet_type)
    active.finish()
  bench.idle(sender)
  bench.idle(receiver)


## @brief Flash A with the product ELF and stream support plus one scenario.
def run(scenario, helpers=()):
  root = Path(__file__).resolve().parents[4]
  peer = bench.required("RPI_USER") + "@" + bench.required("RPI_HOST")
  devices = [bench.required(name) for name in ("RF_DONGLE_A", "RF_DONGLE_B")]
  elf = Path(bench.required("QF_PRODUCT_ELF")).resolve()
  assert elf.is_file(), elf
  port = int(bench.required("GDB_PORT"))
  latency = float(bench.required("NETWORK_LATENCY_TIMEOUT_S"))
  bench.required("GDB_SERVER_RUN_CMD")
  bench.flash_product(root, elf, port, latency)

  # Reuse support with its original cleanup and GDB launcher.
  support = inspect.getsource(bench)
  common = (
    "import sys, types\n"
    "sys.modules['sys_test_common'] = types.ModuleType('sys_test_common')\n"
    f"exec({support!r}, sys.modules['sys_test_common'].__dict__)\n"
    + Path(__file__).read_text()
    + "\nproduct_cli = bench.product_cli\nowned_devices = bench.owned_devices\n"
    + "bench.records = record_lines\n"
    + "\n".join(inspect.getsource(helper) for helper in helpers)
  )
  print("Qualification requested TX power: -9 dBm (all profiles)", flush=True)
  bench.execute_remote(peer, devices, scenario, root, common)
