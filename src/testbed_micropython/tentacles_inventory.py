from octoprobe.usb_tentacle.usb_constants import HwVersion
from octoprobe.util_baseclasses import TentaclesCollector

from . import tentacle_specs
from .constants import TESTBED_NAME

TENTACLES_INVENTORY = (
    TentaclesCollector(testbed_name=TESTBED_NAME)
    .add_testbed_instance(
        testbed_instance="ch_hans_1",
        tentacles=[
            # testbed showcase
            (
                "de6528b3cb58-8738",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.KIT_PSE84_AI,
            ),
            (
                # PICO_INFRA broken. Replaced by e46340474b4b-5a31
                "e46340474b4c-2731",
                HwVersion.V03,
                "v1.1",
                tentacle_specs.RPI_PICO2,
            ),
            (
                "de6528b3cb57-8738",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ALIF_ENSEMBLE_E7,
            ),
            (
                # PICO_INFRA broken. Replaced e46340474b4c-2731
                # "e46340474b4b-5a31",
                "de6528b3cb15-5334",
                HwVersion.V06,
                "v1.1",
                tentacle_specs.RPI_PICO2,
            ),
            ("e46340474b4e-1831", HwVersion.V03, "v1.1", tentacle_specs.RPI_PICO2),
            (
                "de6528b3cb15-6c34",
                HwVersion.V06,
                "v1.1",
                # tentacle_specs.RPI_PICO_W,  # Enable use for ZEPHYR tests. TODO: Revert
                tentacle_specs.RPI_PICO,
            ),
            (
                "de646cc20b92-5425",
                HwVersion.V03,
                "v1.1",
                tentacle_specs.RPI_PICO_W,
            ),  # v0.4
            # ("e46340474b17-4429",HwVersion.V03, "v1.0", tentacle_specs.PYBV11), This is for testbed_showcase
            ("e46414481338-3a21", HwVersion.V03, "v1.1", tentacle_specs.PYBV11),
            (
                # TRASHED!
                "de655035873b-7b21",
                HwVersion.V07,
                "v1.1",
                tentacle_specs.PYBV11,
            ),
            (
                "e46414481342-1c2c",
                HwVersion.V03,
                "v1.1",
                tentacle_specs.PYBV11,
            ),
            # testbed micropython
            ("e46340474b59-2d2d", HwVersion.V03, "v1.0", tentacle_specs.LOLIN_D1_MINI),
            ("de655035872f-7921", HwVersion.V07, "v1.0", tentacle_specs.LOLIN_D1_MINI),
            ("e4641448132c-5f2c", HwVersion.V03, "v1.1", tentacle_specs.RPI_PICO_W),
            ("e46414481355-552b", HwVersion.V03, "v1.1", tentacle_specs.RPI_PICO2_W),
            ("e46414481342-1830", HwVersion.V03, "v1.2", tentacle_specs.LOLIN_C3_MINI),
            (
                "e4641448133e-5d21",
                HwVersion.V03,
                "v1.2",
                tentacle_specs.ESP32_DEVKIT,
            ),
            (
                "de6528b3cb2c-5c37",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_H2_DEVKIT,
            ),
            (
                "e46414481336-202a",
                HwVersion.V03,
                "v1.0",
                tentacle_specs.ESP32_P4_WIFI6_WAVESHARE,
            ),
            (
                "de6528b3cb61-2a2b",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_C2_DEVKIT,
            ),
            (
                "e46414481346-0c30",
                HwVersion.V03,
                "v1.3",
                tentacle_specs.ESP32_C3_DEVKIT2,
            ),
            (
                "de655035875e-6621",
                HwVersion.V07,
                "v1.0",
                tentacle_specs.ESP32_C5_DEVKIT,
            ),
            (
                "de6528b3cb4c-2926",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_C6_DEVKIT,
            ),
            (
                "de6530655387-5629",
                HwVersion.V08,
                "v1.0",
                tentacle_specs.ESP32_S2_DEVKIT,
            ),
            (
                "e46414481354-472b",
                HwVersion.V03,
                "v1.3",
                tentacle_specs.ESP32_S3_DEVKIT,
            ),
            (
                "e46414481311-3c2a",
                HwVersion.V03,
                "v1.0",
                tentacle_specs.ARDUINO_NANO_33,
            ),
            (
                "e4641448132a-5f2a",
                HwVersion.V03,
                "v1.0",
                tentacle_specs.ADA_ITSYBITSY_M0,
            ),
            (
                "e46414481354-1133",
                HwVersion.V03,
                "v1.1",
                tentacle_specs.TEENSY40,
            ),
            # (
            #     # PICO_INFRA broken, replaced by de6528b3cb15-4434
            #     "e4641448130f-2f2c",
            #     HwVersion.V03,
            #     "v1.1",
            #     tentacle_specs.NUCLEO_WB55,
            # ),
            (
                "de6528b3cb4a-2b35",
                HwVersion.V06,
                "v1.2",
                tentacle_specs.NUCLEO_WB55,
            ),
            (
                # Replaced R1503 0R with 1K
                "de6528b3cb48-3038",
                HwVersion.V06,
                "v0.1",
                tentacle_specs.NRF52840_USB_DONGLE,
            ),
            (
                "de65c8308f17-6e36",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.SEEED_XIAO_NRF52,
                True,
            ),
        ],
    )
    .add_testbed_instance(
        testbed_instance="au_damien_1",
        tentacles=[
            (
                "de6528b3cb57-1938",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_C2_DEVKIT,
            ),
            (
                "de6528b3cb65-8f38",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.KIT_PSE84_AI,
            ),
            (
                # Is this really a C3 DEVKIT 1?
                "e46414481355-442b",
                HwVersion.V03,
                "v1.3",
                tentacle_specs.ESP32_C3_DEVKIT1,
            ),
            (
                "e4641448133b-4721",
                HwVersion.V03,
                "v1.0",
                tentacle_specs.ESP32_C5_DEVKIT,
            ),
            (
                "de6528b3cb38-5f33",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_C6_DEVKIT,
            ),
            (
                "de6528b3cb38-4c33",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_H2_DEVKIT,
            ),
            (
                "e46414481335-1c2a",
                HwVersion.V03,
                "v1.0",
                tentacle_specs.ESP32_P4_WIFI6_WAVESHARE,
            ),
            (
                "de653065534a-7629",
                HwVersion.V08,
                "v1.0",
                tentacle_specs.ESP32_S2_DEVKIT,
            ),
            (
                "e46414481348-1930",
                HwVersion.V03,
                "v1.3",
                tentacle_specs.ESP32_S3_DEVKIT,
            ),
            ("e46340474b60-452b", HwVersion.V03, "v1.0", tentacle_specs.LOLIN_D1_MINI),
            ("e46340474b19-2629", HwVersion.V03, "v1.1", tentacle_specs.LOLIN_C3_MINI),
            ("e46340474b58-3521", HwVersion.V03, "v1.1", tentacle_specs.LOLIN_C3_MINI),
            ("e46414481349-1521", HwVersion.V03, "v1.0", tentacle_specs.RPI_PICO),
            ("e4641448133e-3a21", HwVersion.V03, "v1.0", tentacle_specs.RPI_PICO_W),
            ("e46340474b14-1c29", HwVersion.V03, "v1.0", tentacle_specs.RPI_PICO2),
            ("e46414481318-3d2c", HwVersion.V03, "v1.0", tentacle_specs.RPI_PICO2_W),
            ("e46414481310-2d2a", HwVersion.V03, "v1.1", tentacle_specs.ESP32_DEVKIT),
            (
                # replaces e4641448130f-2f2c
                "de6528b3cb15-4434",
                HwVersion.V06,
                "v1.1",
                tentacle_specs.NUCLEO_WB55,
            ),
            (
                "e46414481337-1c2a",
                HwVersion.V03,
                "v1.0",
                tentacle_specs.ARDUINO_NANO_33,
            ),
            (
                "e46414481312-292a",
                HwVersion.V03,
                "v1.0",
                tentacle_specs.ADA_ITSYBITSY_M0,
            ),
            ("e46414481336-3e2a", HwVersion.V03, "v1.0", tentacle_specs.TEENSY40),
            ("e4641448130f-272c", HwVersion.V03, "v1.1", tentacle_specs.NUCLEO_WB55),
            ("e4641448132c-612a", HwVersion.V03, "v0.0", tentacle_specs.AA_UNASSEMBLED),
            ("e46414481317-5325", HwVersion.V03, "v0.0", tentacle_specs.AA_UNASSEMBLED),
            ("e46414481339-4321", HwVersion.V03, "v0.0", tentacle_specs.AA_UNASSEMBLED),
        ],
    )
    # .set_testbed_name(testbed_name="testbed_showcase")
    # .add_testbed_instance(
    #     testbed_instance="au_damien_1",
    #     tentacles=[
    #         ("e46340474b14-1c29", HwVersion.V03, "v1.1", tentacle_specs.MCU_RPI_PICO2),
    #         ("e46340474b12-1931", HwVersion.V03, "v1.0", tentacle_specs.DAQ_SALEAE),
    #         (
    #             "e46340474b56-3b21",
    #             HwVersion.V03,
    #             "v1.0",
    #             tentacle_specs.DEVICE_POTPOURRY,
    #         ),
    #         ("1521", HwVersion.V03, "v0.0", tentacle_specs.AA_UNASSEMBLED),
    #         ("4222", HwVersion.V03, "v0.0", tentacle_specs.AA_UNASSEMBLED),
    #         ("492f", HwVersion.V03, "v0.0", tentacle_specs.AA_UNASSEMBLED),
    #     ],
    # )
    .add_testbed_instance(
        testbed_instance="it_alessandro_1",
        tentacles=[
            (
                "de6528b3cb57-1638",
                HwVersion.V09,
                "v1.2",
                tentacle_specs.ESP32_DEVKIT,
            ),
            (
                "de655035875f-3421",
                HwVersion.V07,
                "v1.0",
                tentacle_specs.ESP32_C5_DEVKIT,
            ),
            (
                "de6528b3cb57-3e38",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_C2_DEVKIT,
            ),
            (
                # Is this really a C3 DEVKIT 1?
                "e4641448132c-352c",
                HwVersion.V03,
                "v1.1",
                tentacle_specs.ESP32_C3_DEVKIT1,
            ),
            (
                "de6528b3cb98-6536",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_C6_DEVKIT,
            ),
            (
                "de6528b3cb4a-1426",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_H2_DEVKIT,
            ),
            (
                "de6530655320-682f",
                HwVersion.V08,
                "v1.0",
                tentacle_specs.ESP32_S2_DEVKIT,
            ),
            ("e46414481340-1d36", HwVersion.V03, "v1.0", tentacle_specs.RPI_PICO2_W),
            ("e46414481310-422a", HwVersion.V03, "v1.0", tentacle_specs.AA_UNASSEMBLED),
            ("e46414481310-462c", HwVersion.V03, "v1.0", tentacle_specs.AA_UNASSEMBLED),
        ],
    )
    .add_testbed_instance(
        testbed_instance="nl_jan_1",
        tentacles=[
            (
                "de6528b3cb4a-8326",
                HwVersion.V09,
                "v1.2",
                tentacle_specs.ESP32_DEVKIT,
            ),
            (
                "de6528b3cb49-6038",
                HwVersion.V06,
                "v1.1",
                tentacle_specs.RPI_PICO_W,
            ),
            (
                "de6528b3cb60-122b",
                HwVersion.V09,
                "v1.0",
                tentacle_specs.ESP32_C2_DEVKIT,
            ),
            (
                "de6528b3cb15-5c34",
                HwVersion.V06,
                "v1.4",
                tentacle_specs.ESP32_C3_DEVKIT1,
            ),
        ],
    )
    .add_testbed_instance(
        testbed_instance="ch_greenliff_1",
        tentacles=[
            # ("e46340474b55-1722", HwVersion.V03, "v1.0", tentacle_specs.RPI_PICO),
        ],
    )
    .add_testbed_instance(
        testbed_instance="testbed_showcase",
        tentacles=[
            ("e46340474b17-4429", HwVersion.V03, "v1.0", tentacle_specs.AA_UNASSEMBLED),
            ("e46340474b4c-1331", HwVersion.V03, "v1.0", tentacle_specs.AA_UNASSEMBLED),
            ("e46340474b4c-3f31", HwVersion.V03, "v1.0", tentacle_specs.AA_UNASSEMBLED),
        ],
    )
    .add_testbed_instance(
        testbed_instance="testbed_heatguard",
        tentacles=[
            ("de6528b3cb68-3836", HwVersion.V06, "v1.0", tentacle_specs.AA_UNASSEMBLED),
        ],
    )
).inventory
