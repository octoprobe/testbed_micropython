# pylint: disable=too-many-lines

"""
12pin Testpoints
----------------
These connectors match with https://github.com/WeActStudio/LogicAnalyzerV1.
These are the pins looking towards a connector soldered to a tentacle:
  GND, CH3, CH2, CH1, CH0, GND - top row, from left to right
  GND, CH7, CH6, CH5, CH4, CND - bottom row, from left to right

Assignments
  CH0: Trigger (not defined yet which gpio to use)
  CH1: extmod_a (signals for FUT_EXTMOD_HARDWARE)
  CH2: extmod_b (signals for FUT_EXTMOD_HARDWARE)
  CH3: extmod_c (signals for FUT_EXTMOD_HARDWARE)
"""

from __future__ import annotations

from octoprobe import (
    util_mcu_alif,
    util_mcu_esp,
    util_mcu_mimxrt,
    util_mcu_nrf,
    util_mcu_pico,
    util_mcu_psoc_edge,
    util_mcu_pyboard,
    util_mcu_samd,
)

from .constants import EnumFut, EnumTentacleType, TAG_TIER
from .tentacle_spec import McuConfig, TentacleSpecMicropython

# See "Tier" in https://github.com/micropython/micropython/tree/master
TAG_TIER1 = f",{TAG_TIER}=1"
TAG_TIER2 = f",{TAG_TIER}=2"
TAG_TIER3 = f",{TAG_TIER}=3"

AA_UNASSEMBLED = TentacleSpecMicropython(
    doc="""This tentacle has not been assembled yet""",
    solder_version_latest="",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="",
    futs=[],
    tags="mcu=rp2,programmer=picotool",
)

ADA_ITSYBITSY_M0 = TentacleSpecMicropython(
    doc="""
See: https://www.adafruit.com/product/3727
See: https://learn.adafruit.com/introducing-itsy-bitsy-m0
See: https://cdn-learn.adafruit.com/assets/assets/000/110/623/original/adafruit_products_Adafruit_ItsyBitsy_M0_pinout.png
See: https://micropython.org/download/ADAFRUIT_ITSYBITSY_M0_EXPRESS/


* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board RESET <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board D0 <=> Board D1

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint CH0/trigger <=> Board TODO
  * Testpoint CH1/extmod_a <=> Board D0
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ADA_ITSYBITSY_M0",  # ADAFRUIT_ITSYBITSY_M0_EXPRESS
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
    ],
    mcu_usb_id=util_mcu_samd.ADAFRUIT_ITSYBITSY_M0_EXPRESS_USB_ID,
    tags="board=ADAFRUIT_ITSYBITSY_M0_EXPRESS,mcu=samd,programmer=samd_bossac"
    + TAG_TIER1,
    programmer_args=["--offset=0x2000"],
    # -  Push the reset button twice or call machine.bootloader(). A drive
    #   icon should appear representing a virtual drive.
    # -  Copy the .uf2 file with the required firmware to that drive.
    mcu_config=McuConfig(
        micropython_perftest_args=["48", "20"],
    ),
)


ALIF_ENSEMBLE_E7 = TentacleSpecMicropython(
    doc="""
See: https://alifsemi.com/support/kits/ensemble-e7devkit/
See: https://alifsemi.com/download/AUGD0010
See: https://alifsemi.com/download/SCHEM0004
See: https://github.com/micropython/alif-security-toolkit/

* USB DUT is connected to 'PROG USB'

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * not required

* FUT_EXTMOD_HARDWARE
  * Board J11-7(P0_4) <=> Board J11-9(P0_5)
  * Board J11-12(P1_0) <=> Board J11-3(P0_2)
  * Board J11-14(P1_1) <=> Board J11-5(P0_3)
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ALIF_ENSEMBLE_E7",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
    ],
    mcu_usb_id=util_mcu_alif.ALIF_USB_ID,
    tags="board=ALIF_ENSEMBLE,mcu=alif,programmer=alif-security-toolkit" + TAG_TIER2,
    programmer_args=[""],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)


