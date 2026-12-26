// Rebuild the SOL level-3 book block by block; write fills, best-price changes and one snapshot per second
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#define NT 131072
#define HS (1u << 23)
#define PM (1 << 21)
typedef struct {
  int64_t arr;
  double sz;
  int px, prev, next;
  uint8_t ask;
  uint64_t oid;
} O;
static O* P;
static int fr[PM], nf;
static uint64_t* hk;
static int* hv;
static int hd[2][NT], tl[2][NT], cnt[2][NT];
static double lq[2][NT];
static int best[2];
static long mism, nterm, unk, fifo_bad, fifo_n;
static uint32_t H(uint64_t k) {
  k *= 0x9E3779B97F4A7C15ull;
  return k >> 41;
}
static int find(uint64_t k) {
  uint32_t i = H(k) & (HS - 1);
  while (hk[i]) {
    if (hk[i] == k) return i;
    i = (i + 1) & (HS - 1);
  }
  return -1;
}
static void hins(uint64_t k, int v) {
  uint32_t i = H(k) & (HS - 1);
  while (hk[i]) i = (i + 1) & (HS - 1);
  hk[i] = k;
  hv[i] = v;
}
static void hdel(int i) {
  uint32_t j = i, k;
  for (;;) {
    hk[i] = 0;
    for (;;) {
      j = (j + 1) & (HS - 1);
      if (!hk[j]) return;
      k = H(hk[j]) & (HS - 1);
      if ((uint32_t)i <= j ? ((uint32_t)i < k && k <= j) : ((uint32_t)i < k || k <= j)) continue;
      break;
    }
    hk[i] = hk[j];
    hv[i] = hv[j];
    i = j;
  }
}
void init() {
  P = calloc(PM, sizeof(O));
  hk = calloc(HS, 8);
  hv = calloc(HS, 4);
  nf = 0;
  for (int i = PM - 1; i > 0; i--) fr[nf++] = i;
  memset(hd, 0, sizeof hd);
  memset(tl, 0, sizeof tl);
  memset(cnt, 0, sizeof cnt);
  memset(lq, 0, sizeof lq);
  best[0] = 0;
  best[1] = NT - 1;
  mism = nterm = unk = fifo_bad = fifo_n = 0;
}
static void add(uint64_t oid, int64_t arr, int px, double sz, int a) {
  if (px <= 0 || px >= NT || sz <= 0) return;
  if (find(oid) >= 0) return;
  int o = fr[--nf];
  O* x = P + o;
  x->arr = arr;
  x->sz = sz;
  x->px = px;
  x->ask = a;
  x->oid = oid;
  x->next = 0;
  x->prev = tl[a][px];
  if (tl[a][px])
    P[tl[a][px]].next = o;
  else
    hd[a][px] = o;
  tl[a][px] = o;
  cnt[a][px]++;
  lq[a][px] += sz;
  hins(oid, o);
  if (a ? px < best[1] : px > best[0]) best[a] = px;
}
static void del(int hi) {
  int o = hv[hi];
  O* x = P + o;
  int a = x->ask, p = x->px;
  if (x->prev)
    P[x->prev].next = x->next;
  else
    hd[a][p] = x->next;
  if (x->next)
    P[x->next].prev = x->prev;
  else
    tl[a][p] = x->prev;
  cnt[a][p]--;
  lq[a][p] -= x->sz;
  if (!cnt[a][p]) lq[a][p] = 0;
  hdel(hi);
  fr[nf++] = o;
  if (p == best[a] && !cnt[a][p]) {
    if (a) {
      while (best[1] < NT - 1 && !cnt[1][best[1]]) best[1]++;
    } else
      while (best[0] > 0 && !cnt[0][best[0]]) best[0]--;
  }
}
void seed(long n, uint64_t* oid, int64_t* arr, int* px, double* sz, uint8_t* a) {
  for (long i = 0; i < n; i++) add(oid[i], arr[i], px[i], sz[i], a[i]);
}
#define LV 3
#define MO 32
typedef struct {
  int bb, ba;
  float qb, qa, q5b, q5a;
  int nb, na;
} S;  // one per second
// queue lists: for side a, level l (ticks from best), up to MO oldest orders: arrival, size
void hour(long n, int64_t* ts, uint64_t* oid, int* px, double* sz, uint8_t* a, uint8_t* kind, long m, int64_t* tt,
          uint64_t* pas, int* tpx, double* tsz, uint64_t* agg,  // tb=1 aggressor buys
          int64_t t0, int ns, S* sn, int64_t* qa, float* qs, long* nfo, int64_t* farr, long* nb, int64_t* bt, int* bbb,
          int* bba, float* bqb, float* bqa, long* st) {
  long i = 0, j = 0, b = 0;
  int s = 0;
  int lb = -1, la = -1;
  while (i < n || j < m || s < ns) {
    int64_t T = INT64_MAX;
    if (i < n) T = ts[i];
    if (j < m && tt[j] < T) T = tt[j];
    while (s < ns && t0 + (int64_t)s * 1000000000LL < T) {  // state after the last block at or before this second
      S* x = sn + s;
      int B = best[0], A = best[1];
      x->bb = B;
      x->ba = A;
      x->qb = lq[0][B];
      x->qa = lq[1][A];
      x->nb = cnt[0][B];
      x->na = cnt[1][A];
      double q = 0, r = 0;
      for (int l = 0; l < 5; l++) {
        if (B - l > 0) q += lq[0][B - l];
        if (A + l < NT) r += lq[1][A + l];
      }
      x->q5b = q;
      x->q5a = r;
      for (int e = 0; e < 2; e++)
        for (int l = 0; l < LV; l++) {
          int p = e ? A + l : B - l;
          int k = 0;
          int64_t* u = qa + ((long)s * 2 + e) * LV * MO + l * MO;
          float* v = qs + ((long)s * 2 + e) * LV * MO + l * MO;
          if (p > 0 && p < NT)
            for (int o = hd[e][p]; o && k < MO; o = P[o].next, k++) {
              u[k] = P[o].arr;
              v[k] = P[o].sz;
            }
          if (k == MO) {
            double z = 0;
            for (int w = 0; w < MO - 1; w++) z += v[w];
            v[MO - 1] = lq[e][p] - z;
          }
          for (; k < MO; k++) {
            u[k] = INT64_MAX;
            v[k] = 0;
          }
        }
      s++;
    }
    if (T == INT64_MAX) break;
    long i1 = i;
    while (i1 < n && ts[i1] == T) i1++;
    long j1 = j;
    while (j1 < m && tt[j1] == T) j1++;
    for (long q = i; q < i1; q++)
      if (kind[q] == 1) add(oid[q], T, px[q], sz[q], a[q]);
    for (long q = j; q < j1; q++) {
      int h = find(pas[q]);
      if (h < 0) {
        farr[q] = -1;
        unk++;
      } else {
        O* x = P + hv[h];
        farr[q] = x->arr;
        fifo_n++;
        int o = hd[x->ask][x->px];
        if (o && P[o].arr < x->arr && P[o].sz > 1e-9) fifo_bad++;
        x->sz -= tsz[q];
        lq[x->ask][x->px] -= tsz[q];
      }
      h = find(agg[q]);
      if (h >= 0) {
        O* x = P + hv[h];
        x->sz -= tsz[q];
        lq[x->ask][x->px] -= tsz[q];
      }
    }
    for (long q = i; q < i1; q++)
      if (kind[q] != 1) {
        int h = find(oid[q]);
        if (h >= 0) {
          nterm++;
          O* x = P + hv[h];
          double e = kind[q] == 5 ? 0 : sz[q];
          if (x->sz - e > 1e-6 || e - x->sz > 1e-6) mism++;
          del(h);
        }
      }
    i = i1;
    j = j1;
    if (best[0] != lb || best[1] != la) {
      lb = best[0];
      la = best[1];
      bt[b] = T;
      bbb[b] = lb;
      bba[b] = la;
      bqb[b] = lq[0][lb];
      bqa[b] = lq[1][la];
      b++;
    }
  }
  *nb = b;
  st[0] = mism;
  st[1] = nterm;
  st[2] = unk;
  st[3] = fifo_bad;
  st[4] = fifo_n;
  st[5] = PM - 1 - nf;
}
// decode raw 54-byte records, keep resting opens (kind 1) and closing records (kind = status)
static const double PT[8] = {1, 10, 100, 1000, 1e4, 1e5, 1e6, 1e7};
static inline double DC(uint32_t x) { return (x & ((1u << 29) - 1)) / PT[x >> 29]; }
long parse(const uint8_t* r, long n, double sc, int64_t* ts, uint64_t* oid, int* px, double* sz, uint8_t* a,
           uint8_t* kind) {
  long m = 0;
  for (long i = 0; i < n; i++, r += 54) {
    uint64_t T, o;
    uint32_t p, s;
    uint8_t st = r[13];
    memcpy(&T, r, 8);
    memcpy(&p, r + 15, 4);
    memcpy(&s, r + 19, 4);
    memcpy(&o, r + 23, 8);
    uint8_t ot = r[44], tif = r[45];
    int rest = (st == 1 && ot == 0 && tif <= 1) || (st == 9 && (ot == 4 || ot == 5));
    if (!rest && (st == 1 || st == 9)) continue;
    double q = DC(p) * sc + 0.5;
    ts[m] = T;
    oid[m] = o;
    px[m] = q < 0 ? 0 : q > 131071 ? 131071 : (int)q;
    sz[m] = DC(s);
    a[m] = r[14];
    kind[m] = rest ? 1 : st;
    m++;
  }
  return m;
}

