// Long-range light visibility for the stationary daytime web model.
// Project original evaluated triangle vertices along the measured Sun vector
// to the datum. Save the highest visible Z per ray (metres * 256).
// The two tiles are subrectangles of one depth texture, not satellite data.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
struct Point {
  double u, v, z;
};
struct Strip {
  int stride, w, h, column;
  std::uint16_t *depth;
  void cover(Point a, Point b, Point c) const {
    if (std::max({a.z, b.z, c.z}) < .34)
      return;
    const double left = std::min({a.u, b.u, c.u}),
                 right = std::max({a.u, b.u, c.u});
    const double low = std::min({a.v, b.v, c.v}),
                 high = std::max({a.v, b.v, c.v});
    if (right < .5 || left > w - .5 || high < .5 || low > h - .5)
      return;
    const int x0 = int(std::ceil(std::max(0., left - .5)));
    const int x1 = int(std::floor(std::min(double(w - 1), right - .5)));
    if (x0 > x1)
      return;
    const int y0 = int(std::ceil(std::max(0., low - .5)));
    const int y1 = int(std::floor(std::min(double(h - 1), high - .5)));
    if (y0 > y1)
      return;
    const double dx = b.u - a.u, dy = b.v - a.v, ex = c.u - a.u, ey = c.v - a.v;
    const double det = dx * ey - dy * ex;
    if (std::abs(det) < 1e-15)
      return;
    const double one = 1. / det;
    // Intersect the three edge half-spaces along each scan line, then
    // interpolate Z only in the covered span. Long, slim roof edges are common.
    for (int y = y0; y <= y1; ++y) {
      const double v = (y + .5) - a.v;
      const double s0 = (-a.u * ey - v * ex) * one,
                   t0 = (v * dx + a.u * dy) * one;
      const double sx = ey * one, tx = -dy * one;
      double xlo = x0 + .5, xhi = x1 + .5;
      auto inside = [&](double val, double slope) {
        if (slope > 1e-15)
          xlo = std::max(xlo, (-1e-10 - val) / slope);
        else if (slope < -1e-15)
          xhi = std::min(xhi, (-1e-10 - val) / slope);
        else if (val < -1e-10)
          xhi = -1;
      };
      inside(s0, sx);
      inside(t0, tx);
      inside(1. - s0 - t0, -sx - tx);
      if (xhi < xlo)
        continue;
      const int xbegin = int(std::ceil(xlo - .5)),
                xend = int(std::floor(xhi - .5));
      for (int x = xbegin; x <= xend; ++x) {
        const double z = a.z + (s0 + sx * (x + .5)) * (b.z - a.z) +
                         (t0 + tx * (x + .5)) * (c.z - a.z);
        if (z >= .34) {
          auto &at = depth[y * stride + column + x];
          at = std::max(
              at, std::uint16_t(std::min(65535., std::floor(z * 256. + .5))));
        }
      }
    }
  }
};
} // namespace

extern "C" int daylight(std::uint16_t *depth, int stride, int w, int h, int col,
                        double x0, double y0, double res, double du, double dv,
                        const float *pos, const std::uint32_t *faces, int nv,
                        int nt, const float *models, int copies) {
  if (!depth || !pos || !faces || !models || stride <= 0 || stride > 16384 ||
      w <= 0 || h <= 0 || w > stride || h > 16384 || col < 0 ||
      col > stride - w || nv <= 0 || nt <= 0 || nv >= 500000000 ||
      nt >= 500000000 || copies <= 0 || copies >= 100000000 || !(res > 0.) ||
      !std::isfinite(x0 + y0 + res + du + dv))
    return -1;
  for (int j = 0; j < nt * 3; ++j)
    if (faces[j] >= unsigned(nv))
      return -2;
  const Strip tile{stride, w, h, col, depth};
  try {
    std::vector<Point> pts(nv);
    for (int i = 0; i < copies; ++i) {
      const auto mat = models + 12 * i;
      for (int j = 0; j < nv; ++j) {
        const auto p = pos + 3 * j;
        auto dot = [&](int k) {
          const auto row = mat + k * 4;
          return double(p[0]) * row[0] + double(p[1]) * row[1] +
                 double(p[2]) * row[2] + row[3];
        };
        const double z = dot(2), u = (dot(0) - du * z - x0) * res,
                     v = (dot(1) - dv * z - y0) * res;
        if (!std::isfinite(u + v + z))
          return -3;
        pts[j] = {u, v, z};
      }
      for (int j = 0; j < nt; ++j) {
        const auto f = faces + 3 * j;
        tile.cover(pts[f[0]], pts[f[1]], pts[f[2]]);
      }
    }
  } catch (...) {
    return -4;
  }
  return 0;
}
