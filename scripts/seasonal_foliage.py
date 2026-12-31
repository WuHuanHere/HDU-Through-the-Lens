"""Seasonal canopy calibration for the Xiasha campus.

The private reference photographs were taken on 2026-12-31 in winter. They
are useful for trunks, paving, courtyards and sight lines, while their sparse
crowns are not the intended spring/summer appearance of the film. This module
keeps that distinction explicit and provides deterministic, renderer-neutral
values for the shared shader installer.

The multipliers are art-direction controls constrained by the photographs,
not a botanical survey. Geometry stays shared between all cameras and seasons.
Winter openness is applied as a sparse leaf mask, so dormant branches show
through without creating a second camera-specific tree set.
"""

from __future__ import annotations

from typing import Final


PHOTO_RECORD: Final = "scratch/repository-sync/checks/nine12-library-reference-20261231.json"
PHOTO_DATE: Final = "2026-12-31"

# The winter photographs are a reference for structure and sight lines, not a
# direct measurement of the film's planting density. Keep the two values
# explicit so a later rebuild cannot silently turn a dormant reference into a
# barren campus. The film value still sits below autumn and preserves a visible
# seasonal change while retaining Hangzhou's planted evergreen/understorey read.
WINTER_REFERENCE_COVERAGE: Final = 0.62
WINTER_FILM_COVERAGE: Final = 0.78

# Relative crown/understorey coverage used by the seasonal study. Values above
# one deliberately leave room for the denser spring/summer read requested for
# the film. They do not alter surveyed building or planting coordinates.
GROWTH_COVERAGE: Final = {
    "spring": 1.08,
    "summer": 1.18,
    "autumn": 0.92,
    "winter": WINTER_FILM_COVERAGE,
}

# At full dormancy this fraction of the existing leaf facets is allowed to
# disappear through a stable object/position noise mask. Twigs and trunks stay
# intact. The value is intentionally restrained because the source photos are
# winter references while the finished campus should still read as planted.
MAX_WINTER_OPENNESS: Final = 0.18
AUTUMN_OPENNESS_WEIGHT: Final = 0.42
SHED_OPENNESS_WEIGHT: Final = 0.86
DORMANCY_NORMALIZER: Final = 1.0 / max(AUTUMN_OPENNESS_WEIGHT, SHED_OPENNESS_WEIGHT)
EVERGREEN_MATERIALS: Final = frozenset({"pine", "olive", "glossBud", "glossDark", "glossLeaf", "glossMid"})


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(value)))


def dormant_amount(autumn: float, shed: float) -> float:
    """Return the shared dormancy signal used by the Blender node graph."""

    return clamp(
        max(clamp(autumn) * AUTUMN_OPENNESS_WEIGHT, clamp(shed) * SHED_OPENNESS_WEIGHT)
        * DORMANCY_NORMALIZER
    )


def openness(autumn: float, shed: float) -> float:
    """Fraction of leaves that may be hidden for dormant-season readability."""

    return MAX_WINTER_OPENNESS * dormant_amount(autumn, shed)


def is_evergreen(material_name: str) -> bool:
    """Keep known evergreen prototypes full through the winter bar."""

    name = str(material_name)
    return name in EVERGREEN_MATERIALS or any(name.endswith(" · " + key) for key in EVERGREEN_MATERIALS)


def coverage(t: float) -> float:
    """Interpolate the intended crown coverage over the four seasonal bars.

    ``t`` follows :mod:`phenology`: 0 spring, 1 summer, 2 autumn and 3 winter.
    The function is used by pure-Python checks and documentation. Blender
    receives the equivalent continuous control through the existing calendar.
    """

    t = max(0.0, min(3.0, float(t)))
    if t <= 1.0:
        a, b, u = GROWTH_COVERAGE["spring"], GROWTH_COVERAGE["summer"], t
    elif t <= 2.0:
        a, b, u = GROWTH_COVERAGE["summer"], GROWTH_COVERAGE["autumn"], t - 1.0
    else:
        a, b, u = GROWTH_COVERAGE["autumn"], GROWTH_COVERAGE["winter"], t - 2.0
    # Smoothstep avoids a visible density jump at a seasonal cut.
    u = u * u * (3.0 - 2.0 * u)
    return a + (b - a) * u


def record() -> dict:
    """Serializable provenance payload stored in rebuilt scene metadata."""

    return {
        "reference": PHOTO_RECORD,
        "photo_date": PHOTO_DATE,
        "winter_reference_coverage": WINTER_REFERENCE_COVERAGE,
        "winter_film_coverage": WINTER_FILM_COVERAGE,
        "winter_is_reference_for": ["trunks", "paving", "courtyard_edges", "water_edges", "sight_lines"],
        "winter_is_not_density_reference_for": ["film_winter", "spring", "summer"],
        "growth_coverage": dict(GROWTH_COVERAGE),
        "max_winter_openness": MAX_WINTER_OPENNESS,
        "method": "shared leaf material mask; no camera-specific geometry",
    }
