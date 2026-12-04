# ==============================================================================
# @brief Calibration control and subsequent transfer qualification.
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
from qf_test_common import configure
from qf_test_common import run
from qf_test_common import transfer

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


## @brief Request calibration, observe idle and check a later LoRa transfer.
def check_calibration(devices):
  a, b = devices
  for device in devices:
    configure(device, LORA)
  bench.command(
    a,
    "calibrate",
    "--image-calibration-lower-frequency-hz",
    "864000000",
    "--image-calibration-upper-frequency-hz",
    "872000000",
  )
  bench.idle(a)
  transfer(a, b, bytes(range(32)), "lora")


## @brief Independently flash A and execute calibration qualification.
def test_calibration():
  run(check_calibration)
