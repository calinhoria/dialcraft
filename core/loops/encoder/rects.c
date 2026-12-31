// A scene as rectangles on a canvas that keeps its picture: IMG=start.rgb PAL=colours K=12 MING=3000 LESS=2:150 SNAP=1 rects in.rgb calls out.bin [shown.rgb]
// in.rgb: raw RGB pictures of W x H. IMG: the ready picture that is on the canvas at the start. PAL: 256 colours, RGB.
// K: look ahead. A pixel counts once for every picture it stays as it is, up to K, and its goal is the mean of those.
// LESS=p:n leaves picture p n rectangles fewer: the watch loads the picture of the next scene there. MING: a rectangle has to be worth this.
// SNAP: only sizes of the table. CUT: rectangles fewer in the first picture. FACES: places that count FW times, see main().
// CLEAR: colour 255 is no colour but a hole: there the picture that lies under the canvas shows again (UNDER, or IMG if there is none). PAL has 255 colours at most then.
// DIF, EC, LINES: ways to hide the 16 steps of the canvas, see below.
// For every picture the rectangles that lower the error most are looked for one by one.
// out.bin: for every picture its number of rectangles (16 bits), then 2 words each, see pack().
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
enum { W = 432, H = 240, X = W + 8 }; // X: a row of the sums, W + 1 of them
static const int WT[3] = {3, 5, 2};
// goal: what the picture should be, now: what the watch shows, both - 128. wt: how much a pixel counts.
static int16_t goal[3][H][W], base[3][H][W], now[3][H][W]; static int32_t wt[H][W]; static int pal[4096][3], npal;
// RX, RY: how far a mistake is spread, in points
static int RX, RY;

/**
 * The canvas shows 16 steps of every colour, so what counts is the colour that is really shown: now is that one, and the gain of a
 * rectangle is that of the colour of PAL it would get. DIF=s:b spreads the mistake that stays (goal - now) over its surroundings
 * (gauss, s points wide, b strong; rows count 2.14): aim = goal + b * blur(goal - now). A place that is too dark on the whole asks for
 * colours that are too bright. A rectangle takes a part of that away itself, known from its size (KX * KY).
 */
