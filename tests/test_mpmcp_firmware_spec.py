"""
'mpmcp mediumlevel-flash' has to find the firmware
built by 'mpmcp highlevel-build-flash'.
"""

from __future__ import annotations

import pathlib
import types
import typing

import pytest
from octoprobe.util_micropython_boards import BoardVariant

from testbed_micropython import tentacle_specs, util_firmware_mpbuild
from testbed_micropython.mpmcp import util_mcp_tentacles

_BOARD = "SEEED_XIAO_NRF52"
_TENTACLE: typing.Any = types.SimpleNamespace(
    tentacle_spec=tentacle_specs.SEEED_XIAO_NRF52,
    label_short="6e36-SEEED_XIAO_NRF52",
)


@pytest.mark.parametrize(
    "variant,name", [("", "firmware.hex"), ("ZEPHYR", "zephyr.hex")]
)
def test_build_and_find_firmware_spec(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    variant: str,
    name: str,
) -> None:
    filename_built = tmp_path / name
    filename_built.write_text("dummy firmware")
    firmware = types.SimpleNamespace(
        board=types.SimpleNamespace(name=_BOARD),
        variant=None,
        filename=filename_built,
        micropython_full_version_text="dummy version",
    )
    for function in ("Database", "build_by_variant_normalized", "build_zephyr"):
        monkeypatch.setattr(
            util_firmware_mpbuild, function, lambda *args, **kwargs: firmware
        )

    log_folder = tmp_path / "log_folder"
    built = util_firmware_mpbuild.Builder(
        variant=BoardVariant(board=_BOARD, variant=variant),
        mpbuild_artifacts=log_folder / util_mcp_tentacles.LOG_FOLDER_MPBUILD,
    ).build(repo_micropython_firmware=tmp_path)
    assert built.filename.name == name
    assert [f.name for f in built.filename.parent.glob("*.spec")] == ["firmware.spec"]

    found = util_mcp_tentacles._find_firmware_spec(_TENTACLE, log_folder, variant)
    assert found.filename == built.filename
    assert found.text == built.text


def test_find_firmware_spec_missing(tmp_path: pathlib.Path) -> None:
    with pytest.raises(util_mcp_tentacles.McpUserError, match="No firmware found"):
        util_mcp_tentacles._find_firmware_spec(_TENTACLE, tmp_path, "ZEPHYR")
