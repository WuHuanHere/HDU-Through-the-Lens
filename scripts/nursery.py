"""Use separate random streams for siting, scale/variety and architecture.
A newly paved entrance can change nearby minimum-distance decisions but
should not move all of the trees on subsequent streets. No real inventory.
"""

from random import Random

from botany import Garden


def ground_seed(kind, x, y):
    return Random(f"{kind}/{round(x * 100)}/{round(y * 100)}")


def crown_limit(x, y):
    # The service lane by the garage is lower than the monitor above the reading room.
    # Estimate range from 0203/14, 159 and 449. No identification of tree species.
    if -101.5 < x < -54.4 and 535.4 < y < 584.3:
        return 9.85 if x < -76 else 8.36
    # The curved wing is partly screened but the high windows in 0203 remain visible.
    # The rule is enabled by Nursery.put only from revision 35 onwards.
    if 74 < x < 100 and 539.03 < y < 576:
        return 7.364 if x < 86 else 6.911
    # The south side, as seen from across Xuelin. Trees reach about the second level.
    if 92.25 < x < 159 and 633 < y < 653.3:
        return 8.176
    if -203 < x < -138 and 632.74 < y < 653:
        return 8.942
    return None


class Nursery(Garden):
    def put(self, x, y, scale=1, willow=False, source="inferred"):
        stream = self.r
        rng = ground_seed("campus", x, y)
        self.r = rng
        try:
            cap = crown_limit(x, y)
            if self.kit.info.get("edition", 0) < 35 and 74 < x < 100 and 539.03 < y < 576:
                cap = None
            if cap and source == "inferred":
                scale = min(scale, cap * 0.093 * rng.uniform(0.91, 1.037))
            n = len(self.points)
            super().put(x, y, scale, willow, source)
            if cap and len(self.points) > n and source == "inferred":
                row = self.kit.info["instances"][-1]
                row[3][2] = min(row[3][2], cap * 0.099)
                row[-1]["crown_basis"] = "0203 / group stature estimate"
        finally:
            self.r = stream

    def bush(self, x, y, size=1, name="Laurel", z=0.01):
        stream = self.r
        self.r = ground_seed("border", x, y)
        try:
            super().bush(x, y, size, name, z)
        finally:
            self.r = stream