ARDUINO_NANO_33 = TentacleSpecMicropython(
    doc="""
See: https://store.arduino.cc/products/arduino-nano-33-ble
See: https://www.berrybase.ch/arduino-nano-33-ble-sense-rev2-ohne-header
See: https://content.arduino.cc/assets/Nano_BLE_MCU-nRF52840_PS_v1.1.pdf
See: https://content.arduino.cc/assets/Pinout-NANOble_latest.png

* Bootmode
  * Board RESET <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Baord TX (P1.03) <=> Board RX (P1.10)

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint CH0/trigger <=> Board TODO
  * Testpoint CH1/extmod_a <=> Baord TX (P1.03)
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ARDUINO_NANO_33",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        # Nordic Bluetooth stack needs to be updated
        # Currently not working properly
        # EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_nrf.ARDUINO_NANO_33_USB_ID,
    tags="board=ARDUINO_NANO_33_BLE_SENSE,mcu=nrf,programmer=bossac" + TAG_TIER2,
    programmer_args=["--offset=0x16000"],
    mcu_config=McuConfig(),
)

NRF52840_USB_DONGLE = TentacleSpecMicropython(
    doc="""
See: https://www.nordicsemi.com/Products/Development-hardware/nRF52840-Dongle
See: https://micropython.org/download/PCA10059/
See: https://docs-be.nordicsemi.com/bundle/ug_nrf52840_dongle/page/UG/nrf52840_Dongle/Images/nRF52840_dongle_front.svg
See: https://docs-be.nordicsemi.com/bundle/ug_nrf52840_dongle/page/UG/nrf52840_Dongle/Images/nRF52840_dongle_back.svg
See: https://www.octoprobe.org/testbed_micropython/tentacle_inventory/tentacle_spec_NRF52840_USB_DONGLE.md

This dongle uses SWD from PICO_PROBE for programming. This has not been implemented yet

* SWD
  * Board SWDCL <=> Tentacle GPIO_LEVELSHIFTER_2
  * Board SWDIO <=> Tentacle GPIO_LEVELSHIFTER_3
  * Board VDD <=> Tentacle GPIO_LEVELSHIFTER_VDUT
  * Tentacle GPIO_LEVELSHIFTER_VDUT <=> Tentacle GPIO_LEVELSHIFTER_OE

* UART
  * Board D.13 <=> Tentacle GPIO_LEVELSHIFTER_4
  * Board D.15 <=> Tentacle GPIO_LEVELSHIFTER_5

* Bootmode
  * no wiring
""",
    solder_version_latest="v0.1",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="NRF52840_USB_DONGLE",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        # Nordic Bluetooth stack needs to be updated
        # Currently not working properly
        # EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_nrf.ARDUINO_NANO_33_USB_ID,
    tags="board=pca10059,mcu=nrf,programmer=picoprobe" + TAG_TIER2,
    programmer_args=[""],
    mcu_config=McuConfig(),
)


SEEED_XIAO_NRF52 = TentacleSpecMicropython(
    doc="""
See: https://www.seeedstudio.com/Seeed-XIAO-BLE-Sense-nRF52840-p-5253.html
See: https://wiki.seeedstudio.com/XIAO_BLE/
See: https://files.seeedstudio.com/wiki/XIAO-BLE/XIAO_nRF52840_front_pinout.png
See: https://micropython.org/download/SEEED_XIAO_NRF52/

* Bootmode
  * no wiring: The bootloader is started by opening the tty with 1200 baud.
  * If the firmware is broken: Double tap the reset button on the board.

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board D6 (P1.11, UART TX) <=> Board D7 (P1.12, UART RX)
  * Board D5 (P0.05, I2C SCL) <=> Board D3 (P0.29)
  * Board D4 (P0.04, I2C SDA) <=> Board D2 (P0.28)
  Note: Only D6-D7 is used by the tests as of 2026-12.
    The I2C wires are optional (not soldered on 6e36). They are prepared for 'machine_i2c_target.py': The nrf port does not implement 'machine.I2CTarget' yet.
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="SEEED_XIAO_NRF52",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        # FUT_BLE: See ARDUINO_NANO_33
    ],
    mcu_usb_id=util_mcu_nrf.SEEED_XIAO_NRF52_USB_ID,
    tags="board=SEEED_XIAO_NRF52,build_variants=:ZEPHYR,mcu=nrf,programmer=adafruit-nrfutil"
    + TAG_TIER2,
    # sd-req 0x0123: SoftDevice s140 7.3.0
    programmer_args=["--dev-type", "0x0052", "--sd-req", "0x0123"],
    mcu_config=McuConfig(),
)