static int holes; static int16_t hub[3][H][W]; static int64_t Eh[H + 1][X], Hr[H][X]; // holes: rectangles may be cleared; hub: the picture under the canvas, Eh: E if it showed everywhere
static float spread[3][H][W], Gx[2][65], Gy[2][65], B[2], KX[2][W + 1], KY[2][H + 1];
static float EC; static int64_t E[H + 1][X], Er[H][X], V[H + 1][X], Vr[H][X]; static float KV;
static int32_t S4[13][H + 1][X], R4[13][H][X], E32[H + 1][X], V32[H + 1][X], EH32[H + 1][X]; static int top_e; static int limit = 1 << 30; // limit: pixels whose sums surely fit 32 bits
static uint8_t lut[262144]; static float palf[256][4];
static inline int pick(const float *m) { // the allowed colour for the wish m (- 128)
  int k = 0; for (int c = 0; c < 3; c++) { int v = (int)(m[c] + 128.f); v = v < 0 ? 0 : v > 255 ? 255 : v; k = k << 6 | v >> 2; } return k;
}
static inline float gain2(int x, int y, int x2, int y2, int *col) {
#define BOX(A) (A[y2][x2] - A[y][x2] - A[y2][x] + A[y][x])
  float t[3], s[3], m[3], n = BOX(S4[6]);
  float bk = B[0] * KX[0][x2 - x] * KY[0][y2 - y] + B[1] * KX[1][x2 - x] * KY[1][y2 - y], h[3], ec = EC * 2 * (x2 - x + y2 - y) / ((x2 - x) * (y2 - y)), A = 1 + bk + ec, r = 1 / (n * A);
  for (int j = 0; j < 3; j++) { t[j] = .5f * BOX(S4[j]); s[j] = BOX(S4[3 + j]); h[j] = BOX(S4[7 + j]); m[j] = (t[j] + bk * s[j] + ec * h[j]) * r; }
  int i; const float w[3] = {3, 5, 2};
  if (!col) i = lut[pick(m)];
  else { float e = 1e30f; i = 0; for (int k = 0; k < npal; k++) { float v = 0; for (int j = 0; j < 3; j++) v += w[j] * (palf[k][j] - m[j]) * (palf[k][j] - m[j]); if (v < e) { e = v; i = k; } } *col = i; }
  const float *p = palf[i]; float g = 8 * (float)BOX(E);
  for (int j = 0; j < 3; j++) { float q = p[j] - s[j] / n; g += w[j] * (2 * p[j] * t[j] - p[j] * p[j] * n - bk * n * q * q - ec * n * (p[j] - h[j] / n) * (p[j] - h[j] / n)); }
  // ec: a colour that is not the goal makes edges that are not there; thin rectangles pay the most
  // what differs inside the rectangle is spread less than its mean: KV of it
  float v = 8 * (float)BOX(V); for (int j = 0; j < 3; j++) v -= w[j] * s[j] * s[j] / n;
  return (g - KV * bk * v) * .125f;
}
static inline float clear_(int x, int y, int x2, int y2) { // a hole takes away spread error too, like a colour does
  float g = (float)(BOX(E) - BOX(Eh)), bk = B[0] * KX[0][x2 - x] * KY[0][y2 - y] + B[1] * KX[1][x2 - x] * KY[1][y2 - y]; if (!bk) return g;
  float n = BOX(S4[6]), v = 8 * (float)BOX(V), z = 0; for (int j = 0; j < 3; j++) { float s = BOX(S4[3 + j]), d = BOX(S4[10 + j]) - s; z += WT[j] * d * d / n; v -= WT[j] * s * s / n; }
  return g - bk * (z + KV * v) * .125f;
}
static inline float gain(int x, int y, int x2, int y2) { float g = gain2(x, y, x2, y2, 0); if (holes) { float h = clear_(x, y, x2, y2); g = g > h ? g : h; } return g; }
static int colour(int x, int y, int x2, int y2) { int c; float g = gain2(x, y, x2, y2, &c); return holes && clear_(x, y, x2, y2) >= g ? 255 : c; }
static int full; // full: everything changes, not only what is painted
static void line(int y) {
  static int32_t e[W], z[W], o[W]; const int32_t *w = wt[y]; int big = 0; const int all = full || B[0]; memset(e, 0, sizeof e); memset(z, 0, sizeof z); memset(o, 0, sizeof o);
  for (int c = 0; c < 3; c++) { int32_t t[W], a[W]; const int16_t *g = goal[c][y], *s = now[c][y], *b = hub[c][y]; const float *p = spread[c][y]; const int k = WT[c];
    for (int x = 0; x < W; x++) { float v = p[x]; v = v < -255 ? -255 : v; v = v > 255 ? 255 : v; t[x] = (int)(2 * (g[x] + v) + 2048.5f) - 2048; }
    for (int x = 0; x < W; x++) e[x] += k * s[x] * (s[x] - t[x]);
    if (all) { for (int x = 0; x < W; x++) z[x] += k * s[x] * s[x];
      if (holes) for (int x = 0; x < W; x++) o[x] += k * b[x] * (b[x] - t[x]);
      for (int x = 0; x < W; x++) a[x] = t[x] * w[x]; { int32_t v = 0, *q = R4[c][y]; for (int x = 0; x < W; x++) q[x + 1] = v += a[x]; }
      { int32_t v = 0, *q = R4[3 + c][y]; for (int x = 0; x < W; x++) q[x + 1] = v += s[x] * w[x]; } }
  }
  if (full) { int32_t n = 0, v[3] = {0, 0, 0}, h[3] = {0, 0, 0}; for (int x = 0; x < W; x++) { R4[6][y][x + 1] = n += w[x]; for (int c = 0; c < 3; c++) R4[7 + c][y][x + 1] = v[c] += goal[c][y][x] * w[x], R4[10 + c][y][x + 1] = h[c] += hub[c][y][x] * w[x]; } }
  int64_t s = 0, u = 0, f = 0; for (int x = 0; x < W; x++) { e[x] = e[x] * w[x] >> 3; int a = abs(e[x]); big = big > a ? big : a; Er[y][x + 1] = s += e[x]; }
  if (all) { for (int x = 0; x < W; x++) { z[x] = z[x] * w[x] >> 3; big = big > z[x] ? big : z[x]; Vr[y][x + 1] = u += z[x]; }
    if (holes) for (int x = 0; x < W; x++) { o[x] = o[x] * w[x] >> 3; int a = abs(o[x]); big = big > a ? big : a; Hr[y][x + 1] = f += o[x]; } }
  if (big > top_e) { top_e = big; limit = 2147483647 / (big + 1); }
}
static void add4(int32_t (*o)[X], int32_t (*r)[X], int y, int x0) { const int32_t *a = o[y], *b = r[y]; int32_t *q = o[y + 1]; for (int x = x0 + 1; x <= W; x++) q[x] = a[x] + b[x]; }
static void add8(int64_t (*o)[X], int64_t (*r)[X], int32_t (*l)[X], int y, int x0) { const int64_t *a = o[y], *b = r[y]; int64_t *q = o[y + 1]; int32_t *k = l[y + 1]; for (int x = x0 + 1; x <= W; x++) q[x] = a[x] + b[x]; for (int x = x0 + 1; x <= W; x++) k[x] = (int32_t)q[x]; }
/** The sums from row y on; left of column x0 nothing has changed. */
static void down(int y, int x0) {
  const int all = full || B[0];
  for (; y < H; y++) { add8(E, Er, E32, y, x0); if (!all) continue; add8(V, Vr, V32, y, x0); if (holes) add8(Eh, Hr, EH32, y, x0); for (int i = 0; i < (full ? 13 : 6); i++) add4(S4[i], R4[i], y, x0); }
}

