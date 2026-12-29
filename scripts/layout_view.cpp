// CPU-only layout preview of actual Blender meshes. No Cycles caches are used.
// Link to the locally installed Embree 4 shared library. All arrays are copied.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <embree4/rtcore.h>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
struct V {
    float x, y, z;
    V operator*(float a) const { return {x * a, y * a, z * a}; }
    V operator*(V a) const { return {x * a.x, y * a.y, z * a.z}; }
    V operator+(V a) const { return {x + a.x, y + a.y, z + a.z}; }
    V operator-(V a) const { return {x - a.x, y - a.y, z - a.z}; }
};
static_assert(sizeof(V) == 3 * sizeof(float));
float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
V norm(V a) { return a * (1 / std::sqrt(std::max(dot(a, a), 1e-24f))); }
V read(const float *p) { return {p[0], p[1], p[2]}; }
float sat(float x) { return std::clamp(x, 0.f, 1.f); }
V mix(V a, V b, float t) { return a + (b - a) * sat(t); }
V column(const float *p) { return {p[0], p[4], p[8]}; }

struct Model {
    RTCScene scene{};
    RTCGeometry triangles{};
    unsigned size{}, max_color{};
    std::vector<uint16_t> colors;
};
struct Instance {
    RTCGeometry handle{};
    unsigned model{};
    V nx{}, ny{}, nz{};
    bool enabled{true};
};
struct Set {
    RTCDevice device{};
    RTCScene world{};
    std::vector<Model> models;
    std::vector<Instance> objects;
    int threads{};
    ~Set() {
        for (auto &i : objects)
            if (i.handle)
                rtcReleaseGeometry(i.handle);
        if (world)
            rtcReleaseScene(world);
        for (auto &m : models) {
            if (m.triangles)
                rtcReleaseGeometry(m.triangles);
            if (m.scene)
                rtcReleaseScene(m.scene);
        }
        if (device)
            rtcReleaseDevice(device);
    }
    void check() const {
        if (rtcGetDeviceError(device) != RTC_ERROR_NONE)
            throw std::runtime_error("Embree device error");
    }
    void transform(Instance &obj, const float *data, bool visible) {
        V a = column(data), b = column(data + 1), c = column(data + 2);
        obj.nx = cross(b, c);
        obj.ny = cross(c, a);
        obj.nz = cross(a, b);
        if (std::abs(dot(a, obj.nx)) < 1e-15f)
            visible = false;
        if (obj.enabled != visible) {
            if (visible)
                rtcEnableGeometry(obj.handle);
            else
                rtcDisableGeometry(obj.handle);
            obj.enabled = visible;
        }
        if (visible)
            rtcSetGeometryTransform(obj.handle, 0, RTC_FORMAT_FLOAT3X4_ROW_MAJOR, data);
        rtcCommitGeometry(obj.handle);
    }
};
int fail(const char *s) {
    std::fprintf(stderr, "LAYOUT: %s\n", s);
    return -1;
}
#define ON_ERROR                                                                                   \
    catch (const std::exception &e) {                                                              \
        return fail(e.what());                                                                     \
    }                                                                                              \
    catch (...) {                                                                                  \
        return fail("unexpected failure");                                                         \
    }