ESP32_DEVKIT = TentacleSpecMicropython(
    doc="""
See: ESP32-DevKitC V4
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/_images/esp32_devkitC_v4_pinlayout.png

Connections

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board GPIO0 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5
  * Board 12 <=> Board 13

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint "extmod" <=> Board 5/U0RXD/RX

v1.0: initial
v1.1: Use GPIO0 to allow octoprobe to select bootloader mode
v1.2: New FUT_EXTMOD_HARDWARE 4-5, 12-13
""",
    solder_version_latest="v1.2",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_DEVKIT",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_USB_ID,
    tags="board=ESP32_GENERIC,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32",
        "--baud=460800",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x1000",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)


ESP32_C2_DEVKIT = TentacleSpecMicropython(
    doc="""
See: ESP8684-DevKitC-02C-N4X
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c2/esp8684-devkitc-02/user_guide.html
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c2/_images/esp8684-devkitc-02-pinout_v1.0.png

Connections

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board GPIO8 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5
  * Board 6 <=> Board 7


v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_C2_DEVKIT",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_C2_USB_ID,
    tags="board=ESP32_GENERIC_C2,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32c2",
        "--baud=921600",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x0",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)

ESP32_C3_DEVKIT1 = TentacleSpecMicropython(
    doc="""
See: ESP32-C3-DevKitC-01
See: https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32c3/hw-reference/esp32c3/user-guide-devkitm-1.html
See: https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32c3/_images/esp32-c3-devkitm-1-v1-pinout.png

Connections

* GND
  * Board GND <=> Tentacle GND
  * Tentacle v0.6 C217/1uF: unsolder

* Bootmode
  * Board GPIO0 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5
  * Board 6 <=> Board 7

v1.0: initial
v1.1: Use GPIO0 to allow octoprobe to select bootloader mode
v1.2: Tentacle v0.6 or newer: Ramp of 5V/150ms is too slow - Unsolder C217/1uF on Tentaclce!
v1.3: New: FUT_EXTMOD_HARDWARE 4-5, 6-7
v1.4: Bootmode: GPIO9
""",
    solder_version_latest="v1.4",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_C3_DEVKIT1",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_C3_USB_ID,
    tags="board=ESP32_GENERIC_C3,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32c3",
        "--baud=921600",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x0",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)


ESP32_C3_DEVKIT2 = TentacleSpecMicropython(
    doc="""
See: ESP32-C3-DevKitC-02
See: https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32c3/hw-reference/esp32c3/user-guide-devkitc-02.html
See: https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32c3/_images/esp32-c3-devkitc-02-v1-pinout.png

Connections

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board GPIO9 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5
  * Board 6 <=> Board 7

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_C3_DEVKIT2",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_C3_USB_ID,
    tags="board=ESP32_GENERIC_C3,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32c3",
        "--baud=921600",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x0",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)

ESP32_C5_DEVKIT = TentacleSpecMicropython(
    doc="""
See: ESP32-C5-DevKitC-1-N8R8
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c5/esp32-c5-devkitc-1/index.html
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c5/_images/esp32-c5-devkitc-1-pin-layout_v1.2.png

Connections

* USB DUT is connected to 'USB'

* GND
  * Board GND <=> Tentacle GND

* Fast Power slew rate to prevent ESP32 to hang forever
  * Tentacle v0.6, v0.7: unsolder C217/1uF
  * Tentacle v0.8+: USB DUT is connected to 'USB'

* Bootmode
  * Board GPIO28 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board GPIO4 <=> GPIO5
  * Board GPIO6 <=> GPIO7

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_C5_DEVKIT",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_C5_USB_ID,
    tags="board=ESP32_GENERIC_C5,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32c5",
        "--baud=921600",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x2000",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)

ESP32_C6_DEVKIT = TentacleSpecMicropython(
    doc="""
See: ESP32-C6-DevKitC-1-N8
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/index.html
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/_images/esp32-c6-devkitc-1-pin-layout.png

See: https://github.com/micropython/micropython/pull/19859

Connections

* USB DUT is connected to 'USB'

* GND
  * Board GND <=> Tentacle GND

* Fast Power slew rate to prevent ESP32 to hang forever
  * Tentacle v0.6, v0.7: unsolder C217/1uF
  * Tentacle v0.8+: USB DUT is connected to 'USB'

* Bootmode
  * Board GPIO9 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board GPIO4 <=> GPIO5
  * Board GPIO6 <=> GPIO7

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_C6_DEVKIT",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_C6_USB_ID,
    tags="board=ESP32_GENERIC_C6,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32c6",
        "--baud=921600",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x0000",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)

ESP32_S2_DEVKIT = TentacleSpecMicropython(
    doc="""
See: ESP32-S2-DevKitC-1-N8R2
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s2/esp32-s2-devkitc-1/index.html
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s2/_images/esp32-s2-devkitc-1-v1-pinout.png

Connections

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board GPIO0 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* USB DUT is connected to 'USB'

* FUT_EXTMOD_HARDWARE
  * Board GPIO4 <=> Board GPIO5
  * Board GPIO10 <=> Board GPIO11

* Tentacle v0.7: SLEW_RATE_SOLDER_BRIDGE removed

v1.0: Use GPIO0 to allow octoprobe to select bootloader mode
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_S2_DEVKIT",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_S2_USB_ID,
    tags="board=ESP32_GENERIC_S2,mcu=esp32,programmer=esptool" + TAG_TIER1,
    # https://micropython.org/download/ESP32_GENERIC_S2/
    programmer_args=[
        "--chip=esp32s2",
        "--baud=460800",
        "write-flash",
        "0x1000",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=2.0,
    mcu_config=McuConfig(),
)

ESP32_S3_DEVKIT = TentacleSpecMicropython(
    doc="""
See: Espressif ESP32-S3-DevKitC-1-N8R8
See: https://www.adafruit.com/product/5336
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/index.html
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/_images/ESP32-S3_DevKitC-1_pinlayout_v1.1.jpg

Connections

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board GPIO0 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board GPIO4 <=> Board GPIO5
  * Board GPIO10 <=> Board GPIO11

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint CH0/trigger <=> Board GPIO6
  * Testpoint CH1/extmod_a <=> Board GPIO4

v1.0: USB DUT is connected to 'UART'
v1.1: USB DUT is connected to 'USB'
v1.2: Use GPIO0 to allow octoprobe to select bootloader mode
v1.3: New: FUT_EXTMOD_HARDWARE 4-5, 10-11
""",
    solder_version_latest="v1.3",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_S3_DEVKIT",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_S3_USB_ID,
    # TODO: board=ESP32_GENERIC_S3:UM_FEATHERS3
    tags="board=ESP32_GENERIC_S3,mcu=esp32,programmer=esptool" + TAG_TIER1,
    # https://micropython.org/download/ESP32_GENERIC_S3/
    programmer_args=[
        "--chip=esp32s3",
        "--baud=460800",
        "write-flash",
        "0x0",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=2.0,
    mcu_config=McuConfig(),
)


ESP32_H2_DEVKIT = TentacleSpecMicropython(
    doc="""
See: ESP32-H2-DevKitM-1-N4S
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32h2/esp32-h2-devkitm-1/user_guide.html
See: https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32h2/_images/esp32-h2-devkitm-1-v1.2_pinlayout.png

Connections

* Board ESP32-H2 USB (not UART) <=> Tentacle USB

* GND
  * Board GND <=> Tentacle GND
  * Tentacle v0.6 C217/1uF: unsolder

* Bootmode
  * Board GPIO9 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board Pin4 <=> Board Pin5 (uart,pwm,counter)
  * Board Pin10 <=> Board Pin11 (i2c, encoder)

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_H2_DEVKIT",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_H2_USB_ID,
    tags="board=ESP32_GENERIC_H2,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32h2",
        "--baud=460800",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x0",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)


ESP32_P4_WIFI6_WAVESHARE = TentacleSpecMicropython(
    doc="""
See: Waveshare SKU35800 ESP32-P4-WIFI6-DB
See: https://docs.waveshare.com/ESP32-P4-WIFI6-DB
See: https://docs.waveshare.com/assets/images/ESP32-P4-WIFI6-DB-details-inter-bf65f5316f0b173d1344f9ab9da78ec3.webp
See: https://github.com/waveshareteam/ESP32-P4-WIFI6-DB/raw/main/hardware/ESP32-P4-WIFI6-DB.pdf

C5 wireless coprocessor:
  * Factory firmware (ESP-Hosted 2.12.0):
    https://github.com/waveshareteam/ESP32-P4-WIFI6-DB/blob/main/firmware/ESP32-C5/esp32-c5-slave-260623.bin
  * Tentacle 202a: Updated to ESP-Hosted 2.13.1 on 2026-12-19, matching the host side of MicroPython.
    With 2.12.0, multi_wlan/01_ap_sta.py fails (the AP does not disconnect the station).
    Update via SDIO from the P4 (no extra hardware):
    https://github.com/espressif/esp-hosted-mcu/tree/main/examples/host_performs_slave_ota
  * https://www.octoprobe.org/testbed_micropython/fixes_for_known_problems/10_flashing_ESP32_P4_WIFI6_WAVESHARE.html

Connections

* Board ESP32-P4 USB <=> Tentacle USB

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board BOOT button <=> Tentacle Relay 1a
  * Tentacle Relay 1b <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board Pin4 <=> Board Pin5 (uart,pwm,counter)
  * Board Pin20 <=> Board Pin21 (i2c, encoder)

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="ESP32_P4_WIFI6_WAVESHARE",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.ESP32_P4_USB_ID,
    tags="board=WAVESHARE_ESP32_P4_WIFI6_DB,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32p4",
        "--baud=460800",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x2000",
        "--no-progress",
        "--compress",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(),
)

KIT_PSE84_AI = TentacleSpecMicropython(
    doc="""
See: https://www.infineon.com/evaluation-board/kit-pse84-ai
See: https://www.infineon.com/assets/row/public/documents/30/44/infineon-kit-pse84-ai-user-guide-usermanual-en.pdf
See: https://github.com/micropython/micropython/tree/master/ports/psoc-edge
See: https://github.com/micropython/micropython/pull/18910
See: https://docs.micropython.org/en/latest/psoc-edge/quickref.html
See: experiments/tentacle_psoc-edge.md

MCU: PSOC Edge E84 (PSE846GPS2DBZC4), MicroPython runs on the CM33 (non secure).

* USB
  * USB <=> USB same side as the buttons (KitProg3 USB-C)
    * Flashing: Infineon openocd via KitProg3 (SWD), programmer=openocd-kitprog3
    * REPL: KitProg3 USB-UART bridge (P6_5/P6_7, 115200 baud)
  *   The second USB-C connector (target USB) is NOT connected.

* GND
  * Board J14 GND <=> Tentacle GND

* Bootmode
  * not required (SWD)

* FUT_EXTMOD_HARDWARE
  * BOARD P16_0 <=> BOARD P16_1 (uart)
  * BOARD P17_2 <=> BOARD P17_0/I2C_SCL_3V3 (i2c scl)
  * BOARD P17_3 <=> BOARD P17_1/I2C_SDA_3V3 (i2c sda)

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="KIT_PSE84_AI",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        # network.WLAN and bluetooth are not yet part of the port.
        # EnumFut.FUT_WLAN,
        # EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_psoc_edge.KITPROG3_USB_ID,
    tags="board=KIT_PSE84_AI,mcu=psoc-edge,programmer=openocd-kitprog3" + TAG_TIER2,
    programmer_args=[],
    # The KitProg3 tty appears before the target has booted (secure boot + QSPI)
    power_on_delay_s=2.0,
    mcu_config=McuConfig(),
)


LOLIN_C3_MINI = TentacleSpecMicropython(
    doc="""
See: https://www.wemos.cc/en/latest/c3/c3_mini.html
See: https://www.wemos.cc/en/latest/_images/c3_mini_v2.1.0_4_16x9.png

Connections

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board Button 9 close to edge <=> Tentacle Relay 1a
  * Board Button 9 close to VBUS <=> Tentacle Relay 1b

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5
  * Board 0 <=> Board 1

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint CH0/trigger <=> Board 1
  * Testpoint CH1/extmod_a <=> Board 5/U0RXD/RX

v1.0: initial
v1.1: Use relais to allow octoprobe to press boot button
v1.2: New: FUT_EXTMOD_HARDWARE 4-5, 0-1
""",
    solder_version_latest="v1.2",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="LOLIN_C3_MINI",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        # WLAN and BLE do not work reliably
        # EnumFut.FUT_WLAN,
        # EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_esp.LOLIN_C3_MINI_USB_ID,
    tags="board=LOLIN_C3_MINI,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32c3",
        "--baud=460800",
        "--before=default-reset",
        "--after=hard-reset",
        "write-flash",
        "0x0",
        "--no-progress",
        "--compress",
    ],
    mcu_config=McuConfig(),
)

LOLIN_D1_MINI = TentacleSpecMicropython(
    doc="""
See: https://www.wemos.cc/en/latest/d1/d1_mini.html
See: https://www.wemos.cc/en/latest/tutorials/d1/get_started_with_micropython_d1.html

Connections

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board D1/5/rx <=> Board D2/4/tx

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint "extmod" <=> Board D1/5/rx

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="LOLIN_D1_MINI",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
    ],
    tags="board=ESP8266_GENERIC,mcu=esp8266,programmer=esptool" + TAG_TIER3,
    programmer_args=[
        "--chip=esp8266",
        "--baud=1000000",
        "write-flash",
        "0x0",
        "--no-progress",
        "--flash-size=4MB",
        "--flash-mode=dio",
    ],
    power_on_delay_s=1.0,
    mcu_config=McuConfig(
        micropython_perftest_args=["50", "36"],
    ),
)


NUCLEO_WB55 = TentacleSpecMicropython(
    doc="""
See: https://micropython.org/download/NUCLEO_WB55/
See: https://www.st.com/en/evaluation-tools/p-nucleo-wb55.html
See: https://www.st.com/en/evaluation-tools/nucleo-wb55rg.html
See: https://www.st.com/resource/en/user_manual/um2819-stm32wb-nucleo64-board-mb1355-stmicroelectronics.pdf
See: https://stm32python.gitlab.io/en/docs/Micropython/stm32wb55
See headers: https://os.mbed.com/platforms/ST-Nucleo-WB55RG/ (broken)
See - old doc rev1, but detailed: https://fcc.report/FCC-ID/YCP-MB1355002/5777411.pdf
See - old doc rev2, but detailed: https://community.st.com/ysqtg83639/attachments/ysqtg83639/mcu-wireless-forum/22082/1/P-NUCLEO-WB55%20User%20Manual%20UM2435%20Rev%202%20April%202019.pdf

Connections

* Bootmode
  * Board CN7-pin7(BOOT0) <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Board CN7-pin5(3V3)

* GND
  * Board CN7-pin8(GND) <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board CN7-pin28(X1/A0) <=> Board CN7-pin30(X2/A1)
  * Board D0 <=> Board D1
  * Board D13 <=> Board D15 (I2C SCL)
  * Board D12 <=> Board D14 (I2C SDA)

Board setup:
* CN1: USB cable
  Note:
    USB_STLINK CN15: located on the back side of 'LED4'
    USB_MCU    CN1 : located on the back side of 'RESET'
* JP1: all open. But "USB MCU" closed.
* JP2: closed
* JP3: closed
* JP4: closed
* JP5: all closend. But "GND" open.
* JP6: closed

v1.0: initial
v1.2: Removed Testpoints.
      FUT_EXTMOD_HARDWARE
        Added: D13-D15, D12-D14
""",
    solder_version_latest="v1.2",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="NUCLEO_WB55",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_pyboard.NUCLEO_WB55_USB_ID,
    tags="build_variants=:ZEPHYR,mcu=stm32,programmer=dfu-util" + TAG_TIER1,
    mcu_config=McuConfig(),
)

PYBV11 = TentacleSpecMicropython(
    doc="""
See: https://micropython.org/download/PYBV11/
See: https://docs.micropython.org/en/latest/pyboard/quickref.html

Connections

* Fast Power slew rate to make repl connections unstable
  * Tentacle v0.6, v0.7: unsolder C217/1uF, R150 between 5V and GND
    * Still unstable!

* Bootmode
  * Board BOOT0 <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Board +3V3

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board X1 <=> Board X2
  * Board X3 <=> Board X9
  * Board X4 <=> Board X10

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint CH0/trigger <=> Board TODO
  * Testpoint CH1/extmod_a <=> Board X1

v1.0: initial
v1.1: Added: X3-X9, X4-X10
""",
    solder_version_latest="v1.1",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="PYBV11",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
    ],
    mcu_usb_id=util_mcu_pyboard.PYBOARD_USB_ID,
    # TODO: Enable all board variants when issue fixed: https://github.com/micropython/micropython/issues/16498
    tags="build_variants=:DP:THREAD:DP_THREAD,mcu=stm32,programmer=dfu-util"
    + TAG_TIER1,
    # tags="build_variants=,mcu=stm32,programmer=dfu-util",
    mcu_config=McuConfig(),
)


PYBLITEV10 = TentacleSpecMicropython(
    doc="""
See: https://store.micropython.org/product/PYBLITEv1.0

Connections: same as PYBV11
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="PYBLITEV10",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
    ],
    tags="mcu=stm32,programmer=dfu-util" + TAG_TIER1,
    mcu_config=McuConfig(),
)


PYBD_SF2 = TentacleSpecMicropython(
    doc="""
See: https://store.micropython.org/product/PYBD-SF2-W4F2

Connections: same as PYBV11
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="PYBD_SF2",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    tags="mcu=stm32,programmer=dfu-util" + TAG_TIER1,
    mcu_config=McuConfig(),
)


PYBD_SF6 = TentacleSpecMicropython(
    doc="""
See: https://store.micropython.org/product/PYBD-SF6-W4F2

Connections: same as PYBV11
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="PYBD_SF6",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    tags="mcu=stm32,programmer=dfu-util" + TAG_TIER1,
    mcu_config=McuConfig(),
)

_RPI_PICO_SOLDER_VERSION_LATEST = "v1.1"

RPI_PICO = TentacleSpecMicropython(
    doc="""
See: https://micropython.org/download/RPI_PICO

Connections: The same as RPI_PICO2_W
""",
    solder_version_latest=_RPI_PICO_SOLDER_VERSION_LATEST,
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="RPI_PICO",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
    ],
    mcu_usb_id=util_mcu_pico.RPI_PICO_USB_ID,
    tags="build_variants=:ZEPHYR,mcu=rp2,programmer=picotool" + TAG_TIER1,
    mcu_config=McuConfig(),
)

RPI_PICO_W = TentacleSpecMicropython(
    doc="""
See: https://micropython.org/download/RPI_PICO

Connections: The same as RPI_PICO2_W
""",
    solder_version_latest=_RPI_PICO_SOLDER_VERSION_LATEST,
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="RPI_PICO_W",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_pico.RPI_PICO_USB_ID,
    tags="mcu=rp2,programmer=picotool" + TAG_TIER1,
    mcu_config=McuConfig(),
)

RPI_PICO2 = TentacleSpecMicropython(
    doc="""
See: https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html#raspberry-pi-pico-2-w24

Connections: The same as RPI_PICO2_W
""",
    solder_version_latest=_RPI_PICO_SOLDER_VERSION_LATEST,
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="RPI_PICO2",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
    ],
    mcu_usb_id=util_mcu_pico.RPI_PICO2_USB_ID,
    tags="build_variants=:RISCV:ZEPHYR,mcu=rp2,programmer=picotool" + TAG_TIER1,
    mcu_config=McuConfig(),
)


