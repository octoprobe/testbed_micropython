# build-micropython-zephyr

## Use in the testbed

A tentacle selects the zephyr build with the variant `ZEPHYR` (`ZEPHYR_VARIANT` in `build_api.py`):
`tags="build_variants=:ZEPHYR,..."` builds and tests `RPI_PICO` and `RPI_PICO-ZEPHYR`.

`build_api.py: build_zephyr()` is called instead of mpbuild. The testbed does not overwrite any build settings:

* USB VID/PID have to be the same as in the stock firmware: octoprobe finds the tty with it.
  They are defined in the micropython repo: `ports/zephyr/boards/<board>.conf`.
* `sys.implementation._build` is the default of the zephyr port, for example `ZEPHYR_RPI_PICO2`:
  octoprobe uses it to check the installed firmware, `run-tests.py` to select the file in `tests/target_wiring`.
* Firmware format: `zephyr.uf2` (picotool), `zephyr.hex` (adafruit-nrfutil), `firmware.dfu` converted with `tools/dfu.py` (dfu-util).
* The docker image is not published: If missing, `build_zephyr()` builds it from the `Dockerfile` (some minutes, once per machine).

Docker image to build the MicroPython Zephyr port (`ports/zephyr`).

Tested boards (Zephyr v4.5.0):

| Tentacle board | Zephyr board               | Firmware                                   |
| -------------- | -------------------------- | ------------------------------------------ |
| RPI_PICO       | `rpi_pico`                 | `build-rpi_pico/zephyr/zephyr.uf2`          |
| RPI_PICO2      | `rpi_pico2/rp2350a/m33`    | `build-rpi_pico2_rp2350a_m33/zephyr/zephyr.uf2` |
| NUCLEO_WB55    | `nucleo_wb55rg`            | `build-nucleo_wb55rg/zephyr/zephyr.bin` (`.hex`) |
| SEEED_XIAO_NRF52 | `xiao_ble/nrf52840/sense` | `build-xiao_ble_nrf52840_sense/zephyr/zephyr.hex` |

The board specific MicroPython settings are in `ports/zephyr/boards/<board>.conf`.
MicroPython has no Zephyr config for `rpi_pico/rp2040/w` (RPI_PICO_W).

## The image

One image for all boards: `micropython/build-micropython-zephyr:v4.5.0-2`.
The suffix is `ZEPHYR_IMAGE_REVISION` in `build_api.py`: Increment it if the `Dockerfile` changes.

* Base: `micropython/build-micropython-arm:trixie` (provides `arm-none-eabi-gcc` 14.2, cmake, python3).
* Added Debian packages: `ninja-build`, `device-tree-compiler`, `gperf`, `ccache`, `picolibc-arm-none-eabi`.
  * `picolibc-arm-none-eabi`: The rp2040 second stage bootloader is compiled with `--specs=picolibc.specs`.
    The picolibc libraries (407MB) are not used and removed. Zephyr builds picolibc from its module.
* Python venv `/opt/zephyr-venv`: `west` and `zephyr/scripts/requirements-base.txt`.
* Zephyr workspace `/opt/zephyrproject` (`ZEPHYR_BASE=/opt/zephyrproject/zephyr`) with only these modules:
  `cmsis_6`, `hal_nordic`, `hal_rpi_pico`, `hal_stm32`, `littlefs`, `mbedtls`, `tf-psa-crypto`, `picolibc`.
  * `littlefs`: required by `CONFIG_FILE_SYSTEM_LITTLEFS` (rpi_pico*)
  * `mbedtls`, `tf-psa-crypto`: required by bluetooth (nucleo_wb55rg)
* **No Zephyr SDK**: `ZEPHYR_TOOLCHAIN_VARIANT=gnuarmemb`, `GNUARMEMB_TOOLCHAIN_PATH=/usr` (the Debian toolchain).

The image may be run as any user, like mpbuild does (`--user <uid>:<gid> -e HOME=/tmp`):

* `west config zephyr.base` is preset, else `west build` tries to write into the read-only workspace.
* `XDG_CACHE_HOME=/tmp`, else zephyr writes its toolchain cache into the read-only `$ZEPHYR_BASE/.cache`.
* `git config --system safe.directory '*'`.

Size: 5.6GB (base 3.85GB, zephyr workspace 1.74GB). `hal_stm32` alone is 1.3GB.
The `.git` directories of the workspace are removed (~1GB).

The upstream CI uses `ghcr.io/zephyrproject-rtos/ci` with the Zephyr SDK instead, see
[tools/ci.sh](https://github.com/micropython/micropython/blob/master/tools/ci.sh) `ci_zephyr_setup`.

## Build the image

```bash
./build_image.sh
```

To add a board which requires more zephyr modules, extend `ZEPHYR_PROJECT_FILTER` in the `Dockerfile`.
Use `west list -a` inside the image to find the module names.

## Build the firmware

```bash
cd micropython
git submodule update --init lib/micropython-lib

docker run --rm -v $PWD:$PWD -w $PWD --user $(id -u):$(id -g) -e HOME=/tmp \
  micropython/build-micropython-zephyr:v4.5.0-2 \
  west build -p auto -b nucleo_wb55rg -d ports/zephyr/build-nucleo_wb55rg ports/zephyr
```

Replace `nucleo_wb55rg` by `rpi_pico`, `rpi_pico2/rp2350a/m33` or `xiao_ble/nrf52840/sense`.

Or use the script (builds all boards if no board is given):

```bash
cd micropython
/path/to/mpbuild_zephyr/build_firmware.sh
/path/to/mpbuild_zephyr/build_firmware.sh rpi_pico
```

Build times on a fresh checkout: about 50s per board.

Other options:

* `-p always`: pristine build.
* `-- -DOVERLAY_CONFIG=thread.conf`: enable `_thread`.
