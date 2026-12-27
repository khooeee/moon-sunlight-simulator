import numpy as np

from moonlight.page import LIMIT, b64, pack_horizons
from moonlight.starts import DAYS, dark_ground
from moonlight.top_spots import steady_spots, top_spots


def test_top_spots_are_the_best_and_not_neighbours():
    score = np.zeros(100)
    score[[0, 1, 9, 55]] = [5, 4.9, 3, 4]  # cell 1 sits right beside cell 0
    assert top_spots(score, 10, 1.0, count=5, apart_km=3.0) == [0, 55, 9]


def test_steady_spots_drop_a_place_that_only_shines_in_one_month():
    size, ground = 10, np.zeros((120, 100))
    ground[:, [0, 9, 44, 90, 99]] = [5, 4, 3, 2, 1]  # good on every date
    ground[:10, 5] = 72  # the best place on average, all of it from the first month
    assert top_spots(ground.mean(axis=0), size, 1.0)[0] == 5
    assert 5 not in steady_spots(ground, size, 1.0) and steady_spots(ground, size, 1.0)[0] == 0


def test_scores_count_only_sunlit_starts_and_dark_ground_in_reach():
    size, n_az, hours = 6, 8, DAYS * 24 + 2  # just long enough for one departure
    skyline, slopes = np.full((size**2, n_az), -LIMIT), np.zeros(size**2, np.uint8)
    dark, late = [14, 0], 28
    skyline[dark] = LIMIT  # the Sun never clears this
    skyline[late] = np.radians(0.5)  # in shadow at departure, in sunlight soon after
    slopes[[1, 6, 7]] = 255  # too steep, so the dark corner cell 0 is cut off
    height = np.where(np.arange(hours) < 5, 0, np.radians(1))  # how high the Sun stands
    suns = 1.5e8 * np.c_[np.cos(height), np.zeros(hours), -np.sin(height)].astype("<f4")
    lit = np.ones(size**2, np.uint8)
    lit[dark] = 0
    rover = {"nAz": n_az, "horizons": pack_horizons(skyline), "lit": b64(lit), "slopes": b64(slopes)}
    expected = np.where((lit == 0) | (slopes > 0), 0, 0.25**2)  # everyone else reaches cell 14 only
    expected[late] = 0
    assert np.array_equal(dark_ground(size, 0.25, rover, b64(suns.astype("<f4")), hours), [expected])