RPI_PICO2_W = TentacleSpecMicropython(
    doc="""
See: https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html#raspberry-pi-pico-2-w24

Connections

* Bootmode
  * Board TP6 (Bootsel) <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board GP0 <=> Board GP1
  * Board GP4 <=> Board GP6
  * Board GP5 <=> Board GP7

* Testpoints
  * Testpoint GND <=> Tentacle GND
  * Testpoint CH0/trigger <=> Board GP2
  * Testpoint CH1/extmod_a <=> Board GP0

v1.0: initial
v1.1: Add GP4 <=> GP6, GP5 <=> GP7
""",
    solder_version_latest=_RPI_PICO_SOLDER_VERSION_LATEST,
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="RPI_PICO2_W",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    mcu_usb_id=util_mcu_pico.RPI_PICO2_USB_ID,
    # TODO: No RISCV variant for the RPI_PICO2_W.
    tags="mcu=rp2,programmer=picotool" + TAG_TIER1,
    mcu_config=McuConfig(),
)


TEENSY40 = TentacleSpecMicropython(
    doc="""
See: https://www.pjrc.com/store/teensy40.html
See: https://micropython.org/download/TEENSY40
See: https://raw.githubusercontent.com/KurtE/TeensyDocuments/master/Teensy4%20Pins.pdf?utm_source=chatgpt.com

Connections

* GND
  * Board GND <=> Tentacle GND

* Bootmode
  * Board PROGRAM <=> Tentacle Relay 1b
  * Tentacle Relay 1a <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board D0 <=> Board D1
  * Board D2 <=> Board D3
  * Board D11 <=> Board D12
  * Board A3 <=> Board A4
  * Board A5 <=> Board A6

v1.0: initial
v1.1: Remove Testpoints. Add A3-A4, A5-A6
""",
    solder_version_latest="v1.1",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="TEENSY40",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
    ],
    mcu_usb_id=util_mcu_mimxrt.TEENSY40_USB_ID,
    tags="mcu=mimxrt,programmer=teensy_loader_cli" + TAG_TIER1,
    programmer_args=[
        "--mcu=imxrt1062",
    ],
    mcu_config=McuConfig(),
)


