---
name: mpmcp-lowlevel-power
description: >-
  How to use the 'mpmcp lowlevel-power' command to switch power, boot buttons, LEDs and relays of one, several or all tentacles.
---

# Power on/off switches of tentacles

## Overview

'mpmcp lowlevel-power' switches the switches of the tentacles on or off. It corresponds to `op power` of octoprobe.

## When to use this skill

Use this skill when:

- A switch has to be set explicitly, for example to power the DUT on or off (`dut`) or to close a relay (`relay1`..`relay7`).
- The user asks to power on/off something on a tentacle.

Do NOT use it to recover a crashed DUT: Use 'mpmcp lowlevel-powercycle-dut' instead.

## Parameters

- `--on`: A switch to power ON. May be given several times.
- `--off`: A switch to power OFF. May be given several times.
- `--serials`: The tentacles to apply to. Short or long form ('4721' or 'e4641448133b-4721').
  May be given several times. If not given: ALL connected tentacles are switched!
- `--log-folder`: The directory to store the logfile.

The switches are:

* `dut`: USB power of the DUT. When powered, the DUT typically provides a serial port like /dev/ttyACM4.
* `infra`, `infraboot`: Power and boot button of PICO_INFRA.
* `proberun`, `probeboot`: Run and boot button of PICO_PROBE (tentacle >= v0.6).
* `led_error`, `led_active`: LEDs.
* `relay1`..`relay7`: Relays connecting the DUT to the octobus/gadgets.

Example: `mpmcp lowlevel-power --serials 4721 --on dut --on relay1 --off led_error`

First all `--on` switches are switched, then all `--off` switches.

## Instructions

- Always pass `--serials` unless the user explicitly wants ALL tentacles to be switched.
- Do not switch off `infra`: The tentacle then is not visible anymore and can only be recovered with `op query --poweron`.
- The `result` contains `tentacles_switched`: The labels of the tentacles which have been switched.
- You must stop processing if `"ok": false`!
- Switching `dut` changes `dut_serial_port`: Call 'mpmcp highlevel-list-tentacles' to get the fresh value.
