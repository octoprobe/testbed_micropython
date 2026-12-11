"""
Logging for the MCP server.

Derived from 'octoprobe.scripts.commissioning.init_logging()'.

Difference: The MCP stdio transport uses stdout for JSON-RPC messages.
Anything else written to stdout corrupts the protocol.
Therefore all logging goes to stderr.
"""

from __future__ import annotations

import contextlib
import logging.config
import pathlib
import typing

from . import util_mcp_constants


class Global:
    filename_log: pathlib.Path | None = None


_GLOBAL = Global()


def get_filename_log() -> pathlib.Path:
    assert _GLOBAL.filename_log is not None
    return _GLOBAL.filename_log


@contextlib.contextmanager
def mcp_log_folder(log_folder: pathlib.Path) -> typing.Iterator[None]:
    """
    While in this context, the logging is ALSO written to 'log_folder/mpmcp_log.txt'
    and 'get_filename_log()' returns this file.
    """
    log_folder.mkdir(parents=True, exist_ok=True)
    filename_log = log_folder / util_mcp_constants.FILENAME_MPMCP_LOG
    filename_log_before = _GLOBAL.filename_log
    if filename_log_before is not None and filename_log_before.resolve() == (
        filename_log.resolve()
    ):
        # Already logging to this file
        yield
        return

    handler = logging.FileHandler(filename_log)
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter("%(levelname)-8s - %(message)s"))
    logger_root = logging.getLogger()
    logger_root.addHandler(handler)
    _GLOBAL.filename_log = filename_log
    try:
        yield
    finally:
        _GLOBAL.filename_log = filename_log_before
        logger_root.removeHandler(handler)
        handler.close()


def mcp_init_logging(directory_logs: pathlib.Path) -> None:
    directory_logs.mkdir(parents=True, exist_ok=True)
    filename_log = directory_logs / util_mcp_constants.FILENAME_MPMCP_LOG
    filename_log.unlink(missing_ok=True)

    _GLOBAL.filename_log = filename_log

    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "simple": {
                "format": "%(levelname)-8s - %(message)s",
            },
        },
        "handlers": {
            "stderr": {
                "class": "logging.StreamHandler",
                "level": "DEBUG",
                "formatter": "simple",
                "stream": "ext://sys.stderr",
            },
            "filename_log": {
                "class": "logging.FileHandler",
                "level": "INFO",
                "formatter": "simple",
                "filename": str(filename_log),
            },
        },
        "root": {
            "level": "INFO",
            "handlers": ["stderr", "filename_log"],
        },
    }
    logging.config.dictConfig(logging_config)