UM_TINYPICO = TentacleSpecMicropython(
    doc="""
ESP32_GENERIC firmware using UM_TINYPICO board
See: https://www.tinypico.com/

Connections

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint "extmod" <=> Board 4

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="UM_TINYPICO",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        # could get these from board.json
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    # mcu_usb_id=,
    tags="board=ESP32_GENERIC,mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32",
        "--baud=921600",
        "write-flash",
        "0x1000",
        "--no-progress",
        "--compress",
    ],
    mcu_config=McuConfig(),
)


UM_FEATHERS2 = TentacleSpecMicropython(
    doc="""
See: https://feathers2.io/

Connections

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint "extmod" <=> Board 4

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="UM_FEATHERS2",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
    ],
    # TODO: board_variants=ESP32_GENERIC_S2:UM_FEATHERS2
    tags="mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32s2",
        "write-flash",
        "0x1000",
        "--no-progress",
        "--compress",
    ],
    mcu_config=McuConfig(),
)


UM_FEATHERS3 = TentacleSpecMicropython(
    doc="""
See: https://feathers3.io

Connections

* GND
  * Board GND <=> Tentacle GND

* FUT_EXTMOD_HARDWARE
  * Board 4 <=> Board 5

* Testpoints
  * Testpoint "GND" <=> Tentacle GND
  * Testpoint "extmod" <=> Board 4

v1.0: initial
""",
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="UM_FEATHERS3",
    futs=[
        EnumFut.FUT_MCU_ONLY,
        EnumFut.FUT_EXTMOD_HARDWARE,
        EnumFut.FUT_WLAN,
        EnumFut.FUT_BLE,
    ],
    # TODO: board=ESP32_GENERIC_S3:UM_FEATHERS3
    tags="mcu=esp32,programmer=esptool" + TAG_TIER1,
    programmer_args=[
        "--chip=esp32s3",
        "write-flash",
        "0x0",
        "--no-progress",
        "--compress",
    ],
    mcu_config=McuConfig(),
)


