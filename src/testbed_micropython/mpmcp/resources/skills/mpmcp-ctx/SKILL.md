---
name: mpmcp-ctx
description: >-
  How to use the mpmcp 'ctx_*' tools which call the steps of octoprobe 'CtxTestRun' (setup infra, prepare DUT, flash, power on, teardown) on a tentacle.
---

# Step through a test run: The 'ctx_*' tools

## Overview

When `mptest` runs a test, it calls the methods of octoprobe `CtxTestRun` for every tentacle.
The 'ctx_*' tools call these methods one by one. This allows to reproduce and debug every step of a test run.

| Tool | What it does |
|---|---|
| `ctx_function_setup_infra` | Power on PICO_INFRA, verify the hardware version, power off the DUT and open all relays. |
| `ctx_function_prepare_dut` | Close the mpremote connection to the DUT and power off the DUT. |
| `ctx_function_setup_dut_flash` | Flash the firmware to the DUT. |
| `ctx_function_setup_infa_and_dut` | Same as `ctx_function_setup_infra`, `ctx_function_prepare_dut` and `ctx_function_setup_dut_flash`. |
| `ctx_function_setup_dut_on_and_mpremote` | Power on the DUT (if no serial port is visible) and connect mpremote to it. |
| `ctx_function_teardown` | Power off the DUT, switch off the error LED and open all relays. |

## When to use this skill

Use this skill when:

- The user wants to debug the steps of a test run, for example because flashing or powering up a DUT fails in `mptest`.
- The user explicitly asks for one of these steps.

To simply build and flash a firmware: Use 'highlevel_build_flash' or 'mediumlevel_flash' instead.

## Sequence

`mptest` calls the steps in this order:

1. `ctx_function_setup_infra`
2. `ctx_function_prepare_dut`
3. `ctx_function_setup_dut_flash`
4. `ctx_function_setup_dut_on_and_mpremote`
5. ... the test is run ...
6. `ctx_function_teardown`

## Parameters

All tools have these parameters:

- `serial`: The tentacle to apply to. Short or long form ('4721' or 'e4641448133b-4721').
- `log_folder`: The directory to store the logfile.

`ctx_function_setup_dut_flash` and `ctx_function_setup_infa_and_dut` flash a firmware and have an additional parameter:

- `board_variant`: The firmware is the one which has been built by 'highlevel_build_flash'.
  `log_folder` and `board_variant` MUST be the same as used by 'highlevel_build_flash'.
  The flash logfiles are stored in `<log_folder>/flash/<tentacle_label>/`.
- `force_flash` (default true): Always flash.
  `force_flash=false`: Flash only if the installed firmware differs. This is the path `mptest` takes in the test subprocess after the firmware has been flashed once.

`ctx_function_setup_dut_on_and_mpremote` reads the firmware version via mpremote to verify REPL access (see the logfile).

## Instructions

- Every call is independent: The tentacles are instantiated and PICO_INFRA is connected on every call. The mpremote connection to the DUT is closed at the end of every call. So `ctx_function_setup_dut_on_and_mpremote` leaves the DUT powered on.
- The response contains `tentacle`: The label of the tentacle the step has been applied to.
- You must stop processing if `"outcome_success": false`!
- These tools do not return `dut_serial_port`: Call 'highlevel_list_tentacles' to get the fresh value.