// July 2026 release: 70-byte records, accepted orders only. kind 1 = open, 9 = triggered order starting to rest,
// otherwise closing status
long parse70(const uint8_t* r, long n, double sc, int64_t* ts, uint64_t* oid, int* px, double* sz, uint8_t* a,
             uint8_t* kind) {
  long m = 0;
  for (long i = 0; i < n; i++, r += 70) {
    uint64_t T, o;
    uint32_t p, s;
    uint8_t st = r[13];
    memcpy(&T, r, 8);
    memcpy(&p, r + 15, 4);
    memcpy(&s, r + 19, 4);
    memcpy(&o, r + 23, 8);
    uint8_t ot = r[44], tif = r[45];
    int op = (st == 1 && ot == 0 && tif <= 1), tr = (st == 9 && (ot == 4 || ot == 5));
    if (!op && !tr && (st == 1 || st == 9)) continue;
    if (p == 0xFFFFFFFFu) continue;
    double z = s == 0xFFFFFFFFu ? 0 : DC(s);
    double q = DC(p) * sc + 0.5;
    ts[m] = T;
    oid[m] = o;
    px[m] = q < 0 ? 0 : q > 131071 ? 131071 : (int)q;
    sz[m] = z;
    a[m] = r[14];
    kind[m] = op ? 1 : tr ? 9 : (st == 1 || st == 9) ? 2 : st;
    m++;
  }
  return m;
}
