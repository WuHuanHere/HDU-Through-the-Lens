// Rasterize the low surfaces and wall edges of an existing campus in metres.
// An optional guide for the browser. No point or polygon goes back to Blender.
// The centre sample is used for the floor. Thin vertical edges extend to the
// cells they touch so that a walk cannot pass through a zero-thickness wall.
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace {
struct P {
  double x, y, z;
};
struct Grid {
  int w, h;
  double x0, y0, res;
  std::uint8_t *base, *solid, *pool;
  void edge(P a, P b) {
    if (std::max(a.z, b.z) < .32 || std::min(a.z, b.z) > 2.22)
      return;
    if (a.z > b.z)
      std::swap(a, b);
    const double dz = b.z - a.z;
    const double lo = a.z < .32 ? (.32 - a.z) / dz : 0.;
    const double hi = b.z > 2.22 ? (2.22 - a.z) / dz : 1.;
    const double u = b.x - a.x, v = b.y - a.y;
    // Crop before rounding. This also bounds work on parts crossing the
    // small deck tile from well outside it.
    double begin = lo, end = hi;
    auto clip = [&](double origin, double step, int extent) {
      if (step == 0.)
        return origin >= 0 && origin < extent;
      double t0 = -origin / step, t1 = (extent - origin) / step;
      if (t0 > t1)
        std::swap(t0, t1);
      begin = std::max(begin, t0);
      end = std::min(end, t1);
      return begin <= end;
    };
    if (!clip(a.x, u, w) || !clip(a.y, v, h))
      return;
    const int steps =
        std::max(1, int(std::ceil((end - begin) *
                                  std::max(std::abs(u), std::abs(v)) * 2.01)));
    for (int i = 0; i <= steps; ++i) {
      const double t = begin + (end - begin) * i / steps;
      int x = int(std::floor(a.x + u * t)), y = int(std::floor(a.y + v * t));
      if (unsigned(x) >= unsigned(w) || unsigned(y) >= unsigned(h))
        continue;
      auto &at = solid[y * w + x];
      at = std::max(at, std::uint8_t(std::lround((a.z + t * dz) * 100)));
    }
  }
  // A tall vertical triangle projects to a segment, with no area for
  // centre samples. Clipping its three original edges alone can leave a
  // gap across most of a long facade. Include the two new cut edges.
  void section(P a, P b, P c, double z) {
    P hit[3];
    int n = 0;
    auto intersect = [&](P p, P q) {
      if ((p.z < z) == (q.z < z))
        return;
      const double t = (z - p.z) / (q.z - p.z);
      hit[n++] = {p.x + t * (q.x - p.x), p.y + t * (q.y - p.y), z};
    };
    intersect(a, b);
    intersect(b, c);
    intersect(c, a);
    if (n == 2)
      edge(hit[0], hit[1]);
  }
  void mark(P a, P b, P c, int mode) {
    const auto zMin = std::min({a.z, b.z, c.z}),
               zMax = std::max({a.z, b.z, c.z});
    // The lake is inset below datum. Preserve its surface as a separate
    // layer even where a boardwalk or bridge crosses it.
    const double cutoff = mode == 2 ? -2. : -.16;
    if (zMin > 2.22 || zMax < cutoff)
      return;
    const double left = std::min({a.x, b.x, c.x}),
                 right = std::max({a.x, b.x, c.x});
    const double low = std::min({a.y, b.y, c.y}),
                 high = std::max({a.y, b.y, c.y});
    if (right < 0 || left >= w || high < 0 || low >= h)
      return;
    // Vertical faces under a stair tread can extend below the lower
    // tread. Test the difference of the horizontal surfaces in the viewer.
    // Only non-paving geometry and projecting obstructions block the body.
    if (mode != 2 && zMax > .325 && (mode == 0 || zMax >= 1.35)) {
      edge(a, b);
      edge(b, c);
      edge(c, a);
      if (zMin < .32)
        section(a, b, c, .32);
      if (zMax > 2.22)
        section(a, b, c, 2.22);
    }
    const int ymin = int(std::ceil(std::max(0., low - .5))),
              ymax = int(std::floor(std::min(h - 1., high - .5)));
    const int xmin = int(std::ceil(std::max(0., left - .5))),
              xmax = int(std::floor(std::min(w - 1., right - .5)));
    if (ymax < ymin || xmax < xmin)
      return;
    const double bx = b.x - a.x, cx = c.x - a.x, by = b.y - a.y, cy = c.y - a.y,
                 den = bx * cy - by * cx;
    if (std::abs(den) < 1.e-11)
      return;
    const double iz = 1. / den, z1 = b.z - a.z, z2 = c.z - a.z;
    for (int y = ymin; y <= ymax; ++y) {
      const double v = y + .5 - a.y;
      double x1 = right, x2 = left;
      // Limit very long shallow triangles to the current horizontal span.
      auto cut = [&](P p, P q) {
        if (p.y > q.y)
          std::swap(p, q);
        if (p.y > y + .5 || q.y < y + .5)
          return;
        if (q.y - p.y < 1.e-10) {
          x1 = std::min({x1, p.x, q.x});
          x2 = std::max({x2, p.x, q.x});
          return;
        }
        const double s = p.x + (q.x - p.x) * ((y + .5 - p.y) / (q.y - p.y));
        x1 = std::min(x1, s);
        x2 = std::max(x2, s);
      };
      cut(a, b);
      cut(b, c);
      cut(c, a);
      if (x1 > x2)
        continue;
      if (x1 > w || x2 < 0)
        continue;
      const int i1 = int(std::ceil(std::max(double(xmin), x1 - .5000001)));
      const int i2 = int(std::floor(std::min(double(xmax), x2 - .4999999)));
      for (int x = i1; x <= i2; ++x) {
        const int key = y * w + x;
        const double u = x + .5 - a.x;
        const double z =
            a.z + ((u * cy - v * cx) * z1 + (v * bx - u * by) * z2) * iz;
        if (z > 2.22 || z < cutoff)
          continue;
        const auto cm = std::uint8_t(std::max(0L, std::lround(100 * z)));
        if (mode == 2)
          pool[key] = std::max(pool[key], std::uint8_t(cm + 1));
        else if (cm <= 31 || (mode == 1 && cm < 135))
          base[key] = std::max(base[key], std::uint8_t(cm + 1));
        else
          solid[key] = std::max(solid[key], cm);
      }
    }
  }
};
} // namespace
extern "C" int survey(std::uint8_t *base, std::uint8_t *tall,
                      std::uint8_t *pool, int w, int h, double x0, double y0,
                      double inv, const float *pos, const std::uint32_t *faces,
                      const std::uint8_t *flags, int nv, int nt,
                      const float *trans, int copies) {
  if (!base || !tall || !pool || !pos || !faces || !flags || !trans || w <= 0 ||
      h <= 0 || w > 50000 || h > 50000 || double(w) * h > 500000000. ||
      inv <= 0 || nt <= 0 || nv <= 0 || !std::isfinite(x0 + y0 + inv) ||
      nv >= 500000000 || nt >= 500000000 || copies <= 0 || copies >= 100000000)
    return -1;
  Grid g{w, h, x0, y0, inv, base, tall, pool};
  for (int i = 0; i < copies; ++i) {
    const float *mat = trans + i * 12;
    auto vertex = [&](unsigned j) -> P {
      const float *p = pos + 3 * j;
      auto tr = [&](int k) {
        auto *a = mat + k * 4;
        return double(p[0]) * a[0] + double(p[1]) * a[1] + double(p[2]) * a[2] +
               a[3];
      };
      return {(tr(0) - x0) * inv, (tr(1) - y0) * inv, tr(2)};
    };
    for (int j = 0; j < nt; ++j) {
      if (flags[j] > 2)
        continue;
      const auto *ids = faces + 3 * j;
      if (ids[0] >= unsigned(nv) || ids[1] >= unsigned(nv) ||
          ids[2] >= unsigned(nv))
        return -2;
      const auto a = vertex(ids[0]), b = vertex(ids[1]), c = vertex(ids[2]);
      g.mark(a, b, c, flags[j]);
    }
  }
  return 0;
}