/** Adds the blur of d (w x h at x, y) to spread. */
static float dl[H][W], tm[H][W];
static void blur_add(int c, int x, int y, int x2, int y2) {
  for (int g = 0; g < 2; g++) { if (!B[g]) continue;
    int a = x > RX ? x - RX : 0, b = x2 + RX < W ? x2 + RX : W, u = y > RY ? y - RY : 0, v = y2 + RY < H ? y2 + RY : H;
    for (int j = y; j < y2; j++) for (int i = a; i < b; i++) { int k0 = i - RX > x ? i - RX : x, k1 = i + RX + 1 < x2 ? i + RX + 1 : x2; float s = 0; for (int k = k0; k < k1; k++) s += dl[j][k] * Gx[g][abs(k - i)]; tm[j][i] = s; }
    for (int j = u; j < v; j++) { int k0 = j - RY > y ? j - RY : y, k1 = j + RY + 1 < y2 ? j + RY + 1 : y2; for (int k = k0; k < k1; k++) { float f = Gy[g][abs(k - j)] * B[g]; for (int i = a; i < b; i++) spread[c][j][i] += f * tm[k][i]; } }
  }
}
/** Gains of n places in row y, w x (y2 - y) large, st apart: gain() for four at a time. Gives the best. */
typedef int32_t V4 __attribute__((vector_size(16))); typedef float F4 __attribute__((vector_size(16))); typedef int32_t U4 __attribute__((vector_size(16), aligned(4))); typedef float UF4 __attribute__((vector_size(16), aligned(4)));
#define FL(v) __builtin_convertvector(v, F4)
static inline F4 larger(F4 a, F4 b) { V4 k = a > b; return (F4)(((V4)a & k) | ((V4)b & ~k)); }
static inline F4 smaller(F4 a, F4 b) { V4 k = a < b; return (F4)(((V4)a & k) | ((V4)b & ~k)); }
static inline V4 four(const int32_t *p, int st) { return st == 1 ? *(const U4 *)p : st == 2 ? __builtin_shufflevector(*(const U4 *)p, *(const U4 *)(p + 4), 0, 2, 4, 6) : (V4){p[0], p[st], p[2 * st], p[3 * st]}; }
static inline float row(float *g, int y, int y2, int w, int st, int n, int x0) {
  if (n < 4) { float m = -1e30f; for (int i = 0; i < n; i++) { int x = x0 + i * st; g[i] = gain(x, y, x + w, y2); m = g[i] > m ? g[i] : m; } return m; }
  const float bk = B[0] * KX[0][w] * KY[0][y2 - y] + B[1] * KX[1][w] * KY[1][y2 - y], ec = EC * 2 * (w + y2 - y) / (w * (y2 - y)), A = 1 / (1 + bk + ec), wc[3] = {3, 5, 2}; F4 best = {-1e30f, -1e30f, -1e30f, -1e30f};
#define AT(T) FL(four(T[y2] + x + w, st) - four(T[y2] + x, st) - four(T[y] + x + w, st) + four(T[y] + x, st))
  for (int i = 0;; i = i + 8 <= n ? i + 4 : n - 4) { // the last four may be done twice in part
    int x = x0 + i * st; F4 c = AT(S4[6]), iv = 1 / c, r = AT(E32), v = AT(V32), t[3], q[3], h[3]; V4 k = {0, 0, 0, 0};
    for (int j = 0; j < 3; j++) { t[j] = AT(S4[j]) * .5f; q[j] = AT(S4[3 + j]) * iv; h[j] = ec ? AT(S4[7 + j]) * iv : iv; F4 m = (t[j] * iv + bk * q[j] + ec * h[j]) * A + 128; m = larger(smaller(m, (F4){255, 255, 255, 255}), (F4){0, 0, 0, 0}); k = k << 6 | __builtin_convertvector(m, V4) >> 2; }
    const float *a = palf[lut[k[0]]], *b = palf[lut[k[1]]], *d = palf[lut[k[2]]], *e = palf[lut[k[3]]]; F4 sum = {0, 0, 0, 0};
    for (int j = 0; j < 3; j++) { F4 p = {a[j], b[j], d[j], e[j]}, z = p - q[j], o = p - h[j]; sum += wc[j] * (2 * p * t[j] - c * (p * p + bk * z * z + ec * o * o)); if (bk) v -= wc[j] * .125f * q[j] * q[j] * c; }
    v *= KV * bk; F4 u = r + sum * .125f - v; if (holes) { F4 l = r - AT(EH32) - v; if (bk) for (int j = 0; j < 3; j++) { F4 d = AT(S4[10 + j]) * iv - q[j]; l -= wc[j] * .125f * bk * c * d * d; } u = larger(u, l); }
    *(UF4 *)(g + i) = u; best = larger(best, u); if (i + 4 >= n) break;
  }
  float a01 = best[0] > best[1] ? best[0] : best[1], a23 = best[2] > best[3] ? best[2] : best[3]; return a01 > a23 ? a01 : a23;
}
static void before(int x, int y, int x2, int y2, const int *c) { if (!B[0]) return; for (int j = 0; j < 3; j++) { for (int b = y; b < y2; b++) for (int a = x; a < x2; a++) dl[b][a] = now[j][b][a] - (c ? c[j] - 128 : hub[j][b][a]); blur_add(j, x, y, x2, y2); } }
static void sums(void) { top_e = 0; limit = 1 << 30; full = 1;
  memset(spread, 0, sizeof spread); for (int c = 0; c < 3; c++) { for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) dl[y][x] = goal[c][y][x] - now[c][y][x]; blur_add(c, 0, 0, W, H); }
  for (int y = 0; y < H; y++) line(y); down(0, 0); full = 0;
}
static void setup(void) {
  const char *e = getenv("DIF"); float s[2] = {3, 7}; B[0] = 0; B[1] = 0; EC = atof(getenv("EC") ? getenv("EC") : "0"); KV = atof(getenv("KV") ? getenv("KV") : "1"); if (e) sscanf(e, "%f:%f,%f:%f", s, B, s + 1, B + 1);
  float m = B[1] ? s[1] : s[0]; RX = ceilf(m * 2.2f); RY = ceilf(m * 2.2f / 2.14f); if (RX > 64) RX = 64; if (!B[0] && !B[1]) RX = RY = 0;
  for (int g = 0; g < 2; g++) {
    float a = 0, b = 0, sy = s[g] / 2.14f; for (int i = 0; i <= 64; i++) { Gx[g][i] = i <= RX ? expf(-i * i / (2 * s[g] * s[g])) : 0; Gy[g][i] = i <= RY ? expf(-i * i / (2 * sy * sy)) : 0; a += (i ? 2 : 1) * Gx[g][i]; b += (i ? 2 : 1) * Gy[g][i]; }
    for (int i = 0; i <= 64; i++) { Gx[g][i] /= a; Gy[g][i] /= b; }
    for (int n = 1; n <= W; n++) { float v = 0; for (int d = 0; d <= 64 && d < n; d++) v += (d ? 2 : 1) * Gx[g][d] * (n - d); KX[g][n] = v / n; }
    for (int n = 1; n <= H; n++) { float v = 0; for (int d = 0; d <= 64 && d < n; d++) v += (d ? 2 : 1) * Gy[g][d] * (n - d); KY[g][n] = v / n; }
  }
  for (int i = 0; i < npal; i++) for (int c = 0; c < 3; c++) palf[i][c] = pal[i][c] - 128;
  for (int k = 0; k < 262144; k++) { int q[3] = {(k >> 12) * 4 + 2, (k >> 6 & 63) * 4 + 2, (k & 63) * 4 + 2}, m = 1 << 30; for (int i = 0; i < npal; i++) { int e = 0; for (int c = 0; c < 3; c++) e += WT[c] * (pal[i][c] - q[c]) * (pal[i][c] - q[c]); if (e < m) { m = e; lut[k] = i; } } }
}
typedef struct { double g; int x, y, x2, y2, k, i, j; } R; // k, i, j: its place in the grids
// The gain of a rectangle only depends on the pixels under it. So the gains of a grid of places are kept for every size, and
// after a change only the places that touch it are worked out again: within a picture and from one picture to the next.
static int sz[] = {1, 2, 4, 8, 16, 32, 64, 128, 240, W}; enum { NS = 10, NT = 12 };
typedef struct { int w, h, sx, sy, nx, ny; float *g, *top; int *at; } G; // top, at: the best gain of every row and its place; at -1: no longer known, but it is not above top
static G gr[NS * NS]; static int ng;
static void grids(void) {
  for (int a = 0; a < NS; a++) for (int b = 0; b < NS; b++) {
    int w = sz[a], h = sz[b]; if (w > W) continue; if (h > H) h = H; if (b && sz[b - 1] >= H) continue; if (w * h < 4) continue;
    G *q = gr + ng++; q->w = w; q->h = h; q->sx = w / 2 > 1 ? w / 2 : 1; q->sy = h / 2 > 1 ? h / 2 : 1; q->nx = (W - w) / q->sx + 1; q->ny = (H - h) / q->sy + 1;
    q->g = malloc(sizeof(float) * q->nx * q->ny); q->top = calloc(q->ny, sizeof(float)); q->at = calloc(q->ny, sizeof(int));
  }
}
static inline int most(const float *g, int n) { float m = g[0]; for (int i = 1; i < n; i++) m = g[i] > m ? g[i] : m; int i = 0; while (g[i] != m) i++; return i; }
static void touch(int x, int y, int x2, int y2) {
  for (int k = 0; k < ng; k++) {
    G *q = gr + k; int a = x - q->w + 1, b = y - q->h + 1;
    a = a > 0 ? (a + q->sx - 1) / q->sx : 0; b = b > 0 ? (b + q->sy - 1) / q->sy : 0;
    int a2 = (x2 - 1) / q->sx, b2 = (y2 - 1) / q->sy; if (a2 >= q->nx) a2 = q->nx - 1; if (b2 >= q->ny) b2 = q->ny - 1;
    if (a > a2) continue;
    for (int j = b; j <= b2; j++) {
      float *g = q->g + j * q->nx; int yy = j * q->sy;
      float m = -1e30f;
      if (q->w * q->h <= limit) m = row(g + a, yy, yy + q->h, q->w, q->sx, a2 - a + 1, a * q->sx);
      else for (int i = a; i <= a2; i++) { g[i] = gain(i * q->sx, yy, i * q->sx + q->w, yy + q->h); m = g[i] > m ? g[i] : m; }
      if (m >= q->top[j]) { int i = a; while (g[i] != m) i++; q->at[j] = i; q->top[j] = m; }
      else if (q->at[j] >= a && q->at[j] <= a2) q->at[j] = -1;
    }
  }
}
static R *best(int *cnt) {
  static R top[NT]; int nt = 0; double low = 0; int lo = 0;
  for (int k = 0; k < ng; k++) {
    G *q = gr + k; int i, j;
    while (j = most(q->top, q->ny), i = q->at[j], i < 0 && q->top[j] > low) { float *g = q->g + j * q->nx; q->at[j] = i = most(g, q->nx); q->top[j] = g[i]; }
    if (q->top[j] <= low) continue;
    R r = {q->top[j], i * q->sx, j * q->sy, i * q->sx + q->w, j * q->sy + q->h, k, i, j};
    if (nt < NT) top[nt++] = r; else top[lo] = r;
    if (nt == NT) { lo = 0; for (int z = 1; z < NT; z++) if (top[z].g < top[lo].g) lo = z; low = top[lo].g; }
  }
  for (int k = 0; k < nt; k++) {
    R r = top[k];
    for (int st = 8; st; st >>= 1) { int ch = 1; while (ch) { ch = 0; for (int e = 0; e < 4; e++) for (int s = -st; s <= st; s += 2 * st) { R q = r; (&q.x)[e] += s; if (q.x < 0 || q.y < 0 || q.x2 > W || q.y2 > H || q.x2 <= q.x || q.y2 <= q.y) continue; q.g = gain(q.x, q.y, q.x2, q.y2); if (q.g > r.g + 1) { r = q; ch = 1; } } } }
    top[k] = r;
  }
  // the best one, and others that are nearly as good and do not touch it
  int m = 0;
  while (m < nt) {
    int b = m; for (int k = m; k < nt; k++) if (top[k].g > top[b].g) b = k;
    R t = top[b]; top[b] = top[m]; top[m] = t;
    if (t.g < top[0].g * 0.7) break;
    int hit = 0; for (int k = 0; k < m; k++) if (t.x < top[k].x2 + RX && top[k].x < t.x2 + RX && t.y < top[k].y2 + RY && top[k].y < t.y2 + RY) hit = 1;
    if (hit) { top[m] = top[--nt]; continue; }
    m++;
  }
  *cnt = m; return top;
}
// ---- 4 bytes a rectangle: size from a table of 16 widths x 16 heights, colour from the 256 of the scene
static const int TW[16] = {1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, W}, TH_[16] = {1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, H};
static void palette(const char *f) { static unsigned char b[12288]; FILE *g = fopen(f, "rb"); npal = fread(b, 3, 4096, g); fclose(g); for (int i = 0; i < npal; i++) for (int c = 0; c < 3; c++) pal[i][c] = b[i * 3 + c]; }
static int code(const int *T, int v) { for (int i = 0; i < 16; i++) if (T[i] == v) return i; return -1; }
static R snap(R r) { // the best rectangle of a size in the table near this one
  int w = r.x2 - r.x, h = r.y2 - r.y, a = 0, b = 0; while (a < 15 && TW[a + 1] <= w) a++; while (b < 15 && TH_[b + 1] <= h) b++;
  if (a == 15 && b == 15) b = 14; // the file has no rectangle of the whole picture: two or three do it
  R m = r; m.g = -1;
  for (int i = a; i <= a + 1 && i < 16; i++) for (int j = b; j <= b + 1 && j < 16; j++) { if (i == 15 && j == 15) continue; for (int e = 0; e < 4; e++) {
    int x = e & 1 ? r.x2 - TW[i] : r.x, y = e & 2 ? r.y2 - TH_[j] : r.y; if (x < 0) x = 0; if (y < 0) y = 0; if (x + TW[i] > W) x = W - TW[i]; if (y + TH_[j] > H) y = H - TH_[j];
    double g = gain(x, y, x + TW[i], y + TH_[j]); if (g > m.g) m = (R){g, x, y, x + TW[i], y + TH_[j], r.k, r.i, r.j}; } }
  return m;
}
// seen: the picture on the watch, for the file of shown pictures
static unsigned char seen[H][W][3];
static uint16_t out[4 * 65536]; static uint16_t ci[65536]; static int n;
/** Sorts from top to bottom where rectangles do not cover each other, then writes: rows down * 432 + x, size << 8 | colour. */
static int pack(uint16_t *o) {
  static R q[65536]; static char done[65536]; int k = 0, y = 0, left = n;
  for (int i = 0; i < n; i++) { uint16_t *p = out + 4 * i; q[i].x = p[1] & 511; q[i].y = p[0] & 255; q[i].x2 = q[i].x + (p[2] & 511) + 1; q[i].y2 = q[i].y + (p[0] >> 8) + 1; done[i] = 0; }
  while (left) {
    int b = -1, bd = 999;
    for (int i = 0; i < n; i++) { if (done[i]) continue; int d = (q[i].y - y + H) % H; if (d >= bd) continue; int ok = 1; for (int j = 0; j < i && ok; j++) if (!done[j] && q[j].x < q[i].x2 && q[i].x < q[j].x2 && q[j].y < q[i].y2 && q[i].y < q[j].y2) ok = 0; if (ok) { b = i; bd = d; } }
    if (bd > 150) { o[2 * k] = 100 * 432; o[2 * k++ + 1] = 0xff00; y = (y + 100) % H; continue; }
    o[2 * k] = bd * 432 + q[b].x; o[2 * k++ + 1] = (code(TW, q[b].x2 - q[b].x) << 4 | code(TH_, q[b].y2 - q[b].y)) << 8 | ci[b]; y = q[b].y; done[b] = 1; left--;
  }
  return k;
}
static void put(int x, int y, int x2, int y2, const int *c, const int *full) {
  uint16_t *o = out + 4 * n++; o[0] = y | (y2 - y - 1) << 8; o[1] = x | (c[0] >> 1) << 9; o[2] = (x2 - x - 1) | (c[2] >> 1) << 9; o[3] = c[1];
  for (int j = 0; j < 3; j++) for (int yy = y; yy < y2; yy++) { int16_t v = c[j] - 128, *p = now[j][yy]; for (int xx = x; xx < x2; xx++) p[xx] = v; }
  for (int yy = y; yy < y2; yy++) for (int xx = x; xx < x2; xx++) for (int j = 0; j < 3; j++) seen[yy][xx][j] = c[j];
}
/** The same for a hole. */
static void hole(int x, int y, int x2, int y2) {
  uint16_t *o = out + 4 * n++; o[0] = y | (y2 - y - 1) << 8; o[1] = x; o[2] = x2 - x - 1; o[3] = 0;
  for (int yy = y; yy < y2; yy++) for (int xx = x; xx < x2; xx++) for (int j = 0; j < 3; j++) { now[j][yy][xx] = hub[j][yy][xx]; seen[yy][xx][j] = hub[j][yy][xx] + 128; }
}
/** One row of a picture, a: its three colours one after the other, W bytes each. How long every pixel stays as it is (1 to K), and the mean colour of that time. */
static void ahead(const uint8_t *a, int left, int K, int TH, uint8_t *restrict len, int16_t (*restrict mean)[W]) {
  static uint16_t sum[3][W]; uint8_t on[W]; const size_t size = (size_t)W * H * 3;
  for (int x = 0; x < W; x++) { on[x] = 255; len[x] = 1; sum[0][x] = a[x]; sum[1][x] = a[x + W]; sum[2][x] = a[x + 2 * W]; }
  for (int k = 1; k < K && k < left; k++) {
    const uint8_t *q = a + k * size; uint8_t any = 0;
#define FAR(i) (uint8_t)(a[i] > q[i] ? a[i] - q[i] : q[i] - a[i])
    for (int x = 0; x < W; x++) { uint8_t d = FAR(x), e = FAR(x + W), f = FAR(x + 2 * W); d = d > e ? d : e; d = d > f ? d : f; on[x] &= d <= TH ? 255 : 0; any |= on[x]; }
    if (!any) break;
    for (int x = 0; x < W; x++) len[x] += on[x] & 1;
    for (int c = 0; c < 3; c++) for (int x = 0; x < W; x++) sum[c][x] += (uint8_t)(q[c * W + x] & on[x]);
  }
  for (int c = 0; c < 3; c++) for (int x = 0; x < W; x++) mean[c][x] = (int16_t)(int)((sum[c][x] + (len[x] >> 1) + .01f) / len[x]) - 128;
}
static const char *env(const char *k, const char *other) { const char *v = getenv(k); return v ? v : other; }
int main(int argc, char **v) {
  if (argc < 4 || !getenv("IMG") || !getenv("PAL")) return fprintf(stderr, "see the first lines of rects.c\n"), 1;
  int calls = atoi(v[2]), K = atoi(env("K", "1")), TH = atoi(env("TH", "10")), snaps = getenv("SNAP") != 0, cut = atoi(env("CUT", "0")), lp = -1, ln = 0, FW = atoi(env("FW", "1")); int lines = atoi(env("LINES", "0")); double ming = atof(env("MING", "200"));
  FILE *f = fopen(v[1], "rb"), *o = fopen(v[3], "wb"), *s = argc > 4 ? fopen(v[4], "wb") : 0, *im = fopen(getenv("IMG"), "rb"); if (!f || !o || !im) return 1;
  sscanf(env("LESS", ""), "%d:%d", &lp, &ln); palette(getenv("PAL")); holes = getenv("CLEAR") != 0; setup(); grids(); 
  // FACES: lines "picture x y x2 y2"; a mistake inside counts FW times
  static unsigned char mul[H][W], was[H][W], keep[H][W]; static int fb[20000][5]; int nf = 0;
  if (getenv("FACES")) { FILE *g = fopen(getenv("FACES"), "r"); if (!g) return 1; while (nf < 20000 && fscanf(g, "%d %d %d %d %d", fb[nf], fb[nf] + 1, fb[nf] + 2, fb[nf] + 3, fb[nf] + 4) == 5) nf++; fclose(g); }
  const size_t size = W * H * 3; fseek(f, 0, SEEK_END); int NF = ftell(f) / size; rewind(f); unsigned char *all = malloc(NF * size); if (!all || fread(all, size, NF, f) != (size_t)NF) return 1;
  { unsigned char *t = malloc(W * 3); for (size_t p = 0; p < NF * size; p += W * 3) { memcpy(t, all + p, W * 3); for (int x = 0; x < W; x++) for (int c = 0; c < 3; c++) all[p + c * W + x] = t[x * 3 + c]; } free(t); }
  if (fread(seen, 1, size, im) != size) return 1;
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) for (int c = 0; c < 3; c++) hub[c][y][x] = now[c][y][x] = seen[y][x][c] - 128;
  if (getenv("UNDER")) { static unsigned char u[H][W][3]; FILE *g = fopen(getenv("UNDER"), "rb"); if (!g || fread(u, 1, size, g) != size) return 1; fclose(g); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) for (int c = 0; c < 3; c++) hub[c][y][x] = u[y][x][c] - 128; }
  for (int fr = 0; fr < NF; fr++) {
    memset(mul, 1, sizeof mul); for (int i = 0; i < nf; i++) if (fb[i][0] == fr) for (int y = fb[i][2]; y < fb[i][4]; y++) for (int x = fb[i][1]; x < fb[i][3]; x++) mul[y][x] = FW;
    unsigned char ch[H / 16][W / 16]; memset(ch, !fr, sizeof ch);
    // a goal only moves when it is worth it: a new one makes work
    for (int y = 0; y < H; y++) {
      uint8_t len[W], new[W]; int16_t mean[3][W]; ahead(all + fr * size + y * W * 3, NF - fr, K, TH, len, mean);
#define OFF(c) (abs(mean[c][x] - base[c][y][x]) > 2)
      for (int x = 0; x < W; x++) new[x] = !fr | OFF(0) | OFF(1) | OFF(2) | (abs(len[x] - keep[y][x]) > 3);
      for (int c = 0; c < 3; c++) for (int x = 0; x < W; x++) base[c][y][x] = new[x] ? mean[c][x] : base[c][y][x];
      for (int x = 0; x < W; x++) { keep[y][x] = new[x] ? len[x] : keep[y][x]; new[x] |= mul[y][x] != was[y][x]; was[y][x] = mul[y][x]; wt[y][x] = keep[y][x] * mul[y][x]; }
      for (int b = 0; b < W / 16; b++) { uint8_t any = 0; for (int x = b * 16; x < b * 16 + 16; x++) any |= new[x]; ch[y / 16][b] |= any; }
    }
    // LINES: even rows a little darker, odd ones brighter, except where the picture under the canvas is right as it is
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { int d = 0, v = 0; if (lines) { if (holes) for (int c = 0; c < 3; c++) { int a = abs(base[c][y][x] - hub[c][y][x]); d = d > a ? d : a; } if (!holes || d > 3) v = y & 1 ? lines : -lines; }
      for (int c = 0; c < 3; c++) { int g = base[c][y][x] + v; goal[c][y][x] = g < -128 ? -128 : g > 127 ? 127 : g; } }
    n = 0; sums();
    if (!fr || B[0]) touch(0, 0, W, H);
    else for (int y = 0; y < H / 16; y++) for (int x = 0; x < W / 16; x++) if (ch[y][x]) { int e = x; while (e < W / 16 && ch[y][e]) e++; touch(x * 16, y * 16, e * 16, y * 16 + 16); x = e; }
    int lim = calls - (fr == lp ? ln : 0) - (fr ? 0 : cut), bad = 0;
    while (n < lim) {
      int m, n0 = n; R *t = best(&m); if (!m || t[0].g < ming || bad > 400) break; int y0 = H, x0 = W; char dirty[H] = {0};
      for (int q = 0; q < m && n < lim; q++) {
        R r = t[q]; if (r.g < ming) break; if (snaps) { r = snap(r); if (r.g < ming * .5) { G *z = gr + r.k; z->g[r.j * z->nx + r.i] = -1e30f; z->at[r.j] = -1; bad++; continue; } }
        int x = r.x, y = r.y, x2 = r.x2, y2 = r.y2, c[3], k = colour(x, y, x2, y2), h = holes && k == 255; ci[n] = k; if (!h) memcpy(c, pal[k], 12);
        t[n - n0] = r; before(x, y, x2, y2, h ? 0 : c); if (h) hole(x, y, x2, y2); else put(x, y, x2, y2, c, c);
        x = x > RX ? x - RX : 0; y = y > RY ? y - RY : 0; y2 = y2 + RY < H ? y2 + RY : H;
        if (y < y0) y0 = y; if (x < x0) x0 = x; memset(dirty + y, 1, y2 - y);
      }
      for (int y = y0; y < H; y++) if (dirty[y]) line(y);
      down(y0, x0);
      for (int q = 0; q < n - n0; q++) touch(t[q].x > RX ? t[q].x - RX : 0, t[q].y > RY ? t[q].y - RY : 0, t[q].x2 + RX < W ? t[q].x2 + RX : W, t[q].y2 + RY < H ? t[q].y2 + RY : H);
    }
    { static uint16_t o2[2 * 65536]; uint16_t k = pack(o2); fwrite(&k, 2, 1, o); fwrite(o2, 4, k, o); }
    if (s) fwrite(seen, 1, size, s);
  }
  if (s) fclose(s);
  return fclose(o) != 0;
}
