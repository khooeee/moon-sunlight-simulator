"""Checks against cases with a known exact answer. No downloaded data needed."""
import numpy as np
import pytest

from moonlight.geometry import local_axes, to_latlon, to_map
from moonlight.horizon import horizon
from moonlight.illumination import sun_fraction
from moonlight.storage import longest_dark, storage_hours
from moonlight.terrain import R_MOON, Grid


def flat(size=1000, step=100.0):
    return Grid(np.zeros((size, size), np.float32), -size * step / 2, size * step / 2, step)


def test_map_round_trip():
    assert to_latlon(*to_map(-88.5, 213.0)) == pytest.approx((-88.5, 213.0))


def test_longitude_zero_points_up_the_map():
    x, y = to_map(-89, 0)
    assert abs(x) < 1e-6 and y > 0
    assert local_axes(x, y)[0][0] > 0


def test_smooth_moon_horizon_dips_with_height():
    h = horizon(5000, -7000, 100.0, [(flat(), 40_000)], n_az=72)
    assert np.allclose(h, -np.arccos(R_MOON / (R_MOON + 100)), atol=2e-5)


def test_peak_shows_up_in_the_right_direction():
    g = flat()
    x, y = 5000.0, -7000.0
    up, north, east = local_axes(x, y)
    theta = 20_000 / R_MOON
    p = np.cos(theta) * up + np.sin(theta) * east  # 20 km due east
    px, py = 2 * R_MOON * p[1] / (1 - p[2]), 2 * R_MOON * p[0] / (1 - p[2])
    r, c = int((g.top - py) / g.step), int((px - g.left) / g.step)
    g.z[r - 5 : r + 6, c - 5 : c + 6] = 3000
    h = horizon(x, y, 0.0, [(g, 40_000)], n_az=360)
    expected = np.arctan(((R_MOON + 3000) * np.cos(theta) - R_MOON) / ((R_MOON + 3000) * np.sin(theta)))
    assert abs(int(np.argmax(h)) - 90) <= 2
    assert h.max() == pytest.approx(expected, rel=0.04)


@pytest.mark.parametrize("el, expected", [(1.0, 1.0), (0.0, 0.5), (-1.0, 0.0)])
def test_sun_disk_on_flat_horizon(el, expected):
    r = np.radians(0.267)
    f = sun_fraction(np.zeros(1440), np.array([6.28]), np.array([el * r]), np.array([r]))
    assert f[0] == pytest.approx(expected, abs=1e-9)


def test_vertical_wall_hides_half_the_sun():
    r = np.radians(0.267)
    wall = np.where(np.arange(14400) < 7200, 1.0, -1.0)
    edge = 2 * np.pi * 7199.5 / 14400  # the wall ends halfway between two directions
    f = sun_fraction(wall, np.array([edge]), np.array([0.0]), np.array([r]), 101)
    assert f[0] == pytest.approx(0.5, abs=0.01)


def test_storage_covers_one_long_night():
    assert storage_hours(np.r_[np.ones(10), np.zeros(50), np.ones(300)], 1.0) == 50


def test_storage_adds_up_when_recharge_is_slow():
    f = np.r_[np.zeros(40), np.ones(20), np.zeros(40)]
    assert storage_hours(f, 4.0) == 75
    assert storage_hours(f, 0.25) == 40
    assert longest_dark(f) == (0, 40)
    assert longest_dark(np.array([1.0, 0, 1, 0, 0, 1])) == (3, 2)


def test_refuses_terrain_that_ends_too_soon():
    with pytest.raises(ValueError, match="short of"):
        horizon(45_000, 0, 0.0, [(flat(), 40_000), (flat(5000), 200_000)])


def test_coarsening_averages_blocks():
    g = Grid(np.arange(16, dtype=np.float32).reshape(4, 4), 0.0, 4.0, 1.0).coarsened(2)
    assert g.z.tolist() == [[2.5, 4.5], [10.5, 12.5]] and g.step == 2
