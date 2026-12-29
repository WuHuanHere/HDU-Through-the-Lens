// Offline receiver probes for the daylight viewer. Geometry and acceleration
// structures are shared with the local Embree edit preview. No raster image
// or camera enters the lighting estimate.
#include "layout_view.cpp"

namespace {
struct Contact {
  const Set &set;
  const unsigned char *types;
  V sun, east, north;
  float spread, spacing;
  struct Sample {
    float distance;
    int kind;
    float vertical;
  };

  Sample cast(V p, V d, float start, float end) const {
    RTCRayHit h{};
    h.ray = Frame::ray(p, d, start, end);
    h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    h.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(set.world, &h);
    if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID)
      return {end, -1, 0.f};
    const auto &object = set.objects[h.hit.instID[0]];
    const unsigned short slot = set.models[object.model].colors[h.hit.primID];
    const V n = object.nx * h.hit.Ng_x + object.ny * h.hit.Ng_y +
                object.nz * h.hit.Ng_z;
    return {h.ray.tfar, types[slot], std::abs(norm(n).z)};
  }

  // A height gate keeps the soft shadows of the walkway off seats, upper
  // balconies and the grass on the other side of a raised walk.
  bool surface(V &p) const {
    float t = .0001f;
    for (int pass = 0; pass < 30 && t < 1.67f; ++pass) {
      const auto hit = cast(p, {0, 0, -1}, t, 1.67f);
      if (hit.kind == -1 || hit.kind == 2)
        return false;
      if (hit.kind != 4 && hit.kind != 1 && hit.vertical > .59f) {
        p.z -= hit.distance;
        return true;
      }
      t = hit.distance + .001f;
    }
    return false;
  }

  // Constant, repeatable angular rotation within the surface grid. It only
  // affects offline integration. Nothing on the page reads a frame number.
  static float rotate(unsigned x, unsigned y) {
    unsigned k = (x * 1664525u + y * 1013904223u);
    k = ((k >> 13u) ^ k) * 2246822519u;
    return float((k ^ (k >> 16u)) & 65535u) * (6.28318530f / 65536.f);
  }
  static unsigned char byte(float x) {
    return static_cast<unsigned char>(std::round(255.f * sat(x)));
  }
  void point(V p, int samples, float phase, unsigned char *out) const {
    if (!surface(p)) {
      out[0] = out[1] = out[2] = 0;
      return;
    }
    out[2] =
        std::uint8_t(std::clamp(std::round((p.z + .32f) * 128.f), 1.f, 255.f));
    p.z += .026f;
    float blocked = 0.f, direct = 0.f;
    const float delta = 1.f / samples;
    const int disk = samples / 4;
    for (int k = 0; k < samples; ++k) {
      const float r2 = (k + .5f) * delta;
      const float a = phase + k * 2.39996323f;
      const float u = std::cos(a), v = std::sin(a), r = std::sqrt(r2);
      // Cosine-weighted sky. Rapid falloff near supports and a broader
      // component for occlusion by trees, the arcade and facing buildings.
      V dir{r * u, r * v, std::sqrt(1.f - r2)};
      const auto hit = cast(p, dir, .008f, 64.f);
      if (hit.kind >= 0) {
        float d = hit.distance;
        const float opacity =
            hit.kind == 4 ? .74f : (hit.kind == 1 ? .66f : 1.f);
        blocked += opacity * (.49f / (1.f + 2.2f * d) +
                              .51f * (1.f - d / 64.f) / (1.f + .027f * d));
      }
      if (k >= disk)
        continue;
      // Integrate both the finite sun disk and subtexel changes of coverage.
      // Use different angular orderings so they do not cancel at one depth.
      const float radius = spread * std::sqrt((k + .5f) / disk);
      V daylight = norm(sun + (east * u + north * v) * radius);
      // Keep origins inside their cell. A rotated square can reach into the
      // next stair, falsely shadowing the tread with its own raised surface.
      const float sx = (k + .5f) / disk - .5f;
      const float f = (k + .5f) * .75487767f + phase / 6.28318530f;
      const float sy = f - std::floor(f) - .5f;
      V origin = p + V{sx * spacing * .89f, sy * spacing * .89f, 0.f};
      const auto light = cast(origin, daylight, .008f, 450.f);
      if (light.kind >= 0)
        direct += light.kind == 4 ? .91f : (light.kind == 1 ? .77f : 1.f);
    }
    out[0] = byte(blocked * delta);
    out[1] = byte(direct / disk);
  }
};
} // namespace

extern "C" int ready_contact(Set *s) try {
  if (!s || s->objects.empty())
    return -1;
  rtcCommitScene(s->world);
  s->check();
  return RTC_VERSION;
}
ON_ERROR

extern "C" int ground_contact(Set *s, const std::uint8_t *types, unsigned slots,
                              const float *sun, float angle, float x0, float y0,
                              float res, int width, int height, int samples,
                              int offset, std::uint8_t *out) try {
  if (!s || !types || !sun || !out || !slots || slots > 65535 || width <= 0 ||
      width > 4096 || height <= 0 || height > 4096 || offset < 0 ||
      offset > 16384 || !(angle > 0 && angle < .25f) ||
      !(res >= 1 && res <= 64) || samples < 8 || samples > 512 || samples % 4 ||
      !(std::abs(x0) < 1.e5 && std::abs(y0) < 1.e5))
    return fail("invalid receiver grid");
  for (const auto &m : s->models)
    if (m.max_color >= slots)
      return fail("receiver material index");
  V ray = read(sun);
  if (!(std::abs(dot(ray, ray) - 1.f) < .0001f && ray.z > .015f))
    return fail("expected a normalized daylight vector");
  V east = norm(cross(ray, std::abs(ray.z) > .9f ? V{1, 0, 0} : V{0, 0, 1}));
  const Contact field{
      *s, types, ray, east, cross(ray, east), std::tan(.5f * angle), 1.f / res};
#pragma omp parallel for schedule(dynamic, 2) num_threads(s->threads)
  for (int j = 0; j < height; ++j) {
    for (int i = 0; i < width; ++i) {
      const int y = j + offset;
      V pos{x0 + (i + .5f) / res, y0 + (y + .5f) / res, 1.48f};
      field.point(pos, samples, Contact::rotate(i, y),
                  out + 3ull * (j * width + i));
    }
  }
  s->check();
  return 0;
}
ON_ERROR
