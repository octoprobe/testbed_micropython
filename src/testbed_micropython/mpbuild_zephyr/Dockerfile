# MicroPython Zephyr port build image.
#
# Based on micropython/build-micropython-arm:trixie, which already provides
# arm-none-eabi-gcc (Debian), cmake and python3.
# Adds west, the Zephyr host tools and a reduced Zephyr workspace
# (only the modules required for rpi_pico, rpi_pico2, nucleo_wb55rg and xiao_ble).
#
# No Zephyr SDK is installed: the Debian arm-none-eabi toolchain is used
# via ZEPHYR_TOOLCHAIN_VARIANT=gnuarmemb.

FROM micropython/build-micropython-arm:trixie

# Keep in sync with 'ZEPHYR_VERSION' in micropython/tools/ci.sh
ARG ZEPHYR_VERSION=v4.5.0
# West projects (modules) to fetch. Everything else is skipped.
ARG ZEPHYR_PROJECT_FILTER="-.*,+cmsis_6,+hal_nordic,+hal_rpi_pico,+hal_stm32,+littlefs,+mbedtls,+tf-psa-crypto,+picolibc"

ENV DEBIAN_FRONTEND=noninteractive

# 'picolibc-arm-none-eabi': The rp2040 second stage bootloader (hal_rpi_pico)
# is compiled with '--specs=picolibc.specs'. Only the specs file and the headers
# are required. The libraries (407MB) are not used and removed in the same layer.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ninja-build \
        device-tree-compiler \
        gperf \
        ccache \
        file \
        python3-venv \
        picolibc-arm-none-eabi \
    && rm -rf /var/lib/apt/lists/* \
    && rm -rf /usr/lib/picolibc/arm-none-eabi/lib

# Python venv with west and the Zephyr build requirements.
ENV VIRTUAL_ENV=/opt/zephyr-venv
ENV PATH=${VIRTUAL_ENV}/bin:${PATH}
RUN python3 -m venv ${VIRTUAL_ENV} \
    && pip install --no-cache-dir west

# Zephyr workspace.
# The '.git' directories are removed to save space (~1GB): 'west update' is not possible anymore,
# rebuild the image to change the zephyr version.
ENV ZEPHYR_WORKSPACE=/opt/zephyrproject
ENV ZEPHYR_BASE=${ZEPHYR_WORKSPACE}/zephyr
RUN west init --mr ${ZEPHYR_VERSION} ${ZEPHYR_WORKSPACE} \
    && cd ${ZEPHYR_WORKSPACE} \
    && west config manifest.project-filter -- "${ZEPHYR_PROJECT_FILTER}" \
    && west update --narrow --fetch-opt=--depth=1 \
    && pip install --no-cache-dir -r ${ZEPHYR_BASE}/scripts/requirements-base.txt \
    && find ${ZEPHYR_WORKSPACE} -mindepth 2 -name .git -prune -exec rm -rf {} + \
    && chmod -R a+rX ${ZEPHYR_WORKSPACE} ${VIRTUAL_ENV}

# mpbuild runs the container with '--user <uid>:<gid> -e HOME=/tmp':
# The workspace is read-only for that user.
#  * Allow git (called by the zephyr cmake scripts) to access the root-owned workspace.
#  * Preset 'zephyr.base', else 'west build' tries to write it into '.west/config'.
RUN git config --system --add safe.directory '*' \
    && cd ${ZEPHYR_WORKSPACE} \
    && west config --local zephyr.base zephyr

# Use the Debian arm-none-eabi toolchain instead of the Zephyr SDK.
ENV ZEPHYR_TOOLCHAIN_VARIANT=gnuarmemb
ENV GNUARMEMB_TOOLCHAIN_PATH=/usr

# Zephyr caches toolchain capabilities in $XDG_CACHE_HOME (or $HOME/.cache).
# Without a writable cache dir it falls back to the read-only $ZEPHYR_BASE/.cache.
ENV XDG_CACHE_HOME=/tmp
