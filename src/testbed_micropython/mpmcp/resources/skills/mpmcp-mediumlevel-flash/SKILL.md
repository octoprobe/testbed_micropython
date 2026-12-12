---
name: mpmcp-mediumlevel-flash
description: >-
  How to use the 'mpmcp mediumlevel-flash' command to flash an already built MicroPython firmware onto a tentacle DUT without building it again.
---

# Flash an already built MicroPython firmware

## Overview

'mpmcp mediumlevel-flash' flashes the firmware which has been built before by 'mpmcp highlevel-build-flash'. No firmware is built.

The firmware is taken from `<log_folder>/mpbuild/<board>[-<board_variant>]/firmware.spec`, which is written by 'mpmcp highlevel-build-flash'.

## When to use this skill

Use this skill when:

- The same firmware has to be flashed again, for example because a test overwrote or crashed the firmware on the DUT.
- The firmware has already been built by 'mpmcp highlevel-build-flash' and building again would waste time.

If the source code changed or a different commit is checked out: Use 'mpmcp highlevel-build-flash' instead!

## Prerequisites

- 'mpmcp highlevel-build-flash' has been called before for this tentacle.

## Parameters

- `--serial`: The serial number of the tentacle. Short or long form ('4721' or 'e4641448133b-4721').
- `--log-folder`: MUST be the same `--log-folder` as used by 'mpmcp highlevel-build-flash'. The flash logfiles are stored here too.
- `--board-variant`: MUST be the same `--board-variant` as used by 'mpmcp highlevel-build-flash'.

## Instructions

- Example: `mpmcp mediumlevel-flash --serial 4721 --log-folder <log_folder>`

- The JSON envelope has two important fields:

```json
  "ok": false,
  "error": "No firmware found: '.../firmware.spec' does not exist. Use 'mpmcp highlevel-build-flash' with the same '--log-folder' and '--board-variant' first!"
```

You must stop processing if `"ok": false`!

- `result.filename_firmware`: The firmware which has been flashed.
- `result.filename_output_flash`: The logfile of the flash process.
- Important: Never cache `dut_serial_port`, it may change! Use the fresh value of `dut_serial_port` returned by this command.
