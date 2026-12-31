// A scene as rectangles on a canvas that keeps its picture: IMG=start.rgb PAL=colours K=12 MING=3000 LESS=2:150 SNAP=1 rects in.rgb calls out.bin [shown.rgb]
// in.rgb: raw RGB pictures of W x H. IMG: the ready picture that is on the canvas at the start. PAL: 256 colours, RGB.
// K: look ahead. A pixel counts once for every picture it stays as it is, up to K, and its goal is the mean of those.
// LESS=p:n leaves picture p n rectangles fewer: the watch loads the picture of the next scene there. MING: a rectangle has to be worth this.
// SNAP: only sizes of the table. CUT: rectangles fewer in the first picture. FACES: places that count FW times, see main().
// For every picture the rectangles that lower the error most are looked for one by one.
// out.bin: for every picture its number of rectangles (16 bits), then 2 words each, see pack().
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
enum { W = 432, H = 240, X = W + 8 }; // X: a row of the sums, W + 1 of them
static const int WT[3] = {3, 5, 2};
// goal: what the picture should be, now: what the watch shows, both - 128. wt: how much a pixel counts.
static int16_t goal[3][H][W], now[3][H][W]; static int32_t wt[H][W];
/**
 * Sums over everything above and left of a point, so that the sum of a rectangle needs its 4 corners. SUM: goal * wt for the
 * three colours, then wt. E: what the error is now, less the part that no colour could change: (now * now - 2 * now * goal) * wt.
 * A rectangle in its best colour then gains E + (sum of goal)^2 / wt. The small sizes use a row of each for many places at once.
 */
