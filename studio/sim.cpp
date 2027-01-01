// XPBD cloth simulator (small-steps) with capsule/ellipsoid body colliders and
// particle self-collision.  Usage: sim <in.bin> <out.bin>
//
// in.bin  : int32 header {nv, ne, nc, npin, nlayer, frames, substeps, seed}
//           float  params {gravity, damping, selfRadius, friction, margin, blend, settle, wind}
//           nv * {float x,y,z, invMass, u, v; int32 panel; float seamDist}
//           ne * {int32 i,j; float rest, compliance}
//           nc * {int32 type; float a[3], b[3], ra, rb}      type 0 round cone, 1 ellipsoid (a centre, b radii)
//           npin * {int32 i; float x,y,z; float k; int32 mask}
//           nlayer * {int32 i,j; float minGap}               keep i in front of j along +z
// out.bin : nv * float3
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <unordered_map>
#include <vector>
struct V { float x, y, z; };
static inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(V a) { return std::sqrt(dot(a, a)); }
struct Edge { int32_t i, j; float rest, comp; };
struct Col { int32_t type; V a, b; float ra, rb; V a1, b1; };
struct Pin { int32_t i; V p; float k; int32_t mask; };
struct Lay { int32_t i, j; float gap; };
static std::vector<Col> cols, cols0;
static float blendK = 2.f;
static float sdCol(const Col& c, V p) {
  if (c.type == 0) {
    V ba = c.b - c.a, pa = p - c.a;
    float h = std::clamp(dot(pa, ba) / std::max(dot(ba, ba), 1e-6f), 0.f, 1.f);
    return len(pa - ba * h) - (c.ra + (c.rb - c.ra) * h);
  }
  V q = p - c.a, r = c.b;
  V k0{q.x / r.x, q.y / r.y, q.z / r.z}, k1{q.x / (r.x * r.x), q.y / (r.y * r.y), q.z / (r.z * r.z)};
  float l0 = len(k0), l1 = len(k1);
  return l1 < 1e-9f ? -std::min({r.x, r.y, r.z}) : l0 * (l0 - 1.f) / l1;
}
static float sdf(V p) {
  float d = 1e9f;
  for (auto& c : cols) {
    float e = sdCol(c, p);
    float h = std::clamp(0.5f + 0.5f * (d - e) / blendK, 0.f, 1.f);
    d = d + (e - d) * h - blendK * h * (1.f - h);
  }
  return d;
}
int main(int argc, char** argv) {
  FILE* f = fopen(argv[1], "rb");
  int32_t H[9]; float P[9];
  if (!f || fread(H, 4, 9, f) != 9 || fread(P, 4, 9, f) != 9) return 1;
  int nv = H[0], ne = H[1], nc = H[2], npin = H[3], nl = H[4], frames = H[5], sub = H[6];
  std::vector<V> x(nv), p(nv), v(nv, V{0, 0, 0});
  std::vector<float> w(nv), U(nv), W(nv), seam(nv);
  std::vector<int32_t> panel(nv);
  for (int i = 0; i < nv; i++) {
    float a[6]; int32_t k; float s;
    if (fread(a, 4, 6, f) != 6 || fread(&k, 4, 1, f) != 1 || fread(&s, 4, 1, f) != 1) return 2;
    x[i] = {a[0], a[1], a[2]}; w[i] = a[3]; U[i] = a[4]; W[i] = a[5]; panel[i] = k; seam[i] = s;
  }
  std::vector<Edge> E(ne); if (fread(E.data(), sizeof(Edge), ne, f) != (size_t)ne) return 3;
  cols.resize(nc); if (fread(cols.data(), sizeof(Col), nc, f) != (size_t)nc) return 4;
  cols0 = cols;
  std::vector<Pin> pins(npin); if (npin && fread(pins.data(), sizeof(Pin), npin, f) != (size_t)npin) return 5;
  std::vector<Lay> lay(nl); if (nl && fread(lay.data(), sizeof(Lay), nl, f) != (size_t)nl) return 6;
  int nf = H[8]; std::vector<int32_t> Fc(nf * 3); if (nf && fread(Fc.data(), 12, nf, f) != (size_t)nf) return 7;
  std::vector<V> nm(nv, V{0, 0, 0}); const float press = P[8];
  fclose(f);
  const float g = P[0], damp = P[1], R = P[2], mu = P[3], margin = P[4], settle = P[6], wind = P[7];
  blendK = P[5];
  std::mt19937 rng(H[7]);
  // Shuffle constraints once: Gauss-Seidel order bias otherwise shears the cloth.
  std::shuffle(E.begin(), E.end(), rng);
  const float dt = 1.f / 60.f / sub;
  std::unordered_map<int64_t, std::vector<int>> grid;
  const int total = frames * sub;
  std::vector<std::pair<int, int>> near;
  for (int s = 0; s < total; s++) {
    float t = (float)s / total;
    float ramp = std::clamp((t - 0.08f) / 0.12f, 0.f, 1.f);
    float G = g * ramp;
    if (s % sub == 0) { float m = std::clamp((t - 0.10f) / 0.30f, 0.f, 1.f); m = m * m * (3 - 2 * m);
      for (int c = 0; c < nc; c++) { cols[c].a = cols0[c].a + (cols0[c].a1 - cols0[c].a) * m; cols[c].b = cols0[c].b + (cols0[c].b1 - cols0[c].b) * m; } }
    float dmp = t < 0.2f ? damp * 6.f : (t > settle ? damp * 5.f : damp);
    float wx = 0, wz = 0;
    if (wind > 0 && t > 0.2f && t < settle) { wx = wind * std::sin(s * dt * 2.3f); wz = wind * std::cos(s * dt * 3.1f); }
    if (press > 0 && s % 4 == 0) {
      std::fill(nm.begin(), nm.end(), V{0, 0, 0});
      for (int k = 0; k < nf; k++) { int a = Fc[k * 3], b = Fc[k * 3 + 1], c = Fc[k * 3 + 2]; V e = x[b] - x[a], q = x[c] - x[a]; V n{e.y * q.z - e.z * q.y, e.z * q.x - e.x * q.z, e.x * q.y - e.y * q.x}; nm[a] = nm[a] + n; nm[b] = nm[b] + n; nm[c] = nm[c] + n; }
      for (auto& n : nm) { float l = len(n); if (l > 1e-9f) n = n * (1.f / l); }
    }
    for (int i = 0; i < nv; i++) {
      if (w[i] == 0) { p[i] = x[i]; continue; }
      if (press > 0) v[i] = v[i] + nm[i] * (press * ramp * dt);
      float ph = 0.11f * U[i] + 0.07f * W[i];
      v[i].y -= G * dt; v[i].x += wx * std::sin(ph) * dt; v[i].z += wz * std::cos(ph) * dt;
      float k = std::max(0.f, 1.f - dmp * dt);
      v[i] = v[i] * k;
      float sp = len(v[i]); if (sp > 400.f) v[i] = v[i] * (400.f / sp);
      p[i] = x[i] + v[i] * dt;
    }
    const float idt2 = 1.f / (dt * dt);
    for (auto& e : E) {
      float wi = w[e.i], wj = w[e.j], ws = wi + wj; if (ws == 0) continue;
      V d = p[e.i] - p[e.j]; float l = len(d); if (l < 1e-7f) continue;
      float c = l - e.rest, lam = -c / (ws + e.comp * idt2);
      d = d * (lam / l); p[e.i] = p[e.i] + d * wi; p[e.j] = p[e.j] - d * wj;
    }
    for (auto& q : pins) {
      V& a = p[q.i];
      if (q.mask & 1) a.x += (q.p.x - a.x) * q.k;
      if (q.mask & 2) a.y += (q.p.y - a.y) * q.k;
      if (q.mask & 4) a.z += (q.p.z - a.z) * q.k;
    }
    if (R > 0 && t > 0.1f) {
      if (s % 6 == 0) {
        grid.clear(); near.clear();
        float cs = R * 1.6f;
        auto key = [&](int a, int b, int c) { return ((int64_t)(a + 4096) << 40) ^ ((int64_t)(b + 4096) << 20) ^ (int64_t)(c + 4096); };
        for (int i = 0; i < nv; i++) grid[key((int)std::floor(p[i].x / cs), (int)std::floor(p[i].y / cs), (int)std::floor(p[i].z / cs))].push_back(i);
        for (int i = 0; i < nv; i++) {
          int a = (int)std::floor(p[i].x / cs), b = (int)std::floor(p[i].y / cs), c = (int)std::floor(p[i].z / cs);
          for (int da = -1; da <= 1; da++) for (int db = -1; db <= 1; db++) for (int dc = -1; dc <= 1; dc++) {
            auto it = grid.find(key(a + da, b + db, c + dc)); if (it == grid.end()) continue;
            for (int j : it->second) if (j > i) {
              float rd = std::hypot(U[i] - U[j], W[i] - W[j]);
              if (panel[i] == panel[j] ? rd < R * 1.8f : (seam[i] < R * 2.2f && seam[j] < R * 2.2f)) continue;
              if (len(p[i] - p[j]) < cs) near.push_back({i, j});
            }
          }
        }
      }
      for (auto& q : near) {
        int i = q.first, j = q.second; V d = p[i] - p[j]; float l = len(d);
        if (l >= R || l < 1e-6f) continue;
        float ws = w[i] + w[j]; if (ws == 0) continue;
        float c = (R - l) * 0.5f / (l * ws);
        p[i] = p[i] + d * (c * w[i]); p[j] = p[j] - d * (c * w[j]);
      }
    }
    for (auto& q : lay) {
      float c = q.gap - (p[q.i].z - p[q.j].z); if (c <= 0) continue;
      float ws = w[q.i] + w[q.j]; if (ws == 0) continue;
      p[q.i].z += c * 0.3f * w[q.i] / ws; p[q.j].z -= c * 0.3f * w[q.j] / ws;
    }
    if (nc) {
#pragma omp parallel for schedule(static)
      for (int i = 0; i < nv; i++) {
        if (w[i] == 0) continue;
        float d = sdf(p[i]); if (d >= margin) continue;
        const float h = 0.15f;
        V n{sdf({p[i].x + h, p[i].y, p[i].z}) - sdf({p[i].x - h, p[i].y, p[i].z}),
            sdf({p[i].x, p[i].y + h, p[i].z}) - sdf({p[i].x, p[i].y - h, p[i].z}),
            sdf({p[i].x, p[i].y, p[i].z + h}) - sdf({p[i].x, p[i].y, p[i].z - h})};
        float l = len(n); if (l < 1e-6f) continue;
        n = n * (1.f / l);
        float push = std::min(margin - d, 1.2f);
        p[i] = p[i] + n * push;
        V mv = p[i] - x[i]; V tan = mv - n * dot(mv, n);
        float tl = len(tan), fr = std::min(1.f, mu * push / std::max(tl, 1e-6f));
        p[i] = p[i] - tan * fr;
      }
    }
    for (int i = 0; i < nv; i++) { v[i] = (p[i] - x[i]) * (1.f / dt); x[i] = p[i]; }
  }
  FILE* o = fopen(argv[2], "wb"); fwrite(x.data(), sizeof(V), nv, o); fclose(o);
  float m = 0; for (auto& q : v) m = std::max(m, len(q));
  fprintf(stderr, "sim nv=%d ne=%d vmax=%.1f\n", nv, ne, m);
}
