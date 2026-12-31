// start scene.rgb colours picture indices: what a scene begins with, from its raw 432 x 240 pictures.
// colours: the 256 that fit the scene best (3 bytes each). picture: the first one in 128 colours, as raw RGB.
// indices: the same picture for a PNG, 128 x 3 bytes of palette (dark to light) and a byte a pixel.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
enum { W = 432, H = 240, N = W * H, M = 24000 };
static const float WT[3] = {1.7320508f, 2.2360680f, 1.4142136f};
static uint32_t seed = 1; static uint32_t rnd(void) { seed ^= seed << 13; seed ^= seed >> 17; return seed ^= seed << 5; }
static float cx[256], cy[256], cz[256];
typedef float F4 __attribute__((vector_size(16))); typedef int32_t I4 __attribute__((vector_size(16)));
static float c4[64][3][4]; // the colours, four at a time
static void ready(int k) { for (int i = 0; i < k; i++) { c4[i / 4][0][i & 3] = cx[i]; c4[i / 4][1][i & 3] = cy[i]; c4[i / 4][2][i & 3] = cz[i]; } }
static int nearest(float x, float y, float z, int k) {
  F4 m = {1e30f, 1e30f, 1e30f, 1e30f}; I4 at = {0, 0, 0, 0}, i = {0, 1, 2, 3};
  for (int q = 0; q < k / 4; q++, i += 4) {
    F4 a, b, c; memcpy(&a, c4[q][0], 16); memcpy(&b, c4[q][1], 16); memcpy(&c, c4[q][2], 16); a -= x; b -= y; c -= z;
    F4 d = a * a + b * b + c * c; I4 less = d < m; at = (less & i) | (~less & at); m = (F4)((less & (I4)d) | (~less & (I4)m));
  }
  int b = 0; for (int j = 1; j < 4; j++) if (m[j] < m[b] || (m[j] == m[b] && at[j] < at[b])) b = j; return at[b];
}
static void fit(float (*p)[3], int m, int k, unsigned char *out) {
  for (int i = 0; i < k; i++) { float *q = p[rnd() % m]; cx[i] = q[0]; cy[i] = q[1]; cz[i] = q[2]; }
  for (int t = 0; t < 10; t++) {
    static double s[256][3]; static int n[256]; memset(s, 0, sizeof s); memset(n, 0, sizeof n); ready(k);
    for (int i = 0; i < m; i++) { int c = nearest(p[i][0], p[i][1], p[i][2], k); n[c]++; for (int j = 0; j < 3; j++) s[c][j] += p[i][j]; }
    for (int i = 0; i < k; i++) if (n[i]) { cx[i] = s[i][0] / n[i]; cy[i] = s[i][1] / n[i]; cz[i] = s[i][2] / n[i]; } else { float *q = p[rnd() % m]; cx[i] = q[0]; cy[i] = q[1]; cz[i] = q[2]; }
  }
  for (int i = 0; i < k; i++) { float v[3] = {cx[i], cy[i], cz[i]}; for (int j = 0; j < 3; j++) { float a = v[j] / WT[j] + .5f; out[i * 3 + j] = a < 0 ? 0 : a > 255 ? 255 : a; } }
}
static int light(const void *a, const void *b) { const unsigned char *p = a, *q = b; return (p[0] * 3 + p[1] * 5 + p[2] * 2) - (q[0] * 3 + q[1] * 5 + q[2] * 2); }
int main(int argc, char **v) {
  if (argc < 5) return 1;
  static unsigned char pic[N * 3], pal[768], few[384], idx[N], flat[N * 3]; static float p[M][3];
  FILE *f = fopen(v[1], "rb"); if (!f) return 1;
  fseek(f, 0, SEEK_END); int n = ftell(f) / sizeof pic; if (!n) return 1; int used = (n + 7) / 8;
  int per = M / used, m = 0; if (per < 1) per = 1;
  for (int k = 0; k < n && m < M; k += 8) { fseek(f, (long)k * sizeof pic, SEEK_SET); if (fread(pic, 1, sizeof pic, f) != sizeof pic) return 1; for (int i = 0; i < per && m < M; i++, m++) { unsigned char *q = pic + rnd() % N * 3; for (int j = 0; j < 3; j++) p[m][j] = q[j] * WT[j]; } }
  fit(p, m, 256, pal);
  rewind(f); if (fread(pic, 1, sizeof pic, f) != sizeof pic) return 1; fclose(f);
  for (int i = 0; i < M; i++) { unsigned char *q = pic + rnd() % N * 3; for (int j = 0; j < 3; j++) p[i][j] = q[j] * WT[j]; }
  fit(p, M, 128, few); qsort(few, 128, 3, light);
  for (int i = 0; i < 128; i++) { cx[i] = few[i * 3] * WT[0]; cy[i] = few[i * 3 + 1] * WT[1]; cz[i] = few[i * 3 + 2] * WT[2]; }
  ready(128);
  for (int i = 0; i < N; i++) { idx[i] = nearest(pic[i * 3] * WT[0], pic[i * 3 + 1] * WT[1], pic[i * 3 + 2] * WT[2], 128); memcpy(flat + i * 3, few + idx[i] * 3, 3); }
  f = fopen(v[2], "wb"); fwrite(pal, 1, 768, f); fclose(f);
  f = fopen(v[3], "wb"); fwrite(flat, 1, sizeof flat, f); fclose(f);
  f = fopen(v[4], "wb"); fwrite(few, 1, 384, f); fwrite(idx, 1, N, f); return fclose(f);
}