typedef int32_t V4 __attribute__((vector_size(16))); typedef float F4 __attribute__((vector_size(16)));
static V4 SUM[H + 1][X]; static int64_t E[H + 1][X], Er[H][X]; static int32_t E32[H + 1][X], S4[4][H + 1][X]; static int limit; // limit: pixels whose E surely fits 32 bits
static int32_t top_e;
#define BOX(A) (A[y2][x2] - A[y][x2] - A[y2][x] + A[y][x])
static inline float gain(int x, int y, int x2, int y2) {
  V4 s = BOX(SUM); F4 f = __builtin_convertvector(s, F4); f = f * f * (F4){3, 5, 2, 0};
  return (float)BOX(E) + (f[0] + f[1] + f[2]) / (float)s[3] * .125f;
}
/** The error of row y, its sums from the left. */
static void line(int y) {
  int32_t e[W]; int32_t m = 0; const int16_t *g0 = goal[0][y], *g1 = goal[1][y], *g2 = goal[2][y], *c0 = now[0][y], *c1 = now[1][y], *c2 = now[2][y];
  for (int x = 0; x < W; x++) { int v = 3 * c0[x] * (c0[x] - 2 * g0[x]) + 5 * c1[x] * (c1[x] - 2 * g1[x]) + 2 * c2[x] * (c2[x] - 2 * g2[x]); v = v * wt[y][x] >> 3; e[x] = v; v = v < 0 ? -v : v; m = m > v ? m : v; }
  if (m > top_e) { top_e = m; limit = 2147483647 / (m + 1); }
  int64_t s = 0; for (int x = 0; x < W; x++) Er[y][x + 1] = s += e[x];
}
/** The sums from row y on; left of column x nothing has changed. */
static void down(int y, int x0) { for (; y < H; y++) for (int x = x0 + 1; x <= W; x++) { int64_t v = E[y][x] + Er[y][x]; E[y + 1][x] = v; E32[y + 1][x] = (int32_t)v; } }
/** Everything that only changes from picture to picture. */
static void sums(void) {
  for (int y = 0; y < H; y++) { V4 r = {0, 0, 0, 0}; for (int x = 0; x < W; x++) { int w = wt[y][x]; r += (V4){goal[0][y][x] * w, goal[1][y][x] * w, goal[2][y][x] * w, w}; SUM[y + 1][x + 1] = SUM[y][x + 1] + r; } for (int x = 1; x <= W; x++) for (int c = 0; c < 4; c++) S4[c][y + 1][x] = SUM[y + 1][x][c]; }
  top_e = 0; for (int y = 0; y < H; y++) line(y); down(0, 0);
}
/** Gains of n places in row y, w x (y2 - y) large, st (1 or 2) apart. Gives the best. */
typedef int32_t U4 __attribute__((vector_size(16), aligned(4))); typedef float UF4 __attribute__((vector_size(16), aligned(4)));
static inline F4 larger(F4 a, F4 b) { V4 k = a > b; return (F4)(((V4)a & k) | ((V4)b & ~k)); }
static inline V4 four(const int32_t *p, int st) { return st == 1 ? *(const U4 *)p : __builtin_shufflevector(*(const U4 *)p, *(const U4 *)(p + 4), 0, 2, 4, 6); }
static inline float row(float *g, int y, int y2, int w, int st, int n, int x0) {
#define ROWS(A, T) const int32_t *A##0 = T[y] + x0, *A##1 = T[y2] + x0;
#define AT(A) __builtin_convertvector(four(A##1 + x + w, st) - four(A##1 + x, st) - four(A##0 + x + w, st) + four(A##0 + x, st), F4)
  ROWS(e, E32) ROWS(n, S4[3]) ROWS(a, S4[0]) ROWS(b, S4[1]) ROWS(c, S4[2])
  if (n < 4) { float m = -1e30f; for (int i = 0; i < n; i++) { int x = x0 + i * st; g[i] = gain(x, y, x + w, y2); m = g[i] > m ? g[i] : m; } return m; }
  F4 m = {-1e30f, -1e30f, -1e30f, -1e30f};
  for (int i = 0;; i = i + 8 <= n ? i + 4 : n - 4) { // the last four may be done twice in part
    int x = i * st; F4 u = AT(a), v = AT(b), z = AT(c), r = AT(e) + (3 * u * u + 5 * v * v + 2 * z * z) / AT(n) * .125f;
    *(UF4 *)(g + i) = r; m = larger(m, r); if (i + 4 >= n) break;
  }
  float a01 = m[0] > m[1] ? m[0] : m[1], a23 = m[2] > m[3] ? m[2] : m[3]; return a01 > a23 ? a01 : a23;
}
typedef struct { double g; int x, y, x2, y2; } R;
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
    int small = q->sx <= 2 && q->w * q->h <= limit;
    for (int j = b; j <= b2; j++) {
      float *g = q->g + j * q->nx; int yy = j * q->sy;
      float m = -1e30f;
      if (small) m = row(g + a, yy, yy + q->h, q->w, q->sx, a2 - a + 1, a * q->sx);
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
    R r = {q->top[j], i * q->sx, j * q->sy, i * q->sx + q->w, j * q->sy + q->h};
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
    int hit = 0; for (int k = 0; k < m; k++) if (t.x < top[k].x2 && top[k].x < t.x2 && t.y < top[k].y2 && top[k].y < t.y2) hit = 1;
    if (hit) { top[m] = top[--nt]; continue; }
    m++;
  }
  *cnt = m; return top;
}
// ---- 4 bytes a rectangle: size from a table of 16 widths x 16 heights, colour from the 256 of the scene
static const int TW[16] = {1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, W}, TH_[16] = {1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, H};
static int pal[4096][3], npal; static uint16_t near_[262144]; // near_: worked out when a colour is needed, 0: not yet
static void palette(const char *f) { static unsigned char b[12288]; FILE *g = fopen(f, "rb"); npal = fread(b, 3, 4096, g); fclose(g); for (int i = 0; i < npal; i++) for (int c = 0; c < 3; c++) pal[i][c] = b[i * 3 + c]; }
static int nearest(const int *c) {
  int k = (c[0] >> 2) << 12 | (c[1] >> 2) << 6 | c[2] >> 2; if (near_[k]) return near_[k] - 1;
  int q[3] = {(c[0] & ~3) + 2, (c[1] & ~3) + 2, (c[2] & ~3) + 2}, m = 1 << 30, b = 0;
  for (int i = 0; i < npal; i++) { int e = 0; for (int j = 0; j < 3; j++) { int d = pal[i][j] - q[j]; e += WT[j] * d * d; } if (e < m) { m = e; b = i; } }
  near_[k] = b + 1; return b;
}
static int code(const int *T, int v) { for (int i = 0; i < 16; i++) if (T[i] == v) return i; return -1; }
static R snap(R r) { // the best rectangle of a size in the table near this one
  int w = r.x2 - r.x, h = r.y2 - r.y, a = 0, b = 0; while (a < 15 && TW[a + 1] <= w) a++; while (b < 15 && TH_[b + 1] <= h) b++;
  R m = r; m.g = -1;
  for (int i = a; i <= a + 1 && i < 16; i++) for (int j = b; j <= b + 1 && j < 16; j++) { if (i == 15 && j == 15) continue; for (int e = 0; e < 4; e++) {
    int x = e & 1 ? r.x2 - TW[i] : r.x, y = e & 2 ? r.y2 - TH_[j] : r.y; if (x < 0) x = 0; if (y < 0) y = 0; if (x + TW[i] > W) x = W - TW[i]; if (y + TH_[j] > H) y = H - TH_[j];
    double g = gain(x, y, x + TW[i], y + TH_[j]); if (g > m.g) m = (R){g, x, y, x + TW[i], y + TH_[j]}; } }
  return m;
}
// cur has the exact colours the encoder means, seen the rounded ones of the file: otherwise it repairs its own rounding for ever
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
  for (int j = 0; j < 3; j++) for (int yy = y; yy < y2; yy++) { int16_t v = full[j] - 128, *p = now[j][yy]; for (int xx = x; xx < x2; xx++) p[xx] = v; }
  for (int yy = y; yy < y2; yy++) for (int xx = x; xx < x2; xx++) for (int j = 0; j < 3; j++) seen[yy][xx][j] = c[j];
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
  int calls = atoi(v[2]), K = atoi(env("K", "1")), TH = atoi(env("TH", "10")), snaps = getenv("SNAP") != 0, cut = atoi(env("CUT", "0")), lp = -1, ln = 0, FW = atoi(env("FW", "1")); double ming = atof(env("MING", "200"));
  FILE *f = fopen(v[1], "rb"), *o = fopen(v[3], "wb"), *s = argc > 4 ? fopen(v[4], "wb") : 0, *im = fopen(getenv("IMG"), "rb"); if (!f || !o || !im) return 1;
  sscanf(env("LESS", ""), "%d:%d", &lp, &ln); palette(getenv("PAL")); grids();
  // FACES: lines "picture x y x2 y2"; a mistake inside counts FW times
  static unsigned char mul[H][W], was[H][W], keep[H][W]; static int fb[20000][5]; int nf = 0;
  if (getenv("FACES")) { FILE *g = fopen(getenv("FACES"), "r"); if (!g) return 1; while (nf < 20000 && fscanf(g, "%d %d %d %d %d", fb[nf], fb[nf] + 1, fb[nf] + 2, fb[nf] + 3, fb[nf] + 4) == 5) nf++; fclose(g); }
  const size_t size = W * H * 3; fseek(f, 0, SEEK_END); int NF = ftell(f) / size; rewind(f); unsigned char *all = malloc(NF * size); if (!all || fread(all, size, NF, f) != (size_t)NF) return 1;
  { unsigned char *t = malloc(W * 3); for (size_t p = 0; p < NF * size; p += W * 3) { memcpy(t, all + p, W * 3); for (int x = 0; x < W; x++) for (int c = 0; c < 3; c++) all[p + c * W + x] = t[x * 3 + c]; } free(t); }
  if (fread(seen, 1, size, im) != size) return 1;
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) for (int c = 0; c < 3; c++) now[c][y][x] = seen[y][x][c] - 128;
  for (int fr = 0; fr < NF; fr++) {
    memset(mul, 1, sizeof mul); for (int i = 0; i < nf; i++) if (fb[i][0] == fr) for (int y = fb[i][2]; y < fb[i][4]; y++) for (int x = fb[i][1]; x < fb[i][3]; x++) mul[y][x] = FW;
    unsigned char ch[H / 16][W / 16]; memset(ch, !fr, sizeof ch);
    // a goal only moves when it is worth it: a new one makes work
    for (int y = 0; y < H; y++) {
      uint8_t len[W], new[W]; int16_t mean[3][W]; ahead(all + fr * size + y * W * 3, NF - fr, K, TH, len, mean);
#define OFF(c) (abs(mean[c][x] - goal[c][y][x]) > 2)
      for (int x = 0; x < W; x++) new[x] = !fr | OFF(0) | OFF(1) | OFF(2) | (abs(len[x] - keep[y][x]) > 3);
      for (int c = 0; c < 3; c++) for (int x = 0; x < W; x++) goal[c][y][x] = new[x] ? mean[c][x] : goal[c][y][x];
      for (int x = 0; x < W; x++) { keep[y][x] = new[x] ? len[x] : keep[y][x]; new[x] |= mul[y][x] != was[y][x]; was[y][x] = mul[y][x]; wt[y][x] = keep[y][x] * mul[y][x]; }
      for (int b = 0; b < W / 16; b++) { uint8_t any = 0; for (int x = b * 16; x < b * 16 + 16; x++) any |= new[x]; ch[y / 16][b] |= any; }
    }
    sums(); n = 0;
    if (!fr) touch(0, 0, W, H);
    else for (int y = 0; y < H / 16; y++) for (int x = 0; x < W / 16; x++) if (ch[y][x]) { int e = x; while (e < W / 16 && ch[y][e]) e++; touch(x * 16, y * 16, e * 16, y * 16 + 16); x = e; }
    int lim = calls - (fr == lp ? ln : 0) - (fr ? 0 : cut), bad = 0;
    while (n < lim) {
      int m, n0 = n; R *t = best(&m); if (!m || t[0].g < ming || bad > 40) break; int y0 = H, x0 = W; char dirty[H] = {0};
      for (int q = 0; q < m && n < lim; q++) {
        R r = t[q]; if (r.g < ming) break; if (snaps) { r = snap(r); if (r.g < ming * .5) { bad++; continue; } }
        int x = r.x, y = r.y, x2 = r.x2, y2 = r.y2, c[3], full[3]; V4 b = BOX(SUM); for (int j = 0; j < 3; j++) full[j] = c[j] = (double)b[j] / b[3] + 128.5;
        c[0] = c[0] >= 254 ? 254 : (c[0] + 1) & ~1; c[2] = c[2] >= 254 ? 254 : (c[2] + 1) & ~1;
        ci[n] = nearest(c); memcpy(c, pal[ci[n]], 12);
        t[n - n0] = r;
        put(x, y, x2, y2, c, full); if (y < y0) y0 = y; if (x < x0) x0 = x; memset(dirty + y, 1, y2 - y);
      }
      for (int y = y0; y < H; y++) if (dirty[y]) line(y);
      down(y0, x0);
      for (int q = 0; q < n - n0; q++) touch(t[q].x, t[q].y, t[q].x2, t[q].y2);
    }
    { static uint16_t o2[2 * 65536]; uint16_t k = pack(o2); fwrite(&k, 2, 1, o); fwrite(o2, 4, k, o); }
    if (s) fwrite(seen, 1, size, s);
  }
  if (s) fclose(s);
  return fclose(o) != 0;
}
