// The best rectangles for one picture of a cell, each of any size, one after the other (the largest sum in a matrix, per colour).
// best(w, h, n colours, err: n x h x w error each colour would leave, now: h x w error that is there, most, least gain, out: most x 5) -> how many; now is brought up to date
#include <string.h>
#include <stdlib.h>
typedef struct { float g; int x, y, x2, y2, old; } R;
static R find(int w, int h, const float *e, const float *now) {
  R b = {0}; float *c = malloc(sizeof(float) * w * h), *s = malloc(sizeof(float) * w); char *any = calloc(h, 1);
  int x0 = w, x1 = 0; for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { float v = now[y * w + x] - e[y * w + x]; c[y * w + x] = v; if (v > 0) { any[y] = 1; if (x < x0) x0 = x; if (x + 1 > x1) x1 = x + 1; } }
  for (int y = 0; y < h; y++) { if (!any[y]) continue; memset(s, 0, sizeof(float) * w);
    for (int z = y; z < h; z++) { const float *r = c + z * w; for (int x = x0; x < x1; x++) s[x] += r[x]; if (!any[z]) continue;
      float m = 0; int a = x0; for (int x = x0; x < x1; x++) { m += s[x]; if (m <= 0) { m = 0; a = x + 1; } else if (m > b.g) b = (R){m, a, y, x + 1, z + 1, 0}; } } }
  free(c); free(s); free(any); return b;
}
int best(int w, int h, int n, const float *err, float *now, int most, float least, int *out) {
  R *q = malloc(sizeof(R) * n); for (int k = 0; k < n; k++) q[k] = find(w, h, err + (size_t)k * w * h, now);
  int got = 0; while (got < most) {
    int k; for (;;) { k = 0; for (int j = 1; j < n; j++) if (q[j].g > q[k].g) k = j; if (!q[k].old) break; q[k] = find(w, h, err + (size_t)k * w * h, now); }
    R r = q[k]; if (r.g < least) break; for (int y = r.y; y < r.y2; y++) memcpy(now + y * w + r.x, err + (size_t)k * w * h + y * w + r.x, sizeof(float) * (r.x2 - r.x));
    int *o = out + got++ * 5; o[0] = r.x; o[1] = r.y; o[2] = r.x2; o[3] = r.y2; o[4] = k; for (int j = 0; j < n; j++) q[j].old = 1;
  }
  free(q); return got;
}
