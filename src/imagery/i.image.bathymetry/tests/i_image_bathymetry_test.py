# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for the removal of temporary maps by i.image.bathymetry."""

import subprocess

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools


def listed(env):
    return sorted(
        gs.read_command(
            "g.list", type="raster,vector,region,group", mapset=".", env=env
        ).split()
    )


def test_interface_description_keeps_user_data(user_data):
    """Printing the interface (as the GUI dialog does) removes nothing."""
    before = listed(user_data.env)
    subprocess.run(
        ["i.image.bathymetry", "--interface-description"],
        env=user_data.env,
        capture_output=True,
        check=True,
    )
    assert listed(user_data.env) == before


def test_failed_run_keeps_user_data(user_data):
    """A run failing on a misspelled column removes no user data."""
    before = listed(user_data.env)
    with pytest.raises(CalledModuleError):
        gs.run_command(
            "i.image.bathymetry",
            green_band="band@PERMANENT",
            red_band="band@PERMANENT",
            nir_band="band@PERMANENT",
            band_for_correction="band@PERMANENT",
            calibration_points="tmp_points",
            calibration_column="depht",
            depth_estimate="depth",
            env=user_data.env,
        )
    assert listed(user_data.env) == before


@pytest.mark.parametrize(
    "column",
    [
        pytest.param("depht", id="before the module sets its mask"),
        pytest.param("depth", id="after the module sets its mask"),
    ],
)
def test_failed_run_keeps_mask_and_maps_named_as_temporary(user_data, column):
    """A failed run keeps the mask and maps with the former temporary names.

    The bands are identical, so there is no water and the run with the existing
    column fails when looking for the minimum value under the mask.
    """
    tools = Tools(env=user_data.env)
    tools.r_mapcalc(expression="tmp_water = 1")
    tools.v_random(output="tmp_hull", npoints=3, seed=1)
    tools.r_mapcalc(expression="MASK = 7")
    before = listed(user_data.env)
    with pytest.raises(CalledModuleError):
        gs.run_command(
            "i.image.bathymetry",
            green_band="band@PERMANENT",
            red_band="band@PERMANENT",
            nir_band="band@PERMANENT",
            band_for_correction="band@PERMANENT",
            calibration_points="tmp_points",
            calibration_column=column,
            depth_estimate="depth",
            env=user_data.env,
        )
    assert listed(user_data.env) == before
    assert gs.raster_info("MASK", env=user_data.env)["max"] == 7
