"""
Exactly the same as 'xfailed_master_42.json'.
"""

from testbed_micropython.report_test.util_xfailed_function import XFailedTest


def xfailed(test: XFailedTest) -> bool:
    """
    Return True if 'test' is expected to fail.
    """
    if test.testgroup == "RUN-MULTITESTS_MULTINET":
        if test.board_variant == "ESP32_C6_DEVKIT":
            return test.name == "multi_net/udp_data.py"

    if test.testgroup == "RUN-TESTS_EXTMOD_HARDWARE":
        if test.board_variant == "ESP32_C3_DEVKIT":
            return test.name in (
                "extmod_hardware/machine_pwm.py",
                "extmod_hardware/machine_uart_irq_break.py",
            )

    if test.testgroup == "RUN-TESTS_STANDARD":
        if test.board_variant == "ARDUINO_NANO_33":
            return test.name in (
                "extmod/machine1.py",
                "extmod/machine_mem_backup_slice.py",
            )

    return False
