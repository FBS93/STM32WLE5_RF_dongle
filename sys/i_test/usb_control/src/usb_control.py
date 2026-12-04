# ==============================================================================
# @brief Real USB control integration test.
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
  0, str(Path(__file__).resolve().parents[2] / "sys_test_common/src")
)

from sys_test_common import PROFILE
from sys_test_common import command
from sys_test_common import configure
from sys_test_common import idle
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
# @brief Check no-response writes, exact readback and error-free idle queries.
# @param[in] devices One explicit real product VCP.
##
def check_usb(devices):
  device = devices[0]

  # A deliberate predecessor prevents a matching old profile proving nothing.
  configure(device, PROFILE | {"lora_synchronization_word": "public"})
  configure(device)

  # STOP must leave the configured profile intact.
  command(device, "stop")
  idle(device)
  assert command(device, "get-config", "--timeout", "1") == [
    {"event": "config"} | PROFILE
  ]

  print("USB control assertions complete; cleanup follows", flush=True)


## @brief Independently execute the USB control test through existing HiL SSH.
def test_usb_control():
  run_remote(check_usb, ("RF_DONGLE_A",))
