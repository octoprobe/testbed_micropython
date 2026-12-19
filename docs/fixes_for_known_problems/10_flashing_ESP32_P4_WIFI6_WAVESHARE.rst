Flashing the C5 on ESP32_P4_WIFI6_WAVESHARE
=============================================

The `Waveshare ESP32-P4-WIFI6-DB <https://docs.waveshare.com/ESP32-P4-WIFI6-DB>`_ has no radio on the ESP32-P4.
Wi-Fi and BLE are provided by the on-board ESP32-C5, which runs ESP-Hosted *slave* firmware and is connected to the P4 via SDIO
(CLK=18, CMD=19, D0..D3=14..17, C5 reset=54).
Flashing MicroPython onto the P4 does **not** touch the C5.

Why update
----------

* Factory firmware: ESP-Hosted 2.12.0
  (`esp32-c5-slave-260623.bin <https://github.com/waveshareteam/ESP32-P4-WIFI6-DB/tree/main/firmware/ESP32-C5>`_).
* MicroPython uses ESP-Hosted 2.13.x on the host side (``ports/esp32/main/idf_component.yml``).
  The mismatch shows up with ``esp.osdebug(0, esp.LOG_INFO)`` before ``network.WLAN().active(True)``:

  .. code-block:: text

      W transport: Version mismatch: Host [2.13.0] > Co-proc [2.12.0] ==> Upgrade co-proc to avoid RPC timeouts
      W transport: Co-processor fw did not report transport size,

* With 2.12.0, ``multi_wlan/01_ap_sta.py`` fails: the AP does not disconnect the station.
  With 2.13.1 it passes. Wi-Fi STA and BLE work with both versions.

Tentacle 202a was updated to 2.13.1 on 2026-12-19.

Overview
--------

The C5 is updated **over SDIO from the P4** using the ESP-Hosted example
`host_performs_slave_ota <https://github.com/espressif/esp-hosted-mcu/tree/main/examples/host_performs_slave_ota>`_.
No extra hardware is needed. The P4 temporarily runs this example and gets MicroPython again afterwards.

All builds use the same docker image as the MicroPython build (``mpbuild``), here ``espressif/idf:v5.5.5``.

.. code-block:: bash

    git clone --depth 1 --branch v2.13.1 https://github.com/espressif/esp-hosted-mcu.git
    cd esp-hosted-mcu
    export W=$(pwd)
    idf() { docker run --rm -v $W:$W -w $PWD --user $(id -u):$(id -g) -e HOME=/tmp espressif/idf:v5.5.5 \
        bash -c "git config --global --add safe.directory '*'; idf.py $*"; }

Step 1: Build the C5 firmware
-----------------------------

SDIO and BLE are the defaults for the ESP32-C5. The pins are fixed on the C5 side.

.. code-block:: bash

    cd $W/slave
    idf set-target esp32c5
    idf build
    # Result: build/network_adapter.bin (about 1.3 MB, version 2.13.1)

Step 2: Build the OTA program for the P4
-----------------------------------------

.. code-block:: bash

    cd $W/examples/host_performs_slave_ota
    cp $W/slave/build/network_adapter.bin components/ota_littlefs/slave_fw_bin/

Append to ``sdkconfig.defaults``:

.. code-block:: text

    # The P4 on this board is chip revision v3.x: binaries for < v3 do not boot.
    CONFIG_ESP32P4_SELECTS_REV_LESS_V3=n
    CONFIG_ESP32P4_REV_MIN_300=y

    # ESP32-C5 co-processor on Waveshare-specific SDIO pins.
    CONFIG_SLAVE_IDF_TARGET_ESP32C5=y
    CONFIG_ESP_HOSTED_P4_DEV_BOARD_NONE=y
    CONFIG_ESP_HOSTED_PRIV_SDIO_PIN_CMD_SLOT_1=19
    CONFIG_ESP_HOSTED_PRIV_SDIO_PIN_CLK_SLOT_1=18
    CONFIG_ESP_HOSTED_PRIV_SDIO_PIN_D0_SLOT_1=14
    CONFIG_ESP_HOSTED_PRIV_SDIO_PIN_D1_4BIT_BUS_SLOT_1=15
    CONFIG_ESP_HOSTED_PRIV_SDIO_PIN_D2_4BIT_BUS_SLOT_1=16
    CONFIG_ESP_HOSTED_PRIV_SDIO_PIN_D3_4BIT_BUS_SLOT_1=17
    CONFIG_ESP_HOSTED_SDIO_GPIO_RESET_SLAVE=54
    CONFIG_ESP_HOSTED_SDIO_RESET_ACTIVE_HIGH=y

    # OTA source: LittleFS image containing network_adapter.bin
    CONFIG_OTA_METHOD_LITTLEFS=y

In ``main/idf_component.yml`` pin ESP-Hosted to the same version as the C5 firmware
(the default ``"*"`` takes the newest version from the registry).
Do not use ``override_path``: the component is then not found as ``espressif__esp_hosted``.

.. code-block:: yaml

    espressif/esp_hosted:
      version: "==2.13.1"

.. code-block:: bash

    idf set-target esp32p4
    idf build
    # Check: no "clamped" warnings for ESP_HOSTED_* pins in the build output.

Step 3: Flash the P4 and run the OTA
------------------------------------

The P4 USB-C port is a CH343P USB-UART.
On the testbed: ``/dev/serial/by-id/usb-1a86_USB_Single_Serial_5CF7129471-if00``.

.. code-block:: bash

    mpmcp lowlevel-power --on dut --serials 202a
    cd $W/examples/host_performs_slave_ota/build
    python -m esptool --chip esp32p4 --port $PORT --baud 460800 \
        --before default-reset --after no-reset write-flash @flash_args

Then reset the P4 (RTS) and watch the serial output at 115200 baud.
The OTA takes about 15 s. Expected log:

.. code-block:: text

    host_performs_slave_ota: Slave firmware version: 2.12.9
    ota_littlefs: Version differs - proceeding with OTA from 2.12.9 to 2.13.1
    ota_littlefs: LittleFS OTA completed successfully
    host_performs_slave_ota: New firmware activated - slave will reboot
    host_performs_slave_ota: Restarting host to resync with slave...
    ...
    transport: co-processor transport size matches host transport size: 1536
    host_performs_slave_ota: Slave firmware version: 2.13.1
    host_performs_slave_ota: Versions compatible - OTA not required

The OTA writes to the inactive C5 OTA partition and activates it only after verification.
If the versions already match, the example does nothing.

Step 4: Restore MicroPython on the P4
-------------------------------------

The example used its own partition table (OTA slots, LittleFS ``storage``).
Erase the P4 flash before flashing MicroPython. This does not affect the C5.

.. code-block:: bash

    python -m esptool --chip esp32p4 --port $PORT erase-flash
    mpmcp highlevel-build-flash --serial 202a --firmware-build ~/micropython --log-folder <log_folder>

Verify on the REPL: with ``esp.osdebug(0, esp.LOG_INFO)``, ``network.WLAN().active(True)`` must not print a version mismatch
and must report ``co-processor transport size matches host transport size``.
Then run the network tests (``multi_net``, ``multi_wlan``, ``multi_bluetooth``) on the tentacle.

Recovery: flash the C5 via UART
-------------------------------

If the C5 no longer comes up after an OTA, it can only be flashed directly.
Waveshare exposes the C5 UART on pads ("Wireless Module UART Pads"), see the pinout image and schematic.
Connect a 3.3 V USB-UART adapter (TX, RX, GND), start the C5 in download mode (GPIO28 low during reset), then:

.. code-block:: bash

    cd $W/slave/build
    python -m esptool --chip esp32c5 --port /dev/ttyUSBx write-flash @flash_args

Not verified: the position of the pads and whether GPIO28 of the C5 is reachable on this board.