########### Testbed Showcase


DOC_TENTACLE_PYBV11 = """
See: https://github.com/octoprobe/testbed_showcase/tree/main/docs/tentacle_MCU_PYBV11
"""
MCU_PYBV11 = TentacleSpecMicropython(
    doc=DOC_TENTACLE_PYBV11,
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="MCU_PYBV11",
    futs=[],
    mcu_usb_id=util_mcu_pyboard.PYBOARD_USB_ID,
    tags="boards=PYBV11:PYBV11-DP:PYBV11-THREAD:PYBV11-DP_THREAD,mcu=stm32,programmer=dfu-util"
    + TAG_TIER1,
    relays_closed={},
    mcu_config=McuConfig(),
)


DOC_TENTACLE_RPI_PICO = """
See: https://github.com/octoprobe/testbed_showcase/tree/main/docs/tentacle_MCU_RPI_PICO
"""
MCU_RPI_PICO = TentacleSpecMicropython(
    doc=DOC_TENTACLE_RPI_PICO,
    solder_version_latest="v1.0",
    tentacle_type=EnumTentacleType.TENTACLE_MCU,
    tentacle_tag="MCU_RPI_PICO",
    futs=[],
    mcu_usb_id=util_mcu_pico.RPI_PICO_USB_ID,
    tags="boards=RPI_PICO,mcu=rp2,programmer=picotool" + TAG_TIER1,
    relays_closed={},
    mcu_config=McuConfig(),
)


