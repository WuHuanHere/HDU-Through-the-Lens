"""East/north metres on WGS84, local azimuthal equidistant projection."""

import json

from pyproj import CRS, Transformer
from shapely.geometry import shape
from shapely.ops import transform

origin = 120.33870, 30.31255
local = CRS.from_proj4(
    f"+proj=aeqd +lat_0={origin[1]} +lon_0={origin[0]} +datum=WGS84 +units=m +no_defs"
)


def projection(crs):
    if str(crs).strip().upper() in {"GCJ-02", "BD-09", "GCJ02", "BD09"}:
        raise ValueError("No approved datum operation. Quarantine this layer.")
    source = CRS.from_user_input(crs)
    if source.geodetic_crs and source.geodetic_crs.to_epsg() == 4490:
        raise ValueError("CGCS2000 layer needs a verified datum operation for this project")
    return Transformer.from_crs(source, local, always_xy=True, allow_ballpark=False)


project = projection(4326).transform
if __name__ == "__main__":
    for f in json.load(open("data/raw/overture-building.geojson"))["features"]:
        p = f["properties"]
        q = transform(project, shape(f["geometry"]))
        x, y = q.centroid.coords[0]
        if -440 < x < 480 and -15 < y < 940 and q.area > 150:
            name = (p["names"] or {}).get("primary", "-")
            print(
                name,
                (p["sources"][0]["record_id"] or "other")[:11],
                "%d %d %d" % (x, y, q.area),
                *(round(c) for c in q.bounds),
            )
