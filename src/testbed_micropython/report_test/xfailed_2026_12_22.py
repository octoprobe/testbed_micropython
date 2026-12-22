"""
The tests which are expected to fail, state 2026-12-22.
"""

from testbed_micropython.constants import TAG_TIER
from testbed_micropython.report_test.util_xfailed_function import XFailedTest


def xfailed(test: XFailedTest) -> bool:
    """
    Return True if 'test' is expected to fail.
    """
    spec = test.tentacle_spec
    if spec is not None and spec.get_tag(TAG_TIER) != "1":
        return True

    if test.board_variant.endswith("-ZEPHYR"):
        return True

    if test.testgroup == "RUN-MPREMOTE_TESTS":
        if test.board_variant == "LOLIN_D1_MINI":
            if test.name in (
                "test_filesystem.sh",
                "test_unicode.sh",
            ):
                return True

    if test.testgroup == "RUN-MULTITESTS_MULTIBLUETOOTH":
        if test.board_variant in (
            "ESP32_S2_DEVKIT",
            "NUCLEO_WB55",
        ):
            if test.name in (
                "multi_bluetooth/ble_characteristic.py",
                "multi_bluetooth/ble_descriptor.py",
                "multi_bluetooth/ble_gap_advertise.py",
                "multi_bluetooth/ble_gap_pair.py",
                "multi_bluetooth/ble_gap_pair_bond.py",
                "multi_bluetooth/ble_gatt_data_transfer.py",
                "multi_bluetooth/ble_gattc_discover_services.py",
                "multi_bluetooth/ble_irq_calls.py",
                "multi_bluetooth/ble_l2cap.py",
                "multi_bluetooth/ble_mtu.py",
                "multi_bluetooth/perf_l2cap.py",
            ):
                return True
        if test.board_variant in (
            "ESP32_C2_DEVKIT",
            "ESP32_C3_DEVKIT2",
            "ESP32_C5_DEVKIT",
            "ESP32_C6_DEVKIT",
            "ESP32_DEVKIT",
            "ESP32_H2_DEVKIT",
            "ESP32_S2_DEVKIT",
            "ESP32_S3_DEVKIT",
            "NUCLEO_WB55",
        ):
            if test.name in (
                "multi_bluetooth/ble_gap_connect.py",
                "multi_bluetooth/ble_gap_device_name.py",
            ):
                return True
        if test.board_variant in (
            "ESP32_C2_DEVKIT",
            "ESP32_C3_DEVKIT2",
            "ESP32_C5_DEVKIT",
            "ESP32_C6_DEVKIT",
            "ESP32_DEVKIT",
            "ESP32_H2_DEVKIT",
            "ESP32_S2_DEVKIT",
            "ESP32_S3_DEVKIT",
            "NUCLEO_WB55",
            "RPI_PICO2_W",
            "RPI_PICO_W",
        ):
            if test.name in (
                "multi_bluetooth/ble_mtu_peripheral.py",
                "multi_bluetooth/perf_gatt_char_write.py",
            ):
                return True
        if test.board_variant in (
            "ESP32_S2_DEVKIT",
            "ESP32_S3_DEVKIT",
            "NUCLEO_WB55",
        ):
            if test.name in (
                "multi_bluetooth/ble_subscribe.py",
                "multi_bluetooth/perf_gatt_notify.py",
            ):
                return True
        if test.board_variant in (
            "ESP32_C2_DEVKIT",
            "ESP32_C3_DEVKIT2",
            "ESP32_C6_DEVKIT",
            "ESP32_DEVKIT",
            "ESP32_H2_DEVKIT",
            "ESP32_S2_DEVKIT",
            "ESP32_S3_DEVKIT",
            "NUCLEO_WB55",
            "RPI_PICO_W",
        ):
            if test.name == "multi_bluetooth/stress_log_filesystem.py":
                return True

    if test.testgroup == "RUN-MULTITESTS_MULTINET":
        if test.board_variant == "LOLIN_D1_MINI":
            if test.name in (
                "multi_net/tcp_recv_unread_data.py",
                "multi_net/tcp_sendall.py",
            ):
                return True

    if test.testgroup == "RUN-PERFBENCH":
        if test.board_variant == "LOLIN_D1_MINI":
            if test.name in (
                "perf_bench/bm_nqueens.py",
                "perf_bench/bm_pidigits.py",
                "perf_bench/bm_wordcount.py",
                "perf_bench/core_import_mpy_multi.py",
                "perf_bench/core_import_mpy_single.py",
                "perf_bench/core_locals.py",
                "perf_bench/core_qstr.py",
                "perf_bench/core_str.py",
                "perf_bench/core_yield_from.py",
                "perf_bench/misc_aes.py",
                "perf_bench/misc_pystone.py",
                "perf_bench/viper_call0.py",
                "perf_bench/viper_call1a.py",
                "perf_bench/viper_call1b.py",
                "perf_bench/viper_call1c.py",
                "perf_bench/viper_call2a.py",
                "perf_bench/viper_call2b.py",
            ):
                return True

    if test.testgroup == "RUN-TESTS_EXTMOD_HARDWARE":
        if test.board_variant in (
            "ADA_ITSYBITSY_M0",
            "LOLIN_D1_MINI",
        ):
            if test.name == "extmod_hardware/machine_pin_open_drain.py":
                return True
        if test.board_variant == "LOLIN_D1_MINI":
            if test.name == "extmod_hardware/machine_pwm.py":
                return True

    if test.testgroup == "RUN-TESTS_EXTMOD_HARDWARE_NATIVE":
        if test.board_variant == "ADA_ITSYBITSY_M0":
            if test.name == "extmod_hardware/machine_pin_open_drain.py":
                return True

    if test.testgroup == "RUN-TESTS_NET_HOSTED":
        if test.board_variant == "ESP32_C2_DEVKIT":
            if test.name in (
                "net_hosted/connect_nonblock.py",
                "net_hosted/connect_nonblock_xfer.py",
                "net_hosted/connect_poll.py",
                "net_hosted/connect_timeout.py",
                "net_hosted/ssl_getpeercert.py",
                "net_hosted/ssl_verify_callback.py",
            ):
                return True

    if test.testgroup == "RUN-TESTS_NET_INET":
        if test.board_variant == "ESP32_C2_DEVKIT":
            if test.name in (
                "net_inet/asyncio_cancel_stream.py",
                "net_inet/asyncio_open_connection.py",
                "net_inet/asyncio_tcp_read_headers.py",
                "net_inet/asyncio_tls_open_connection_readline.py",
                "net_inet/getaddrinfo.py",
                "net_inet/resolve_on_connect.py",
                "net_inet/ssl_cert.py",
                "net_inet/ssl_errors.py",
                "net_inet/test_sslcontext_client.py",
                "net_inet/test_tls_nonblock.py",
                "net_inet/test_tls_sites.py",
                "net_inet/test_tls_sites_simple.py",
                "net_inet/tls_cert_pem.py",
                "net_inet/tls_num_errors.py",
                "net_inet/tls_text_errors.py",
            ):
                return True

    if test.testgroup == "RUN-TESTS_STANDARD_NATIVE":
        if test.board_variant == "PYBV11":
            if test.name in (
                "basics/array1.py",
                "basics/array_add.py",
                "basics/array_construct.py",
                "basics/array_construct2.py",
                "basics/array_construct_endian.py",
            ):
                return True

    if test.testgroup == "RUN-TESTS_STANDARD_VIA_MPY":
        if test.board_variant == "LOLIN_D1_MINI":
            if test.name in (
                "basics/bytes_escape_unicode.py",
                "basics/bytes_find.py",
                "basics/bytes_format_modulo.py",
                "basics/bytes_gen.py",
                "extmod/vfs_fat_fileio2.py",
                "extmod/vfs_fat_ramdisk.py",
            ):
                return True
        if test.board_variant in (
            "PYBV11-DP_THREAD",
            "PYBV11-THREAD",
        ):
            if test.name == "thread/stress_create.py":
                return True

    return False
