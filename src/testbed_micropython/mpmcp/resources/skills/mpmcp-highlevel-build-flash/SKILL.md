---
name: mpmcp-highlevel-build-flash
description: >-
  How to use the mpmcp 'highlevel_build_flash' tool to build MicroPython firmware and flash it onto a tentacle DUT.
---

# Build and Flash MicroPython

## Overview

You should not build the firmware on your on. Always use the mpmcp 'highlevel_build_flash' tool to handle the build and flashing process.

## When to use this skill

Use this skill when:

- The user needs to test a certain commit of the MicroPython firmware on a certain tentacle.


## Prerequisites

- The correct commit has been checked out in the MicroPython repository.

## Instructions

- To flash the same firmware again without building it: Use 'mediumlevel_flash' with the same `log_folder` and `board_variant`.

- One Tentacle at a time: Often you have to build to be able to run tests. When running tests on multiple tentacles please maintain this order: Build, flash and test the first tentacle. Now move to the second tentacle.

- Create first the folder where the logs have to be stored. Then pass the folder to the 'mpmcp' parameter 'log_folder'.

- The resulting json file has to important fields:

```json
  "outcome_error": "TransportError('failed to access /dev/ttyACM15')",
  "outcome_success": false
```

You must stop processing if `"outcome_success": false`!

- Important: Never cache `dut_serial_port`, it may change! Call always `highlevel_build_flash`, `mediumlevel_flash`, `highlevel_list_tentacles` or `lowlevel_powercycle_dut` and use the fresh value of `dut_serial_port`@