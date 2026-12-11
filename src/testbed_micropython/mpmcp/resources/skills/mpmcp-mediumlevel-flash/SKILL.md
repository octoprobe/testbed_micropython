---
name: mpmcp-mediumlevel-flash
description: >-
  How to use the mpmcp 'mediumlevel_flash' tool to flash an already built MicroPython firmware onto a tentacle DUT without building it again.
---

# Flash an already built MicroPython firmware

## Overview

The mpmcp 'mediumlevel_flash' tool flashes the firmware which has been built before by 'highlevel_build_flash'. No firmware is built.

The firmware is taken from `<log_folder>/mpbuild/<board>[-<board_variant>]/firmware.spec`, which is written by 'highlevel_build_flash'.

## When to use this skill

Use this skill when:

- The same firmware has to be flashed again, for example because a test overwrote or crashed the firmware on the DUT.
- The firmware has already been built by 'highlevel_build_flash' and building again would waste time.

If the source code changed or a different commit is checked out: Use 'highlevel_build_flash' instead!

## Prerequisites

- 'highlevel_build_flash' has been called before for this tentacle.

## Parameters

- `serial`: The serial number of the tentacle. Short or long form ('4721' or 'e4641448133b-4721').
- `log_folder`: MUST be the same `log_folder` as used by 'highlevel_build_flash'. The flash logfiles are stored here too.
- `board_variant`: MUST be the same `board_variant` as used by 'highlevel_build_flash'.

## Instructions

- The resulting json has two important fields:

```json
  "outcome_error": "No firmware found: '.../firmware.spec' does not exist. Use 'highlevel_build_flash' with the same 'log_folder' and 'board_variant' first!",
  "outcome_success": false
```

You must stop processing if `"outcome_success": false`!

- `filename_firmware`: The firmware which has been flashed.
- `filename_output_flash`: The logfile of the flash process.
- Important: Never cache `dut_serial_port`, it may change! Use the fresh value of `dut_serial_port` returned by this tool.
