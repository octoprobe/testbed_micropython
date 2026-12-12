---
name: mpmcp-ctx
description: >-
  How to use the 'mpmcp ctx-*' commands which call the steps of octoprobe 'CtxTestRun' (setup infra, prepare DUT, flash, power on, teardown) on a tentacle.
---

# Step through a test run: The 'mpmcp ctx-*' commands

## Overview

When `mptest` runs a test, it calls the methods of octoprobe `CtxTestRun` for every tentacle.
The 'mpmcp ctx-*' commands call these methods one by one. This allows to reproduce and debug every step of a test run.

| Command | What it does |
|---|---|
| `mpmcp ctx-function-setup-infra` | Power on PICO_INFRA, verify the hardware version, power off the DUT and open all relays. |
| `mpmcp ctx-function-prepare-dut` | Close the mpremote connection to the DUT and power off the DUT. |
| `mpmcp ctx-function-setup-dut-flash` | Flash the firmware to the DUT. |
| `mpmcp ctx-function-setup-infa-and-dut` | Same as `mpmcp ctx-function-setup-infra`, `mpmcp ctx-function-prepare-dut` and `mpmcp ctx-function-setup-dut-flash`. |
| `mpmcp ctx-function-setup-dut-on-and-mpremote` | Power on the DUT (if no serial port is visible) and connect mpremote to it. |
| `mpmcp ctx-function-teardown` | Power off the DUT, switch off the error LED and open all relays. |

## When to use this skill

Use this skill when:

- The user wants to debug the steps of a test run, for example because flashing or powering up a DUT fails in `mptest`.
- The user explicitly asks for one of these steps.

To simply build and flash a firmware: Use 'mpmcp highlevel-build-flash' or 'mpmcp mediumlevel-flash' instead.

## Sequence

`mptest` calls the steps in this order:

1. `mpmcp ctx-function-setup-infra`
2. `mpmcp ctx-function-prepare-dut`
3. `mpmcp ctx-function-setup-dut-flash`
4. `mpmcp ctx-function-setup-dut-on-and-mpremote`
5. ... the test is run ...
6. `mpmcp ctx-function-teardown`

## Parameters

All commands have these parameters:

- `--serial`: The tentacle to apply to. Short or long form ('4721' or 'e4641448133b-4721').
- `--log-folder`: The directory to store the logfile.

`mpmcp ctx-function-setup-dut-flash` and `mpmcp ctx-function-setup-infa-and-dut` flash a firmware and have additional parameters:

- `--board-variant`: The firmware is the one which has been built by 'mpmcp highlevel-build-flash'.
  `--log-folder` and `--board-variant` MUST be the same as used by 'mpmcp highlevel-build-flash'.
  The flash logfiles are stored in `<log_folder>/flash/<tentacle_label>/`.
- `--force-flash` (default): Always flash.
  `--no-force-flash`: Flash only if the installed firmware differs. This is the path `mptest` takes in the test subprocess after the firmware has been flashed once.

`mpmcp ctx-function-setup-dut-on-and-mpremote` reads the firmware version via mpremote to verify REPL access (see the logfile).

## Instructions

- Example: `mpmcp ctx-function-setup-dut-flash --serial 4721 --log-folder <log_folder> --no-force-flash`

- Every call is independent: The tentacles are instantiated and PICO_INFRA is connected on every call. The mpremote connection to the DUT is closed at the end of every call. So `mpmcp ctx-function-setup-dut-on-and-mpremote` leaves the DUT powered on.
- The `result` contains `tentacle`: The label of the tentacle the step has been applied to.
- You must stop processing if `"ok": false`!
- These commands do not return `dut_serial_port`: Call 'mpmcp highlevel-list-tentacles' to get the fresh value.
