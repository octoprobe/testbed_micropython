#!/usr/bin/env bash
#
# HOW TO USE
#
# 'cd' into a micropython repo and start this script:
#
#   build_firmware.sh                  # builds all boards below
#   build_firmware.sh nucleo_wb55rg    # builds one zephyr board
#
# The firmware is written to 'ports/zephyr/build-<board>/zephyr/'.
#
set -euo pipefail

export IMAGE=${IMAGE:-micropython/build-micropython-zephyr:v4.5.0-2}

BOARDS=("$@")
if [ ${#BOARDS[@]} -eq 0 ]; then
    BOARDS=(rpi_pico rpi_pico2/rp2350a/m33 nucleo_wb55rg xiao_ble/nrf52840/sense)
fi

git submodule update --init lib/micropython-lib

for BOARD in "${BOARDS[@]}"; do
    BUILD_DIR=ports/zephyr/build-${BOARD//\//_}
    set -x
    docker run --rm \
        -v "$PWD":"$PWD" -w "$PWD" \
        --user "$(id -u):$(id -g)" -e HOME=/tmp \
        "${IMAGE}" \
        west build -p auto -b "${BOARD}" -d "${BUILD_DIR}" ports/zephyr
    { set +x; } 2>/dev/null
    ls -l "${BUILD_DIR}"/zephyr/zephyr.{uf2,bin,hex} 2>/dev/null || true
done
