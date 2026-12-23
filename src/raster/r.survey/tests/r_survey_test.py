# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for the removal of temporary maps by r.survey."""

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.experimental import TemporaryMapsetSession
from grass.tools import Tools


def listed(env):
    return sorted(
        gs.read_command("g.list", type="raster,vector", mapset=".", env=env).split()
    )


def test_refused_run_keeps_user_maps(user_data):
    """Maps that make the module stop are not removed by it."""
    before = listed(user_data.env)
    with pytest.raises(CalledModuleError):
        gs.run_command(
            "r.survey",
            points="observers@PERMANENT",
            dem="dem@PERMANENT",
            output="survey",
            maxdist=50,
            obs_heigh=1.75,
            viewangle_threshold=90,
            env=user_data.env,
        )
    assert listed(user_data.env) == before


def test_finished_run_keeps_user_data(projected_session):
    """User maps and the raster mask are kept after a finished run.

    The vector starts with "xxtemp" as the temporary maps, and the raster has the
    same name as the vector with the trees.
    """
    with TemporaryMapsetSession(env=projected_session.env) as session:
        with Tools(session=session) as tools:
            tools.g_region(raster="dem@PERMANENT")
            tools.r_mapcalc(expression="flat = 100")
            tools.v_random(output="xxtemp_wells", npoints=2, seed=3)
            tools.v_random(output="trees", npoints=2, seed=4, column="height", zmax=5)
            tools.r_mapcalc(expression="trees = 3")
            tools.r_mapcalc(expression="MASK = 7")
            tools.r_survey(
                points="observers@PERMANENT",
                dem="flat",
                treesmap="trees",
                treesheigh="height",
                treesheighdeviation="height",
                output="survey",
                maxdist=50,
                obs_heigh=1.75,
                viewangle_threshold=90,
            )
        # the mapset is listed for names used by both a raster and a vector
        maps = [name.split("@")[0] for name in listed(session.env)]
        assert gs.raster_info("trees", env=session.env)["max"] == 3
        assert gs.raster_info("MASK", env=session.env)["max"] == 7
    assert "survey_maxViewAngle" in maps
    assert [name for name in maps if not name.startswith("survey_")] == [
        "MASK",
        "flat",
        "trees",
        "trees",
        "xxtemp_wells",
    ]


def test_failed_run_restores_mask(projected_session):
    """The raster mask is restored when a run fails on a misspelled points map."""
    with TemporaryMapsetSession(env=projected_session.env) as session:
        with Tools(session=session) as tools:
            tools.g_region(raster="dem@PERMANENT")
            tools.r_mapcalc(expression="MASK = 7")
            with pytest.raises(CalledModuleError):
                tools.r_survey(
                    points="obsrevers",
                    dem="dem@PERMANENT",
                    output="survey",
                    maxdist=50,
                    obs_heigh=1.75,
                    viewangle_threshold=90,
                )
        assert listed(session.env) == ["MASK"]
        assert gs.raster_info("MASK", env=session.env)["max"] == 7


def test_refused_run_keeps_vector_named_as_temporary(projected_session):
    """A user vector named exactly as the temporary one stops the module."""
    with TemporaryMapsetSession(env=projected_session.env) as session:
        with Tools(session=session) as tools:
            tools.v_random(output="xxtemppnt3d", npoints=2, seed=3)
            with pytest.raises(CalledModuleError):
                tools.r_survey(
                    points="observers@PERMANENT",
                    dem="dem@PERMANENT",
                    output="survey",
                    maxdist=50,
                    obs_heigh=1.75,
                    viewangle_threshold=90,
                )
        assert listed(session.env) == ["xxtemppnt3d"]
