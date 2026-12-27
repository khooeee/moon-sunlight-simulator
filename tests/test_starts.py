import numpy as np

from moonlight.page import LIMIT, b64, pack_horizons
from moonlight.starts import DAYS, dark_ground, top_spots


def test_top_spots_are_the_best_and_not_neighbours():
    score = np.zeros(100)
    score[[0, 1, 9, 55]] = [5, 4.9, 3, 4]  # cell 1 sits right beside cell 0
    assert top_spots(score, 10, 1.0, count=5, apart_km=3.0) == [0, 55, 9]


def test_scores_count_only_the_dark_ground_a_rover_can_reach():
    size, n_az, hours = 6, 8, DAYS * 24 + 2  # just long enough for one departure
    lit, slopes = np.ones(size**2, np.uint8), np.zeros(size**2, np.uint8)
    lit[[14, 0]] = 0
    slopes[[1, 6, 7]] = 255  # too steep, so the dark corner cell 0 is cut off
    rover = {"nAz": n_az, "horizons": pack_horizons(np.full((size**2, n_az), -LIMIT)), "lit": b64(lit), "slopes": b64(slopes)}
    suns = np.tile([1.5e8, 0, 0], (hours, 1)).astype("<f4")  # always on the horizon, with nothing in the way
    ground = dark_ground(size, 0.25, rover, b64(suns), hours)
    expected = np.where((lit == 0) | (slopes > 0), 0, 0.25**2)  # everyone else reaches cell 14 only
    assert np.array_equal(ground, [expected])
