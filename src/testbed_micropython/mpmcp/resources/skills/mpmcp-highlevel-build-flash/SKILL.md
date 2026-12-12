---
name: mpmcp-highlevel-build-flash
description: >-
  How to use the 'mpmcp highlevel-build-flash' command to build MicroPython firmware and flash it onto a tentacle DUT.
---

# Build and Flash MicroPython

## Overview

You should not build the firmware on your on. Always use 'mpmcp highlevel-build-flash' to handle the build and flashing process.

## When to use this skill

Use this skill when:

- The user needs to test a certain commit of the MicroPython firmware on a certain tentacle.


## Prerequisites

- The correct commit has been checked out in the MicroPython repository.

## Instructions

- To flash the same firmware again without building it: Use 'mpmcp mediumlevel-flash' with the same `--log-folder` and `--board-variant`.

- One Tentacle at a time: Often you have to build to be able to run tests. When running tests on multiple tentacles please maintain this order: Build, flash and test the first tentacle. Now move to the second tentacle.

- Create first the folder where the logs have to be stored. Then pass the folder to the parameter `--log-folder`.

- Example: `mpmcp highlevel-build-flash --serial 4721 --firmware-build ./micropython --log-folder <log_folder>`

- Building takes several minutes: Run it in the foreground with the maximum Bash timeout of 10 minutes.

- The JSON envelope has two important fields:

```json
  "ok": false,
  "error": "TransportError('failed to access /dev/ttyACM15')"
```

You must stop processing if `"ok": false`!

- Important: Never cache `dut_serial_port`, it may change! Call always `mpmcp highlevel-build-flash`, `mpmcp mediumlevel-flash`, `mpmcp highlevel-list-tentacles` or `mpmcp lowlevel-powercycle-dut` and use the fresh value of `dut_serial_port`.