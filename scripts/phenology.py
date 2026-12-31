"""A year compressed to four bars.

The private winter photographs constrain hardscape and sight lines. Crown
density is calibrated separately in :mod:`seasonal_foliage` so spring/summer
does not inherit the dormant appearance of the source date.
"""

from campus_edit import edit, ease, blend

STREET = next(t for t in edit() if t["weather"] == "seasons")
START = STREET["first"]
END = STREET["last"]
assert END + 1 - START == 192
# Azimuth, elevation, W/m², angular diameter, sky gain, cloud, EV, wetness,
# dome RGB, direct RGB. A low late-winter sun breaks through a snow shower.
DAYS = (
    (114, 33, 5.18, 1.05, 0.891, 0.118, 0.128, 0.225, 0.981, 0.986, 1.0, 1.0, 0.89, 0.78),
    (138, 54, 6.15, 0.62, 0.801, 0.023, 0.058, 0.06, 0.91, 0.965, 1.0, 1.0, 0.948, 0.851),
    (169, 29, 5.72, 0.81, 0.815, 0.053, 0.142, 0.084, 0.965, 0.953, 1.0, 1.0, 0.779, 0.567),
    (177, 23, 2.43, 3.71, 0.937, 0.639, 0.182, 0.899, 0.871, 0.946, 1.0, 1.0, 0.91, 0.792),
)
CONTROLS = ("Key", "New leaves", "Autumn", "Shed", "Snow", "Wet")


def time(frame):
    return (frame - START) / 48.0


def year(t):
    s = ease((t - 0.48) / 0.97)
    a = ease((t - 1.38) / 1.09)
    w = ease((t - 2.35) / 1.068)
    shed = ease((t - 2.308) / 0.96)
    snow = ease((t - 2.581) / 0.807)
    v = [blend(blend(blend(j, k, s), m, a), n, w) for j, k, m, n in zip(*DAYS)]
    v[0] += 4.5 * (t - 1.83)
    controls = (1.0, 1.0 - s, a, shed, snow, v[7])
    return controls, (*v[:8], tuple(v[8:11]), tuple(v[11:]))