struct Frame {
    const Set &set;
    const float *mats;
    V sun, energy, tint;
    float ambient, night, snow;
    V sky(V d) const {
        V horizon{1.27f, 1.16f, 1.02f}, high{.306f, .563f, .89f};
        const float glow = sat((dot(sun, d) - .8f) * 5.f);
        return tint * mix(horizon, high, std::sqrt(sat(d.z * 1.4f))) * (ambient * 1.85f) +
               energy * (glow * glow * .39f);
    }
    static RTCRay ray(V o, V dir, float near, float far) {
        RTCRay r{};
        r.org_x = o.x;
        r.org_y = o.y;
        r.org_z = o.z;
        r.dir_x = dir.x;
        r.dir_y = dir.y;
        r.dir_z = dir.z;
        r.tnear = near;
        r.tfar = far;
        r.mask = ~0u;
        return r;
    }
    V sample(V origin, V d, float near, float far, bool bounce = false) const {
        RTCRayHit h{};
        h.ray = ray(origin, d, near, far);
        h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
        h.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(set.world, &h);
        if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID)
            return sky(d);
        const Instance &item = set.objects[h.hit.instID[0]];
        V n = norm(item.nx * h.hit.Ng_x + item.ny * h.hit.Ng_y + item.nz * h.hit.Ng_z);
        if (dot(n, d) > 0.f)
            n = n * (-1);
        V p = origin + d * h.ray.tfar;
        const float *mat = mats + 6 * set.models[item.model].colors[h.hit.primID];
        V base = read(mat);
        const float glow = mat[3], water = mat[4], cover = mat[5];
        if (snow > 0 && cover > 0 && n.z > .32f)
            base = mix(base, {.86f, .90f, .95f}, snow * cover * sat((n.z - .32f) * 2));
        float cos = dot(n, sun);
        if (cos > .001f) {
            RTCRay test = ray(p + n * .001f, sun, .0015f, 1600.f);
            rtcOccluded1(set.world, &test);
            if (test.tfar < 0)
                cos = 0;
        } else
            cos = 0;
        V diffuse = mix(V{.94f, .83f, .73f}, V{.73f, .86f, 1.08f}, .5f + .5f * n.z);
        V col = base * (tint * diffuse * (ambient * (.88f + .32f * n.z)) + energy * cos);
        if (glow > 0.f)
            col = col + V{1.f, .58f, .228f} * (night * glow);
        if (water > 0.f && !bounce) {
            V reflected = d - n * (2 * dot(n, d));
            V env = sample(p + n * .0015f, reflected, .002f, far, true);
            col = mix(col, env, water * (.34f + .51f * std::pow(1.f + dot(n, d), 3.f)));
        }
        float haze = 1.f - std::exp(-h.ray.tfar * (bounce ? .0018f : .00116f));
        return mix(col, sky(V{d.x, d.y, .022f}), haze);
    }
};
uint8_t encode(float x) {
    const float v = std::max(0.f, x);
    return uint8_t(.5f + 255.f * std::sqrt(sat(v * (1 + .11f * v) / (v + 1.f))));
}
} // namespace

