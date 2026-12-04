# ==============================================================================
# @brief Continuous-transmission control qualification.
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
from qf_test_common import configure
from qf_test_common import run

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


## @brief Check stable operation, read-only queries, STOP and preemption.
def check_continuous_tx(devices):
  a, _ = devices
  for profile in (LORA, FSK, MSK):
    configure(a, profile)
    for command_name, state in (
      ("tx-continuous-wave", "continuous_wave_tx"),
      ("tx-continuous-preamble", "continuous_preamble_tx"),
    ):
      try:
        bench.command(a, command_name)
        assert (
          bench.diagnostic_state(bench.command(a, "get-diagnostics")) == state
        )
        assert bench.command(a, "get-config") == [{"event": "config"} | profile]
        assert (
          bench.diagnostic_state(bench.command(a, "get-diagnostics")) == state
        )
        bench.command(a, "stop")
        bench.idle(a)

        bench.command(a, command_name)
        assert (
          bench.diagnostic_state(bench.command(a, "get-diagnostics")) == state
        )
        # A complete configuration is a different operation and must preempt.
        configure(a, profile)
      finally:
        bench.command(a, "stop")
        bench.idle(a)


## @brief Independently flash A and execute continuous-TX qualification.
def test_continuous_tx():
  run(check_continuous_tx)
