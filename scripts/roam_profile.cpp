// Small orthographic reference rasterizer for measuring coverage only.
// There is no shading, alpha test, depth bias or camera-facing geometry.
#include <algorithm>
#include <cmath>
#include <cstdint>

extern "C" int leaf_mask(std::uint8_t *dst, int width, const float *xy, int nv,
                         const std::uint32_t *triangles, int nt) {
  if (!dst || !xy || !triangles || width < 1 || width > 2048 || nv < 1 ||
      nv > 10000000 || nt < 1 || nt > 10000000)
    return -1;
  for (int i = 0; i < nv * 2; ++i) {
    if (!std::isfinite(xy[i]) || std::abs(xy[i]) > 1.e6)
      return -2;
  }
  for (int i = 0; i < nt; ++i, triangles += 3) {
    for (int j = 0; j < 3; ++j)
      if (triangles[j] >= unsigned(nv))
        return -3;
    const auto *a = xy + 2 * triangles[0];
    const auto *b = xy + 2 * triangles[1];
    const auto *c = xy + 2 * triangles[2];
    const double ux = b[0] - a[0], uy = b[1] - a[1];
    const double vx = c[0] - a[0], vy = c[1] - a[1];
    const double den = ux * vy - uy * vx;
    if (std::abs(den) < 1.e-10)
      continue;
    const auto left = [&](int k) {
      return std::max(0, int(std::ceil(std::min({a[k], b[k], c[k]}) - .5)));
    };
    const auto right = [&](int k) {
      return std::min(width - 1,
                      int(std::floor(std::max({a[k], b[k], c[k]}) - .5)));
    };
    const int x0 = left(0), y0 = left(1), x1 = right(0), y1 = right(1);
    for (int y = y0; y <= y1; ++y) {
      for (int x = x0; x <= x1; ++x) {
        if (dst[y * width + x])
          continue;
        const double p = x + .5 - a[0], q = y + .5 - a[1];
        const double u = (vy * p - vx * q) / den;
        const double v = (ux * q - uy * p) / den;
        if (u >= 0 && v >= 0 && u + v <= 1)
          dst[y * width + x] = 1;
      }
    }
  }
  return 0;
}