extern "C" {
Set *new_view(int threads) {
    if (threads < 1 || threads > 64)
        return nullptr;
    Set *state = nullptr;
    try {
        state = new Set;
        state->threads = threads;
        state->device = rtcNewDevice(("threads=" + std::to_string(threads)).c_str());
        if (!state->device)
            throw std::runtime_error("Embree device unavailable");
        state->world = rtcNewScene(state->device);
        state->check();
        rtcSetSceneFlags(state->world, RTC_SCENE_FLAG_DYNAMIC | RTC_SCENE_FLAG_ROBUST);
        rtcSetSceneBuildQuality(state->world, RTC_BUILD_QUALITY_LOW);
        return state;
    } catch (...) {
        delete state;
        return nullptr;
    }
}
void free_view(Set *s) { delete s; }

int mesh(Set *s, unsigned nv, const float *p, unsigned nt, const uint32_t *tri,
         const uint16_t *material, int moving) try {
    if (!nv || !nt)
        return fail("empty mesh");
    for (size_t j = 0; j < 3ull * nt; j++)
        if (tri[j] >= nv)
            return fail("bad vertex index");
    Model &m = s->models.emplace_back();
    m.size = nv;
    m.colors.assign(material, material + nt);
    m.max_color = *std::max_element(m.colors.begin(), m.colors.end());
    m.scene = rtcNewScene(s->device);
    m.triangles = rtcNewGeometry(s->device, RTC_GEOMETRY_TYPE_TRIANGLE);
    s->check();
    if (moving) {
        rtcSetSceneFlags(m.scene, RTC_SCENE_FLAG_DYNAMIC);
        rtcSetSceneBuildQuality(m.scene, RTC_BUILD_QUALITY_LOW);
        rtcSetGeometryBuildQuality(m.triangles, RTC_BUILD_QUALITY_REFIT);
    } else
        rtcSetSceneFlags(m.scene, RTC_SCENE_FLAG_COMPACT);
    void *v =
        rtcSetNewGeometryBuffer(m.triangles, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, nv);
    void *t =
        rtcSetNewGeometryBuffer(m.triangles, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, nt);
    s->check();
    if (!v || !t)
        return fail("buffer allocation");
    std::memcpy(v, p, nv * 12ull);
    std::memcpy(t, tri, nt * 12ull);
    rtcCommitGeometry(m.triangles);
    rtcAttachGeometryByID(m.scene, m.triangles, 0);
    rtcCommitScene(m.scene);
    s->check();
    return int(s->models.size() - 1);
}
ON_ERROR

int update(Set *s, unsigned model, unsigned nv, const float *p) try {
    Model &m = s->models.at(model);
    if (nv != m.size)
        return fail("animated topology changed");
    void *v = rtcGetGeometryBufferData(m.triangles, RTC_BUFFER_TYPE_VERTEX, 0);
    if (!v)
        return fail("missing motion buffer");
    std::memcpy(v, p, nv * 12ull);
    rtcUpdateGeometryBuffer(m.triangles, RTC_BUFFER_TYPE_VERTEX, 0);
    rtcCommitGeometry(m.triangles);
    rtcCommitScene(m.scene);
    s->check();
    return 0;
}
ON_ERROR

int object(Set *s, unsigned model, const float *matrix, int visible) try {
    auto &m = s->models.at(model);
    auto &i = s->objects.emplace_back();
    i.model = model;
    i.handle = rtcNewGeometry(s->device, RTC_GEOMETRY_TYPE_INSTANCE);
    s->check();
    rtcSetGeometryInstancedScene(i.handle, m.scene);
    s->transform(i, matrix, visible);
    const unsigned id = s->objects.size() - 1;
    rtcAttachGeometryByID(s->world, i.handle, id);
    s->check();
    return int(id);
}
ON_ERROR

int move_object(Set *s, unsigned index, const float *matrix, int visible) try {
    s->transform(s->objects.at(index), matrix, visible);
    s->check();
    return 0;
}
ON_ERROR

int draw(Set *s, int w, int h, int taps, const float *camera, const float *lights,
         const float *materials, unsigned nmat, uint8_t *rgb) try {
    if (w <= 0 || h <= 0 || w > 4096 || h > 4096 || taps < 1 || taps > 16)
        return fail("preview dimensions");
    for (const auto &m : s->models)
        if (!nmat || m.colors.empty() || m.max_color >= nmat)
            return fail("invalid material");
    rtcCommitScene(s->world);
    s->check();
    const Frame env{*s,        materials,  read(lights), read(lights + 3), read(lights + 6),
                    lights[9], lights[10], lights[11]};
#pragma omp parallel for schedule(dynamic, 4) num_threads(s->threads)
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            V col{};
            for (int k = 0; k < taps; ++k) {
                const float *p = camera + 16 * k;
                V eye = read(p), forward = read(p + 3), right = read(p + 6), up = read(p + 9);
                float u = (x + p[12]) / w - .5f;
                float v = (.5f - (y + p[13]) / h) * (float(h) / w);
                V ray = norm(forward + right * u + up * v);
                float angle = std::max(dot(forward, ray), .01f);
                col = col + env.sample(eye, ray, p[14] / angle, p[15] / angle);
            }
            col = col * (lights[12] / taps);
            auto *out = rgb + 3ull * (y * w + x);
            out[0] = encode(col.x);
            out[1] = encode(col.y);
            out[2] = encode(col.z);
        }
    }
    s->check();
    return 0;
}
ON_ERROR
}
