"""Pure-Python checks for the winter-reference canopy calibration."""

from seasonal_foliage import (
    GROWTH_COVERAGE,
    MAX_WINTER_OPENNESS,
    WINTER_FILM_COVERAGE,
    WINTER_REFERENCE_COVERAGE,
    coverage,
    dormant_amount,
    is_evergreen,
    openness,
)


def main():
    assert GROWTH_COVERAGE["summer"] > GROWTH_COVERAGE["spring"] > GROWTH_COVERAGE["autumn"] > GROWTH_COVERAGE["winter"]
    assert WINTER_FILM_COVERAGE == GROWTH_COVERAGE["winter"]
    assert WINTER_FILM_COVERAGE > WINTER_REFERENCE_COVERAGE
    assert coverage(0) == GROWTH_COVERAGE["spring"]
    assert coverage(1) == GROWTH_COVERAGE["summer"]
    assert coverage(2) == GROWTH_COVERAGE["autumn"]
    assert coverage(3) == GROWTH_COVERAGE["winter"]
    assert dormant_amount(0, 0) == 0
    assert dormant_amount(1, 1) <= 1
    assert openness(1, 1) == MAX_WINTER_OPENNESS
    assert openness(0, 0) == 0
    assert is_evergreen("pine") and is_evergreen("Wenyi · row · pine")
    assert not is_evergreen("leaf")
    assert all(coverage(i / 20) >= GROWTH_COVERAGE["winter"] for i in range(61))
    print("SEASONAL FOLIAGE OK", MAX_WINTER_OPENNESS, WINTER_REFERENCE_COVERAGE, WINTER_FILM_COVERAGE)


if __name__ == "__main__":
    main()
