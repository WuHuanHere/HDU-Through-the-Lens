// Vertical support and wall clearance for the library approach. One Embree
// scene contains the very same 57464 instances as the daylight viewer.
#include "roam_ambient.cpp"

extern "C" int hall_grid(Set *s, float x0, float y0, int resolution, int width,
                         int height, float *out) try {
  if (!s || !out || s->objects.empty() || width <= 0 || width > 4096 ||
      height <= 0 || height > 4096 || resolution <= 0 || resolution > 64 ||
      !(std::abs(x0) < 1.e5 && std::abs(y0) < 1.e5))
    return fail("invalid stair grid");
#pragma omp parallel for schedule(dynamic, 4) num_threads(s->threads)
  for (int j = 0; j < height; ++j) {
    for (int i = 0; i < width; ++i) {
      const V top{x0 + (i + .5f) / resolution, y0 + (j + .5f) / resolution,
                  6.7f};
      RTCRayHit h{};
      h.ray = Frame::ray(top, {0, 0, -1}, .001f, 6.87f);
      h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
      h.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
      rtcIntersect1(s->world, &h);
      float *at = out + 3ull * (j * width + i);
      at[0] = at[1] = at[2] = -1.f;
      if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID)
        continue;
      const auto &ob = s->objects[h.hit.instID[0]];
      const V n = norm(ob.nx * h.hit.Ng_x + ob.ny * h.hit.Ng_y +
                       ob.nz * h.hit.Ng_z);
      if (std::abs(n.z) < .94f)
        continue;
      const float z = top.z - h.ray.tfar;
      at[0] = float(ob.model);
      at[1] = z;
      // Diagonal and axial probes also catch thin, vertical obstructions.
      float nearest = .5f;
      for (float rise : {.42f, 1.33f})
        for (V d : {V{1, 0, 0}, V{-1, 0, 0}, V{0, 1, 0}, V{0, -1, 0},
                    V{.707107f, .707107f, 0}, V{-.707107f, .707107f, 0},
                    V{.707107f, -.707107f, 0}, V{-.707107f, -.707107f, 0}}) {
          h.ray = Frame::ray({top.x, top.y, z + rise}, d, .0001f, nearest);
          h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
          h.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
          rtcIntersect1(s->world, &h);
          nearest = std::min(nearest, h.ray.tfar);
        }
      at[2] = nearest;
    }
  }
  s->check();
  return 0;
}
ON_ERROR
