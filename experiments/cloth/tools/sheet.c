// A sheet of cloth on a table, solid digits rise under it. Points joined by threads (position based, many small steps); the table is smooth, so the cloth is drawn in and folds.
// sheet masks.f32 t0,t1,t2,t3 out.f32 : masks 4 x H x W (0..1, soft edge), out 80 x H x W x 3 (x, y, z in cells)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#ifndef W
#define W 128
#define H 149
#endif
#define N (W * H)
static float x[N][3], o[N][3], v[N][3], m[4][N], B[N], L[N]; static double g(const char *k, double d) { char *s = getenv(k); return s ? atof(s) : d; }
static inline void tie(int a, int b, float len, float pull, float push) { float d0 = x[b][0] - x[a][0], d1 = x[b][1] - x[a][1], d2 = x[b][2] - x[a][2], l = sqrtf(d0 * d0 + d1 * d1 + d2 * d2) + 1e-9f, s = (l - len) / l * .5f * (l > len ? pull : push); d0 *= s; d1 *= s; d2 *= s; x[a][0] += d0; x[a][1] += d1; x[a][2] += d2; x[b][0] -= d0; x[b][1] -= d1; x[b][2] -= d2; }
int main(int c, char **a) {
  FILE *f = fopen(a[1], "rb"), *w = fopen(a[3], "wb"); if (!f || !w || fread(m, 4, 4 * N, f) != 4 * N) return 1; float t0[4]; sscanf(a[2], "%f,%f,%f,%f", t0, t0 + 1, t0 + 2, t0 + 3);
  int sub = g("SUB", 40), frames = 80; float top = g("TOP", 12), dur = g("DUR", 2.6), G = g("G", 45), bend = g("BEND", .6), slide = g("SLIDE", .0), grip = g("GRIP", .25), damp = g("DAMP", 6), dt = 1.f / 16 / sub; srand(atoi(g("SEED", 1) ? "1" : "1"));
  for (int i = 0; i < N; i++) { x[i][0] = i % W; x[i][1] = i / W; x[i][2] = (rand() % 1000) * 2e-5f; }
  float amp = g("UNEVEN", .03), ph[12]; for (int k = 0; k < 12; k++) ph[k] = (rand() % 6283) * 1e-3f; static float un[N]; // no cloth is even: a little more here, a little less there, so the folds differ
  for (int i = 0; i < N; i++) { float X = i % W, Y = i / W, n = 0; for (int k = 0; k < 6; k++) { float q = ph[k + 6], f = .12f + .05f * k; n += sinf((X * cosf(q) + Y * sinf(q)) * f + ph[k]); } un[i] = n / 6 * amp; }
  for (int fr = 0; fr < frames; fr++) { if (fr) for (int s = 0; s < sub; s++) {
      float t = (fr - 1 + (s + 1.f) / sub) / 16, up[4]; for (int p = 0; p < 4; p++) { float u = (t - t0[p]) / dur; u = u < 0 ? 0 : u > 1 ? 1 : u; up[p] = top * (u * u * (3 - 2 * u)); }
      for (int i = 0; i < N; i++) { B[i] = 0; for (int p = 0; p < 4; p++) { float b = m[p][i] * up[p]; if (b > B[i]) B[i] = b; } }
      float in = t / dur; in = in < 0 ? 0 : in > 1 ? 1 : in; for (int i = 0; i < N; i++) L[i] = 1 + un[i] * in; float keep = 1 - damp * dt; for (int i = 0; i < N; i++) { v[i][2] -= G * dt; for (int k = 0; k < 3; k++) { v[i][k] *= keep; o[i][k] = x[i][k]; x[i][k] += v[i][k] * dt; } }
      for (int dir = 0; dir < 2; dir++) for (int y = 0; y < H; y++) for (int q = 0; q < W; q++) { int X = (s + dir) & 1 ? W - 1 - q : q, Y = s & 1 ? H - 1 - y : y, i = Y * W + X; if (dir == 0) { if (X + 1 < W) tie(i, i + 1, L[i], .9f, .9f); if (Y + 1 < H) tie(i, i + W, L[i], .9f, .9f); } else { if (X + 1 < W && Y + 1 < H) { tie(i, i + W + 1, 1.41421f * L[i], .5f, .3f); tie(i + 1, i + W, 1.41421f * L[i], .5f, .3f); } if (X + 3 < W) tie(i, i + 3, 3 * L[i], .3f, bend); if (Y + 3 < H) tie(i, i + 3 * W, 3 * L[i], .3f, bend); } }
      for (int i = 0; i < N; i++) { float fx = x[i][0], fy = x[i][1]; fx = fx < 0 ? 0 : fx > W - 1.01f ? W - 1.01f : fx; fy = fy < 0 ? 0 : fy > H - 1.01f ? H - 1.01f : fy; int X = fx, Y = fy; fx -= X; fy -= Y; float *b = B + Y * W + X, z = (b[0] * (1 - fx) + b[1] * fx) * (1 - fy) + (b[W] * (1 - fx) + b[W + 1] * fx) * fy;
        if (x[i][2] < z) { x[i][2] = z; float h = z > .6f * top ? grip : slide; x[i][0] += (o[i][0] - x[i][0]) * h; x[i][1] += (o[i][1] - x[i][1]) * h; } for (int k = 0; k < 3; k++) v[i][k] = (x[i][k] - o[i][k]) / dt; } }
    fwrite(x, 4, 3 * N, w); }
  fclose(w); return 0; }
