# Tentacle KIT_PSE84_AI (MicroPython port `psoc-edge`)

Status 2026-12-23: Flashing and tests verified on hardware.

**Update 2026-12-23: Upstream openocd is used, the Infineon openocd is NOT required anymore.**
The sections below which mention the Infineon openocd are outdated.

* `op install` installs upstream openocd (xPack build, x86_64 and aarch64) into `~/octoprobe_downloads/openocd`. Override with env `OCTOPROBE_OPENOCD`.
* `octoprobe/src/octoprobe/openocd/pse84.tcl` loads the CMSIS flash algorithm `PSE84_SMIF.FLM` (part of `firmware.zip`) into RAM and calls it.
* KitProg3 is `04b4:f155` (verified).
* Wiring: UART P16_0 <=> P16_1, I2C P17_2 <=> P17_0 and P17_3 <=> P17_1. Remove P17_0 <=> P17_1.
* `math.lgamma()` freezes the board: `lgammaf()` of libm writes `signgam` behind the end of newlib-nano's `impure_data` into `Cy_SysTick_Callbacks`.

Tentacle serial used in the inventory: `1234567-8901` (placeholder, see [Open points](#open-points)).

## 1. The port (PR #18910)

* PR: <https://github.com/micropython/micropython/pull/18910> "Added New Port PSOC Edge (II)", by Infineon.
  Merged into `master` on 2026-07-21 (release 1.29.0). Tier 2.
* Port: `ports/psoc-edge`. Only board: **`KIT_PSE84_AI`** (MCU `PSE846GPS2DBZC4`, PSOC Edge E84).
  MicroPython runs non-secure on the CM33. A small secure boot app (`ports/psoc-edge/secboot`) is merged into the firmware.
* Implemented: `time`, `machine.Pin` (+irq), `machine.RTC`, `machine.UART`, VFS LittleFS2 on external QSPI flash.
  Not yet in the port: I2C, SPI, ADC, PWM, network.WLAN, bluetooth.
* Pins are named like `"P17_1"` (`ports/psoc-edge/boards/KIT_PSE84_AI/pins.csv`).
* `sys.platform == "psoc-edge"`, `sys.implementation._build == "KIT_PSE84_AI"`.
  So `run-tests.py` picks `tests/target_wiring/KIT_PSE84_AI.py` automatically.
* Problems the reviewer (dpgeorge) found while running the test suite on the board (some may be fixed by now):
  `extmod/time_res.py`, `extmod/time_time_ns.py`, `extmod/vfs_lfs_mtime.py`, native/`--via-mpy`
  (`import_mpy_native_gc.py`, `schedule_sleep.py`).

## 2. Findings

### 2.1 Build

Toolchain per `ports/psoc-edge/README.md`: arm-none-eabi-gcc >= 14.2.1, `edgeprotecttools` >= 1.6.0 (signs and merges the hex files).
ModusToolbox is NOT needed.

`mpbuild` already maps the port to the container `micropython/build-micropython-psoc-edge` (Docker Hub, tag `latest`, 2026-07-15).

Verified on 2026-12-22 with micropython `v1.29.0-319-g677c1cf78`:

| Command | Result |
|---|---|
| `mpbuild build KIT_PSE84_AI` | **FAILS**: `py/gccplugin.mk`: `fatal error: gmp.h: No such file or directory` |
| same, plus `MICROPY_USE_COMPILER_PLUGIN=none` | OK, about 2 min |

* The container ships **arm-none-eabi-gcc 12.2.1**, older than the 14.2.1 the README requires. It builds anyway.
* The container has no openocd, which is fine: flashing runs on the host.
* Build output `ports/psoc-edge/build-KIT_PSE84_AI/firmware.zip` holds everything needed to flash:
  `firmware.hex` (secure boot + application, signed and merged), `PSE84_SMIF.FLM` (QSPI flash loader), `qspi_config.cfg`.
  It is the same package `mp-ifx-flash.py from-package` uses, so it is the firmware artifact (like `alif`).

**Decision: no new build container is needed in mpbuild.** The testbed passes `MICROPY_USE_COMPILER_PLUGIN=none` for `psoc-edge`.

### 2.2 Flashing

* The board has an onboard **KitProg3** (Infineon CMSIS-DAP probe + USB-UART bridge) on its own USB-C connector.
* Flashing = **Infineon OpenOCD** (fork, >= 5.8.0, tested with 5.16.1) using driver `kitprog3` + target `target/infineon/pse84xgxs2.cfg`.
  Upstream OpenOCD does not support it.
* Command, identical to `flash_target` in `ports/psoc-edge/Makefile` (`make qdeploy DEV_SERIAL_NUMBER=...`):

  ```bash
  openocd -s <openocd>/scripts -s <unzipped firmware.zip> \
    -c "set QSPI_FLASHLOADER PSE84_SMIF.FLM" \
    -c "source [find interface/kitprog3.cfg]" -c "adapter serial <KitProg3 serial>" \
    -c "transport select swd" -c "source [find target/infineon/pse84xgxs2.cfg]" \
    -c init -c "reset init" -c "adapter speed 12000" \
    -c "flash write_image erase firmware.hex" -c "verify_image firmware.hex" \
    -c "reset run" -c shutdown
  ```

* Dry run without a board: all configs and the FLM load. It stops at `Error: unable to find a matching CMSIS-DAP device`, as expected.
* No boot mode, no relay, no button needed: SWD always works.
* The filesystem (QSPI from offset `0x900000`) is outside the hex ranges, so flashing does not erase it.
* Infineon only publishes OpenOCD for linux **x86_64**. No aarch64: a Raspberry Pi testbed host cannot flash this board.

**Decision: a new programmer is needed in octoprobe: `programmer=openocd-kitprog3`.**

### 2.3 REPL

* REPL = UART `P6_5`(RX)/`P6_7`(TX), 115200 8N1, connected to the **KitProg3 USB-UART bridge**. There is no USB device stack in the port.
* So the tty comes from KitProg3 and appears right after power-on, **before** the target has booted and even if the firmware is broken.
  Hence `power_on_delay_s=2.0` in the spec (a guess, tune it).
* `machine.reset()` does not re-enumerate USB. The tty stays, which is good for mpremote.

## 3. Proposed target wiring

The board is powered only by the tentacle DUT USB, through the KitProg3 connector.

| Tentacle | Board | Purpose |
|---|---|---|
| DUT USB | USB-C **KitProg3** | power, flashing (SWD), REPL (UART bridge) |
| GND | J14 GND | common ground |
| – | J14 **P17_0** <=> J14 **P17_1** | FUT_EXTMOD_HARDWARE: UART(5) loopback, see `tests/target_wiring/KIT_PSE84_AI.py` |

* Target USB-C: not connected.
* Bootmode: not connected.
* Relays: none needed.
* P17_0/P17_1 are labelled `I2C_SCL_3V3`/`I2C_SDA_3V3` in `pins.csv`. When I2C lands in the port, its loopback test cannot use these pins.
  Optional, for later (PWM, encoder, pin tests): a second loopback **P16_0 <=> P16_1** on J14.
  This is not in upstream `target_wiring` yet, so don't solder it until a test needs it.
* Check the J14 pin positions against the board schematic before soldering.

## 4. Changes made

octoprobe (`/home/octoprobe/work_octoprobe/octoprobe`):

* `src/octoprobe/util_mcu_psoc_edge.py` (new): `KITPROG3_USB_ID`, `DutProgrammerOpenocdKitprog3` (unzips `firmware.zip`, finds the KitProg3 serial via udev, runs OpenOCD), helper `kitprog3_power_up()`.
* `src/octoprobe/util_dut_programmers.py`: registers `openocd-kitprog3`.
* `src/octoprobe/util_dut_mcu.py`: `DutMicropythonPsocEdge` for `mcu=psoc-edge`.
* `src/octoprobe/scripts/op_install.py`: `op install` downloads Infineon OpenOCD 5.16.1 to `~/octoprobe_downloads/openocd-infineon` (x86_64 only). Override with env `OCTOPROBE_OPENOCD_INFINEON`.
* `src/octoprobe/udev/49-octoprobe_kitprog3.rules` (new).

testbed_micropython:

* `tentacle_specs.py`: `KIT_PSE84_AI` (tags `board=KIT_PSE84_AI,mcu=psoc-edge,programmer=openocd-kitprog3,tier=2`, futs `FUT_MCU_ONLY`, `FUT_EXTMOD_HARDWARE`).
* `tentacles_inventory.py`: `("1234567-8901", HwVersion.V09, "v1.0", KIT_PSE84_AI)` in `ch_hans_1`.
* `mpbuild/build_api.py`: `_FIRMWARE_FILENAMES["psoc-edge"] = "firmware.zip"`, passes `tweak_extra_args()` to make.
* `mpbuild/board_tweaks.py`: `tweak_extra_args()` → `MICROPY_USE_COMPILER_PLUGIN=none` for `psoc-edge`.

## 5. Plan

### Software (done, needs verification on hardware)

- [x] Build: `mpbuild` + existing container + `MICROPY_USE_COMPILER_PLUGIN=none`
- [x] Programmer `openocd-kitprog3` in octoprobe
- [x] DUT class `mcu=psoc-edge`
- [x] `op install` downloads Infineon OpenOCD; udev rule
- [x] Tentacle spec + inventory

### Hardware

- [ ] Solder the tentacle: KitProg3 USB-C to DUT USB, GND, loopback P17_0–P17_1
- [ ] `op install`, then copy the udev rules (`sudo cp .../udev/*.rules /etc/udev/rules.d`, reload)
- [ ] Replace the placeholder serial `1234567-8901` with the one from `mpmcp highlevel-list-tentacles`. Check `HwVersion`.

### First bring-up (verify assumptions)

- [ ] `lsusb`: is the KitProg3 `04b4:f155` (CMSIS-DAP Bulk)? If not, fix `KITPROG3_USB_ID` and the udev rule.
      If it is in HID mode (`f154`) or DAPLink mode, press the board's KitProg3 mode button.
- [ ] `udevadm info /dev/ttyACMx`: exactly one tty, and `ID_SERIAL_SHORT` is set (needed for `adapter serial`)?
- [ ] Is the KitProg3 firmware recent enough for OpenOCD 5.16.1? OpenOCD warns if not; update with Infineon `fw-loader`.
- [ ] Current draw through the tentacle DUT USB switch (board has WiFi/BT/radar/sensors).
- [ ] `mpmcp highlevel-build-flash --serial 8901 --firmware-build <micropython> ...`
- [ ] Tune `power_on_delay_s`.
- [ ] `mptest` with `RUN-TESTS_STANDARD`, `RUN-TESTS_EXTMOD_HARDWARE` (`extmod/machine_uart_*`, `serial_test.py`).
- [ ] Add expected failures to the xfail list if needed.

### Upstream (optional)

- [ ] Report to micropython: `micropython/build-micropython-psoc-edge` has gcc 12.2.1 (README needs >= 14.2.1) and no `gmp.h`, so `mpbuild build KIT_PSE84_AI` fails out of the box.
      Then remove `tweak_extra_args()`.

### Proposal A: `pyproject.toml` in `ports/psoc-edge/tools/` (installing OpenOCD with uv)

Problem: getting Infineon OpenOCD running is cumbersome. You need a manual download from GitHub, extraction to `/opt/openocd`, PATH and udev rules.
Today there are three different OpenOCD versions:
`mp-ifx-flash.py` downloads 5.11.0 itself, the README asks for >= 5.8.0, and octoprobe (`op install`) uses 5.16.1.

Proposal (upstream PR to micropython):

- [ ] Add `ports/psoc-edge/tools/pyproject.toml`. It turns `mp-ifx-flash.py` into an installable tool:
  - `[project.scripts] mp-ifx-flash = "mp_ifx_flash:main"`
  - dependencies: `requests` (later `edgeprotecttools` as an optional extra `build`, for building)
  - pin the OpenOCD version in **one** place.
- [ ] Let uv provide OpenOCD as well. uv only installs Python packages, so pick one of:
  1. **Preferred:** a binary wheel `infineon-openocd`, one wheel per platform (`manylinux_x86_64`, `win_amd64`, `macosx_*`), like the `cmake`/`ninja` wheels on PyPI.
     It contains `bin/openocd`, `scripts/` and the udev rules, and exposes an `openocd` console script.
     `mp-ifx-flash` depends on it, so `uvx mp-ifx-flash ...` pulls everything.
     Needs Infineon (or micropython) to publish to PyPI.
  2. Fallback without PyPI: `mp-ifx-flash` keeps downloading the tarball at first use (already in `openocd_download_install()`),
     but into a cache folder (`platformdirs.user_cache_dir("mp-ifx-flash")/openocd-<version>`) instead of the current directory.
- [ ] Add a subcommand that flashes a local build and a specific probe, so `make qdeploy` and octoprobe can use the same code:
  `mp-ifx-flash from-zip --zip-package build-KIT_PSE84_AI/firmware.zip -n <KitProg3 serial>`
- [ ] Usage would then be:

  ```bash
  uvx --from "git+https://github.com/micropython/micropython#subdirectory=ports/psoc-edge/tools" \
      mp-ifx-flash from-zip --board KIT_PSE84_AI --zip-package firmware.zip -n <serial>
  ```

- [ ] octoprobe: replace `_download_openocd_infineon()` and the openocd command in `util_mcu_psoc_edge.py` with a call to `mp-ifx-flash`
      (dependency in `pyproject.toml` of testbed_micropython).
- [ ] Side benefit for building: `uv pip install edgeprotecttools` (or the `build` extra) in a container would let
      `micropython/build-micropython-arm:trixie` (gcc 14.2.1) build the port too, instead of the outdated psoc-edge container.
      Started trying `--build-container=micropython/build-micropython-arm:trixie`; the run was interrupted. Expected to fail at signing because trixie has no `edgeprotecttools`.

### Proposal B: flash through the tentacle's PICO_PROBE (debugprobe) instead of KitProg3

Tentacles >= v0.6 carry a PICO_PROBE (Raspberry Pi debugprobe firmware, CMSIS-DAP v2 + UART bridge) and a level shifter.
octoprobe already has a stub for it: `DutProgrammerDebugprobe` (`programmer=debugprobe`, `NotImplementedError`).

Wiring proposal (same scheme as `NRF52840_USB_DONGLE` in `tentacle_specs.py`):

| Tentacle | Board | Note |
|---|---|---|
| GPIO_LEVELSHIFTER_2 | SWDCLK | |
| GPIO_LEVELSHIFTER_3 | SWDIO | |
| GPIO_LEVELSHIFTER_VDUT | VDDIO of the SWD pins (VTref on the debug header) | sets the level shifter voltage, may be 1.8 V |
| GPIO_LEVELSHIFTER_VDUT <=> GPIO_LEVELSHIFTER_OE | – | enables the level shifter |
| GPIO_LEVELSHIFTER_4 | P6_7 (UART TX) | optional: REPL via debugprobe UART |
| GPIO_LEVELSHIFTER_5 | P6_5 (UART RX) | optional |
| Relay (optional) | XRES <=> GND | hard reset without power cycling |
| GND | GND | |

- [ ] Check in the KIT_PSE84_AI schematic:
  - Where are SWDIO/SWDCLK? `pins.csv` lists `P6_0..P6_3` as "JTAG Debug I/O". Use the debug header if the board has one, otherwise test points.
  - The I/O voltage of port 6.
  - Whether the KitProg3 can be isolated from the SWD lines (jumpers / 0 Ω resistors). Otherwise KitProg3 and the debugprobe share the bus.
    A CMSIS-DAP probe normally releases the pins while idle, but this must be tested.
- [ ] It still needs **Infineon** OpenOCD: upstream OpenOCD has no PSE84 target or SMIF flash loader.
      Only the interface line changes: `source [find interface/cmsis-dap.cfg]` + `adapter serial <PICO_PROBE serial>` instead of `kitprog3.cfg`.
      Test whether Infineon OpenOCD accepts the debugprobe at `adapter speed` <= 12000 kHz.
- [ ] Benefits:
  - one generic programmer for every SWD board (nrf dongle, PSOC Edge, ...), implementing `DutProgrammerDebugprobe`
  - no dependency on the KitProg3 mode or firmware version
  - the KitProg3 tty no longer hides whether the target booted, if the REPL also moves to the debugprobe UART
- [ ] Drawback: more soldering, and SWD at 1.8 V needs the level shifter wired correctly.
- Recommendation: start with KitProg3 (no extra wiring, already implemented). Do Proposal B together with `DutProgrammerDebugprobe` for the nrf dongle.

## Open points

* **Serial format**: real tentacle serials look like `de6528b3cb57-8738` (`^\w{12}-\w{4}$`, 16 hex digits from PICO_INFRA).
  `1234567-8901` can never match a real tentacle. It is harmless in the inventory because labels are not printed for it
  (`print_label` defaults to False), but `serial_short_from_delimited()` would assert on it.
* HwVersion `V09` is a guess.
* KitProg3 USB PID `f155` is from memory. Infineon's OpenOCD udev rules don't list it explicitly.