# DOC_TENTACLE_RPI_PICO2 = """
# See: https://github.com/octoprobe/testbed_showcase/tree/main/docs/tentacle_MCU_RPI_PICO
# """
# MCU_RPI_PICO2 = TentacleSpecMicropython(
#     tentacle_type=EnumTentacleType.TENTACLE_MCU,
#     tentacle_tag="MCU_RPI_PICO2",
#     futs=[],
#     doc=DOC_TENTACLE_RPI_PICO2,
#     mcu_usb_id=util_mcu_pico.RPI_PICO2_USB_ID,
#     tags="boards=RPI_PICO2:RPI_PICO2-RISCV,mcu=rp2,programmer=picotool",
#     relays_closed={},
#     mcu_config=McuConfig(),
# )


# DOC_TENTACLE_DEVICE_POTPOURRY = """
# FT232RL
#   https://www.aliexpress.com/item/1005006445462581.html
# I2C EEPROM AT24C08
#   https://www.aliexpress.com/item/1005005344566156.html
# 1Wire Temperature Sensor DS18B20 TO-92
#   https://www.aliexpress.com/item/1005004987470850.html
# """
# DEVICE_POTPOURRY = TentacleSpecMicropython(
#     tentacle_type=EnumTentacleType.TENTACLE_DEVICE_POTPOURRY,
#     tentacle_tag="DEVICE_POTPOURRY",
#     futs=[],
#     doc=DOC_TENTACLE_DEVICE_POTPOURRY,
#     tags="",
#     relays_closed={},
# )  # type: ignore[var-annotated]

# DOC_TENTACLE_DAQ_SALEAE = """
# USB Logic Analyzer 24MHz 8 Channel
# https://www.aliexpress.com/item/4000146595503.html
# https://sigrok.org/wiki/Noname_Saleae_Logic_clone
# """
# DAQ_SALEAE = TentacleSpecMicropython(
#     tentacle_type=EnumTentacleType.TENTACLE_DAQ_SALEAE,
#     tentacle_tag="DAQ_SALEAE",
#     futs=[],
#     doc=DOC_TENTACLE_DAQ_SALEAE,
#     tags="daq=saleae_clone",
#     relays_closed={},
# )  # type: ignore[var-annotated]
