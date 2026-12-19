Fixes for known problems
===============================

More fixes
----------

.. toctree::
   :glob:
   :maxdepth: 1

   [0-9]*


DUT rpi_pico: Remotely flash
--------------------------------

This will bring the PICO into boot mode and.

.. code-block:: bash

    # Force discover all tentacles
    op query --poweron
    export TENTACLE=5f2c
    # Power off DUT
    op power --serials=$TENTACLE --off dut
    # Press boot button
    op exec-infra --serials=$TENTACLE 'set_relays([(1, True)])'
    # Power on DUT
    op power --serials=$TENTACLE --on dut
    # Release boot button
    op exec-infra --serials=$TENTACLE 'set_relays([(1, False)])'

If automount is enabled, the filesystem will appear, if not:

.. code-block:: bash

    sudo mount /dev/sda1 /tmp/x


If you prefer to use `picotool`:

.. code-block:: bash

    sudo dmesg --follow
    [492022.916948] usb 1-3.1.4.3: new full-speed USB device number 89 using xhci_hcd
    [492023.002413] usb 1-3.1.4.3: New USB device found, idVendor=2e8a, idProduct=0003, bcdDevice= 1.00
    [492023.002432] usb 1-3.1.4.3: New USB device strings: Mfr=1, Product=2, SerialNumber=3
    [492023.002473] usb 1-3.1.4.3: Product: RP2 Boot
    [492023.002484] usb 1-3.1.4.3: Manufacturer: Raspberry Pi
    [492023.002494] usb 1-3.1.4.3: SerialNumber: E0C9125B0D9B

    picotool erase --all --bus 1 --address 89
    or
    wget https://github.com/dwelch67/raspberrypi-pico/blob/main/flash_nuke.uf2
    picotool load flash_nuke.uf2 --bus 1 --address 89

DUT rpi_pico: format crashed filesystem
----------------------------------------

.. code-block:: python

    import vfs, rp2
    vfs.VfsLfs2.mkfs(rp2.Flash(), progsize=256)

DUT pyboard: format crashed filesystem
----------------------------------------

See: https://docs.micropython.org/en/latest/reference/filesystem.html

.. code-block:: python

    import vfs, pyb, os
    vfs.umount('/flash')
    vfs.VfsLfs2.mkfs(pyb.Flash(start=0))
    vfs.mount(pyb.Flash(start=0), '/flash')
    os.chdir('/flash')


DUT NUCLEO_WB55: Remotely flash bluetooth stack
---------------------------------------------------

This will bring the NUCLEO_WB55 into programming mode.

.. code-block:: bash

    # Force discover all tentacles
    op query --poweron
    export TENTACLE=2f2c
    # Power off DUT
    op power --serials=$TENTACLE --off dut
    # Press boot button
    op exec-infra --serials=$TENTACLE 'set_relays([(1, True)])'
    # Power on DUT
    op power --serials=$TENTACLE --on dut
    # Release boot button
    op exec-infra --serials=$TENTACLE 'set_relays([(1, False)])'

Flash bluetooth stack

.. code-block:: bash

    wget https://micropython.org/resources/micropy_nucleowb55_fuwwsinstaller.dfu
    dfu-util -a 0 -D micropy_nucleowb55_fuwwsinstaller.dfu

Read bluetooth stack version

.. code-block:: bash

    # Before flashing
    >>> import stm
    >>> stm.rfcore_fw_version(0)
    (0, 5, 3, 0, 0)
    >>> stm.rfcore_fw_version(1)
    (0, 5, 1, 0, 0)

    # After flashing
    >>> stm.rfcore_fw_version(0)
    (1, 1, 0, 0, 0)
    >>> stm.rfcore_fw_version(1)
    (1, 10, 0, 0, 1)

DUT NUCLEO_WB55: format crashed filesystem
------------------------------------------

.. code-block:: python

    import vfs, pyb
    vfs.VfsFat.mkfs(pyb.Flash(start=0))


ARDUINO_NANO_33_BLE_SENSE: Recover broken bootloader
------------------------------------------------------------------

nrfjprog: Erase flash
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

    nrfjprog --family NRF52 --eraseall

nrfjprog: Flash initial bootloader
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

    nrfjprog --family NRF52 --program \
        ~/.arduino15/packages/arduino/hardware/mbed_nano/4.6.0/bootloaders/nano33ble/bootloader.hex \
        --verify

arduino: Flash correct bootloader and Soft device
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Now follow the instructions on `OpenMV <https://docs.arduino.cc/tutorials/nano-33-ble/getting-started-omv/#updating-the-bootloader>`_.
Install bootloader and soft device.

bossac: Flash micropython
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Download `bin` from https://micropython.org/download/ARDUINO_NANO_33_BLE_SENSE/

.. code-block:: bash

    bossac -e -w --offset=0x16000 --port=/dev/ttyACM0 -i -d -U -R ARDUINO_NANO_33_BLE_SENSE-20251209-v1.27.0.bin    


Now use `mpremote` to get the REPL.

DUT ESP32-S2-DevKitC vs ESP32-S3-DevKitC: Bootmode
------------------------------------------------------

I had problems to bring into boot mode - here I collect the behaviour.

Measured raise time on tentacle v8 (SLEW_RATE_SOLDER_BRIDGE removed): 7ms

Important: If you measure a rise time of 75ms the the SLEW_RATE_SOLDER_BRIDGE is probably NOT removed. As a consequence the ESP32 is in 'hanging' state where it does NOT respond at all anymore. Only 'RESET' or power cycle with a short raise time will recover it.

Erase Flash: `esptool.py --port /dev/ttyACM0 --baud 460800 erase-flash`

 * Sequence: Power on

    * ESP32-S2-DevKitC: Does NOT appear!
    * ESP32-S3-DevKitC: 303a,1001 disconnect/connect every 2 s

 * Sequence: BOOT pressed, Power on, BOOT Release

    * ESP32-S2-DevKitC: 303a,1002 appear after Power on
    * ESP32-S3-DevKitC: 303a,1001 appear after Power on (NO disconnect/connect every 2 s)

Conclusion: This is the boot sequence which is implemented in `src/octoprobe/util_mcu_esp.py`!