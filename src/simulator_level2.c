// Execution simulator: four actions, latency, exact price-time fills, two-leg cost against Binance spot
#include <stdint.h>
#include <math.h>
#include <string.h>
#include <stdlib.h>
#define LV 3
#define MO 32
typedef struct {
  int bb, ba;
  float qb, qa, q5b, q5a;
  int nb, na;
} S;
static S* sn;
static int* qa;
static float* qs;
static long N;  // seconds
static int64_t T0;
static int64_t* ft;
static int* fp;
static uint8_t* fb;
static int64_t* fa;
static long nf;
static long* fi;
static int64_t* bt;
static int *bb, *ba;
static long nb;
static long* bi;
static int64_t* st;
static double* sp;
static uint8_t* sm;
static long ns_;
static long* si;
static float *mid, *smid;
static int NZ;
static float* Z;  // market features per second (sell-favourable sign), NZ columns
static double FM = 1.5, FT = 4.5, FS = 10.0;
static int ONE = 0;
static double TK = 0.01;
void tick(double x) { TK = x; }
void oneleg(int x) { ONE = x; }
void setup(long n, int64_t t0, void* a, void* b, void* c, long nf_, void* d, void* e, void* f, void* g, void* h,
           long nb_, void* i, void* j, void* k, void* l, long nss, void* m, void* o, void* p, void* q, void* r, void* s,
           int nz, void* z) {
  N = n;
  T0 = t0;
  sn = a;
  qa = b;
  qs = c;
  nf = nf_;
  ft = d;
  fp = e;
  fb = f;
  fa = g;
  fi = h;
  nb = nb_;
  bt = i;
  bb = j;
  ba = k;
  bi = l;
  ns_ = nss;
  st = m;
  sp = o;
  sm = p;
  si = q;
  mid = r;
  smid = s;
  NZ = nz;
  Z = z;
}
void fees(double m, double t, double s) {
  FM = m;
  FT = t;
  FS = s;
}
#define SEC 1000000000LL
// 2026: a post-only order that pays a priority fee may pass orders placed in the last 400 ms. We pay none, so anything
// arriving within PRI after us counts as ahead.
static int64_t PRI = 0;
void priority(double ms) { PRI = (int64_t)(ms * 1e6); }
// first fill time of an order (side a=1 sell) at price p, arrived at ta, in (u,v]; 0 if none
static int64_t fillt(int a, int p, int64_t ta, int64_t u, int64_t v) {
  int64_t r = 0;
  long s = (u - T0) / SEC;
  if (s < 0) s = 0;
  if (s >= N) return 0;
  for (long i = fi[s]; i < nf && ft[i] <= v; i++) {
    if (ft[i] <= u) continue;
    if (fb[i] != a) continue;  // aggressor buys -> hits sells
    if (a ? fp[i] > p : fp[i] < p) {
      r = ft[i];
      break;
    }
    if (fp[i] == p && fa[i] > ta + PRI) {
      r = ft[i];
      break;
    }
  }
  int64_t lim = r ? r : v + 1;
  for (long i = bi[s]; i < nb && bt[i] < lim && bt[i] <= v; i++) {
    if (bt[i] <= u) continue;
    if (a ? bb[i] >= p : ba[i] <= p) return bt[i];
  }
  return r;
}
static void bbo(int64_t t, int* B, int* A) {
  long s = (t - T0) / SEC;
  if (s >= N) s = N - 1;
  long i = bi[s];
  if (i > 0) i--;
  while (i + 1 < nb && bt[i + 1] <= t) i++;
  *B = bb[i];
  *A = ba[i];
}
static int SPM = 0;
static double SPT = 0.01;
void spotmode(int m, double tick) {
  SPM = m;
  SPT = tick;
}
// mode 1: trade at once against the quote implied by the last trade (one-tick spread); mode 0: price of the next
// same-direction trade
static double spot(int buy, int64_t t) {
  if (SPM) {
    long s = (t - T0) / SEC;
    if (s >= N) s = N - 1;
    long i = si[s];
    while (i < ns_ && st[i] <= t) i++;
    if (i > 0) i--;
    return sm[i] ? (buy ? sp[i] + SPT : sp[i]) : (buy ? sp[i] : sp[i] - SPT);
  }
  long s = (t - T0) / SEC;
  if (s >= N) s = N - 1;
  long i = si[s];
  while (i < ns_ && (st[i] < t || sm[i] == buy)) i++;
  return i < ns_ ? sp[i] : sp[ns_ - 1];
}  // sm=1: taker sells
// cost in bp of finishing: perp price PF(ticks), spot price PS, relative to reference second s0
static double cost(int a, long s0, double PF, double PS, int maker) {
  double F = mid[s0], S = smid[s0];
  double c = ONE ? (a ? F - PF : PF - F) : (a ? (F - PF) + (PS - S) : (PF - F) + (S - PS));
  return c / S * 1e4 + (maker ? FM : FT) + FS;
}
double passive(int a, long s0, int p, int64_t T, int64_t d) { return cost(a, s0, p * TK, spot(a, T + d), 1); }
double market(int a, long s0, int64_t t) {
  int B, A;
  bbo(t, &B, &A);
  return cost(a, s0, (a ? B : A) * TK, spot(a, t), 0);
}
typedef struct {
  int on, p;
  int64_t ta;
  long sl;
  float q, V, n, q1;
  int nw;
} Y;  // q: cancellations come from behind us, q1: pro rata
// ---- level-2 view of our own queue position: only level totals, order counts and trade prints are used
static float* fz;
static int EST = 0, FL = 0;
void level2(void* z, int est, int fl) {
  fz = z;
  EST = est;
  FL = fl;
}  // EST 1: estimated queue in the state. FL 0 exact fills, 1 fills from the estimated queue, 2 any trade at our price,
   // 3 only trades through it
static void lvl(int a, int p, long s, float* V, float* n) {
  int b = a ? sn[s].ba : sn[s].bb, d = a ? p - b : b - p;
  if (d < 0) {
    *V = 0;
    *n = 0;
    return;
  }
  if (d == 0) {
    *V = a ? sn[s].qa : sn[s].qb;
    *n = a ? sn[s].na : sn[s].nb;
    return;
  }
  if (d >= LV) {
    *V = -1;
    *n = -1;
    return;
  }
  float* v = qs + ((s * 2 + a) * LV + d) * MO;
  double x = 0;
  int c = 0;
  for (int i = 0; i < MO && v[i] > 0; i++) {
    x += v[i];
    c++;
  }
  *V = x;
  *n = c;
}
static void adv(int a, Y* y, long s) {
  while (y->sl < s) {
    long k = y->sl;
    double xb = 0, xa = 0;
    for (long i = fi[k]; i < nf && ft[i] <= T0 + (k + 1) * SEC; i++)
      if (fb[i] == a && fp[i] == y->p) {
        if (y->nw && ft[i] <= y->ta)
          xb += fz[i];
        else
          xa += fz[i];
      }
    double X = xb + xa, Q[2] = {y->q - X, y->q1 - X};
    float V1, n1;
    lvl(a, y->p, k + 1, &V1, &n1);
    for (int g = 0; g < 2; g++) {
      double q = Q[g] < 0 ? 0 : Q[g];
      if (V1 >= 0) {
        if (y->V >= 0) {
          double base = y->V - X;
          if (base < 0) base = 0;
          double net = V1 - base;
          if (net < 0)
            q = base > 0 ? (g ? q * (1 + net / base) : q) : 0;
          else if (y->nw)
            q += net * (double)(y->ta - T0 - k * SEC) / SEC;
        }
        if (q > V1) q = V1;
      }
      Q[g] = q < 0 ? 0 : q;
    }
    y->q = Q[0];
    y->q1 = Q[1];
    y->V = V1;
    y->n = n1;
    y->nw = 0;
    y->sl = k + 1;
  }
}
static void born(int a, Y* y, long s) {
  y->sl = s;
  y->nw = 1;
  lvl(a, y->p, s, &y->V, &y->n);
  y->q = y->q1 = y->V < 0 ? 0 : y->V;
}
static int64_t fil(int a, Y* y, int64_t u, int64_t v) {
  if (FL == 0) return fillt(a, y->p, y->ta, u, v);
  int64_t r = 0;
  long s = (u - T0) / SEC;
  if (s < 0) s = 0;
  if (s >= N) return 0;
  int p = y->p;
  adv(a, y, s);
  double q = y->V < 0 ? 1e18 : y->q1;
  for (long i = fi[s]; i < nf && ft[i] <= v; i++) {
    if (fb[i] != a) continue;
    if (ft[i] <= u) {
      if (fp[i] == p && (q -= fz[i]) < 0) q = 0;
      continue;
    }
    if (a ? fp[i] > p : fp[i] < p) {
      r = ft[i];
      break;
    }
    if (fp[i] == p) {
      if (FL == 2) {
        r = ft[i];
        break;
      }
      if (FL == 1 && (q -= fz[i]) < -1e-6) {
        r = ft[i];
        break;
      }
    }
  }
  int64_t lim = r ? r : v + 1;
  for (long i = bi[s]; i < nb && bt[i] < lim && bt[i] <= v; i++) {
    if (bt[i] <= u) continue;
    if (a ? bb[i] >= p : ba[i] <= p) return bt[i];
  }
  return r;
}
// own-order features
#define NO 7
static int ycls(int a, long s, Y* y) {
  if (!y->on) return 0;
  int b = a ? sn[s].ba : sn[s].bb;
  return (a ? b < y->p : b > y->p) ? 2 : 1;
}
static void own(int a, long s, Y* y, float* o) {
  for (int i = 0; i < NO; i++) o[i] = 0;
  if (!y->on) return;
  int b = a ? sn[s].ba : sn[s].bb;
  int d = a ? y->p - b : b - y->p;
  double q = 0, lv = 0;
  int c = 0;
  if (EST) {
    adv(a, y, s);
    if (d >= LV) {
      q = 3000;
      c = 20;
      lv = q;
    } else if (y->V > 0) {
      q = y->q;
      lv = y->V;
    }
    double nn = lv > 0 && d < LV ? y->n * q / lv : c;
    o[0] = log1p(q);
    o[1] = lv > 0 ? q / lv : 0;
    o[2] = d > 5 ? 5 : (d < -3 ? -3 : d);
    o[3] = log1p(nn);
    o[4] = o[0] * 0.1f * (d > 0);
    long ag = s - (y->ta - T0) / SEC;
    o[5] = ag > 60 ? 60 : ag;
    o[5] *= 0.05f;
    o[6] = d >= LV ? o[0] : log1p(y->q1);
    return;
  }
  if (d >= 0 && d < LV) {
    int* u = qa + ((s * 2 + a) * LV + d) * MO;
    float* v = qs + ((s * 2 + a) * LV + d) * MO;
    long tm = (y->ta - T0) / 1000000;
    for (int i = 0; i < MO && v[i] > 0; i++) {
      lv += v[i];
      if (u[i] < tm) {
        q += v[i];
        c++;
      }
    }
  } else if (d >= LV) {
    q = 3000;
    c = 20;
    lv = q;
  }
  o[0] = log1p(q);
  o[1] = lv > 0 ? q / lv : 0;
  o[2] = d > 5 ? 5 : (d < -3 ? -3 : d);
  o[3] = log1p(c);
  o[4] = o[0] * 0.1f * (d > 0);
  long ag = s - (y->ta - T0) / SEC;
  o[5] = ag > 60 ? 60 : ag;
  o[5] *= 0.05f;
}
// actions: 0 post 1 hold 2 cancel 3 cross
// one step from second s (decision) with latency d; returns 1 if finished with *c
static int step(int a, long s, long s0, int64_t d, int act, Y* y, double* c, int* mk) {
  int64_t t = T0 + (int64_t)s * SEC, v = t + SEC, e = t + d;
  int64_t T;
  if (y->on && (T = fil(a, y, t, act == 1 ? v : e))) {
    *c = passive(a, s0, y->p, T, d);
    *mk = 1;
    return 1;
  }
  if (act == 1) return 0;
  if (act == 3) {
    *c = market(a, s0, e);
    *mk = 0;
    return 1;
  }
  y->on = 0;
  if (act == 2) return 0;
  int p = a ? sn[s].ba : sn[s].bb;
  int B, A;
  bbo(e, &B, &A);
  if (a ? p <= B : p >= A) return 0;  // post-only rejected
  y->on = 1;
  y->p = p;
  y->ta = e;
  born(a, y, s);
  if ((T = fil(a, y, e, v))) {
    *c = passive(a, s0, p, T, d);
    *mk = 1;
    return 1;
  }
  return 0;
}
// basis: linear in expanded features; phi built from market row and own features
static int NP;
static const double* TH;
static int KK;  // TH[k][cls][act][NP]
static int nm;
static int msel[64];
static int nq;
static int qsel[64][2];
static int no;
static int osel[NO];
static int inter;
static int zsel;  // configuration
static float RND[1 << 16];
void config(int nm_, int* m, int nq_, int* q, int no_, int* o, int it) {
  nm = nm_;
  memcpy(msel, m, 4 * nm);
  nq = nq_;
  memcpy(qsel, q, 8 * nq);
  no = no_;
  memcpy(osel, o, 4 * no);
  inter = it;
  NP = 1 + nm + nq + no + (it ? no * nm : 0);
}
int np_() { return NP; }
static void phi(int a, long s, Y* y, float* x) {
  int n = 0;
  x[n++] = 1;
  float* z = Z + (s * 2 + a) * NZ;
  for (int i = 0; i < nm; i++) x[n++] = z[msel[i]];
  for (int i = 0; i < nq; i++) x[n++] = z[qsel[i][0]] * z[qsel[i][1]];
  float o[NO];
  own(a, s, y, o);
  for (int i = 0; i < no; i++) x[n++] = o[osel[i]];
  if (inter)
    for (int i = 0; i < no; i++)
      for (int j = 0; j < nm; j++) x[n++] = o[osel[i]] * z[msel[j]];
}
void policy(const double* th, int K) {
  TH = th;
  KK = K;
}
static const int ALW[3][4] = {{1, 1, 0, 1}, {0, 1, 1, 1}, {1, 1, 1, 1}};
// Q is cost-to-go measured against the price at the current second
static int greedy(int k, int a, long s, Y* y, double* qv) {
  float x[512];
  phi(a, s, y, x);
  int c = ycls(a, s, y);
  double b = 1e9;
  int r = 3;
  for (int u = 0; u < 4; u++)
    if (ALW[c][u]) {
      const double* t = TH + (((long)k * 3 + c) * 4 + u) * NP;
      double q = 0;
      for (int i = 0; i < NP; i++) q += t[i] * x[i];
      if (q < b) {
        b = q;
        r = u;
      }
    }
  if (qv) *qv = b;
  return r;
}
static double shift(int a, long s0, long s1) {
  double F0 = mid[s0], F1 = mid[s1], S0 = smid[s0], S1 = smid[s1];
  return (a ? ((F0 - S0) - (F1 - S1)) : ((F1 - S1) - (F0 - S0))) / S0 * 1e4;
}  // cost vs s0 = cost vs s1 + shift
// rule policies: 0=A immediate,1=B chase,2=C imbalance(kappa), 3=RL, 4=basis rule
static double KAP = -2, KB = 1e9;
static int CI = 0, CB = 0;
void rule(double k, int ci, double kb, int cb) {
  KAP = k;
  CI = ci;
  KB = kb;
  CB = cb;
}
static int act_(int m, int k, int K, int a, long s, Y* y) {
  if (k == K) return 3;
  if (m == 0) return 3;
  int c = ycls(a, s, y);
  if (m == 3) return greedy(k, a, s, y, 0);
  float* z = Z + (s * 2 + a) * NZ;
  if (m == 2 && z[CI] < KAP) return c ? 2 : 1;
  return c == 1 ? 1 : 0;
}
void run(int m, long n, const long* s0, const uint8_t* side, int K, double dms, double* cost_, int* len, uint8_t* mk_) {
  int64_t d = (int64_t)(dms * 1e6);
  for (long i = 0; i < n; i++) {
    Y y = {0, 0, 0};
    double c = 0;
    int mk = 0, k;
    for (k = 0;; k++) {
      int u = act_(m, k, K, side[i], s0[i] + k, &y);
      if (step(side[i], s0[i] + k, s0[i], d, u, &y, &c, &mk)) break;
    }
    cost_[i] = c;
    len[i] = k;
    mk_[i] = mk;
  }
}
static uint64_t rs = 88172645463325252ull;
static double rnd() {
  rs ^= rs << 13;
  rs ^= rs >> 7;
  rs ^= rs << 17;
  return (rs >> 11) * (1.0 / 9007199254740992.0);
}
void rseed(uint64_t s) { rs = s * 2654435761ull + 88172645463325252ull; }
// collect training rows for stage k: random behaviour before s, then every action followed by the current policy
long collect(long n, const long* s_, const uint8_t* side, int k, int K, double dms, int maxpre, float* X, int* cls,
             double* C) {
  int64_t d = (int64_t)(dms * 1e6);
  long r = 0;
  for (long i = 0; i < n; i++) {
    int a = side[i];
    long s = s_[i];
    int pre = k < maxpre ? k : maxpre;
    pre = (int)(rnd() * (pre + 1));
    Y y = {0, 0, 0};
    double c;
    int mk, dead = 0;
    double ph = 0.75 + 0.24 * rnd();
    for (long w = s - pre; w < s; w++) {
      int q = ycls(a, w, &y);
      int u;
      double v = rnd();
      if (q == 0)
        u = v < 0.6 ? 0 : 1;
      else if (q == 1)
        u = v < ph ? 1 : 2;
      else
        u = v < 0.4 ? 0 : (v < 0.9 ? 1 : 2);
      if (step(a, w, w, d, u, &y, &c, &mk)) {
        dead = 1;
        break;
      }
    }
    if (dead) continue;
    int q = ycls(a, s, &y);
    cls[r] = q;
    phi(a, s, &y, X + r * NP);
    for (int u = 0; u < 4; u++) {
      double* o = C + r * 4 + u;
      *o = NAN;
      if (!ALW[q][u]) continue;
      Y w = y;
      if (step(a, s, s, d, u, &w, &c, &mk)) {
        *o = c;
        continue;
      }
      for (int j = k + 1;; j++) {
        int g = j == K ? 3 : greedy(j, a, s + j - k, &w, 0);
        if (step(a, s + j - k, s, d, g, &w, &c, &mk)) {
          *o = c;
          break;
        }
      }
    }
    r++;
  }
  return r;
}
// perfect-foresight lower bound: best over market times and over every passive price/time reachable
double low(int a, long s0, int K, double dms) {
  int64_t d = (int64_t)(dms * 1e6);
  double b = 1e9;
  for (int k = 0; k <= K; k++) {
    double c = market(a, s0, T0 + (s0 + k) * SEC + d);
    if (c < b) b = c;
  }
  for (int k = 0; k < K; k++) {
    long s = s0 + k;
    int p = a ? sn[s].ba : sn[s].bb;
    int64_t e = T0 + s * SEC + d;
    int B, A;
    bbo(e, &B, &A);
    if (a ? p <= B : p >= A) continue;
    int64_t T = fillt(a, p, e, e, T0 + (s0 + K) * SEC + d);
    if (T) {
      double c = passive(a, s0, p, T, d);
      if (c < b) b = c;
    }
  }
  return b;
}
void lowrun(long n, const long* s0, const uint8_t* side, int K, double dms, double* o) {
  for (long i = 0; i < n; i++) o[i] = low(side[i], s0[i], K, dms);
}
// check against real orders: predicted first fill for an order at price p arriving at ta, up to horizon
void predict(long n, const uint8_t* a, const int* p, const int64_t* ta, const int64_t* end, int64_t* o) {
  for (long i = 0; i < n; i++) o[i] = fillt(a[i], p[i], ta[i], ta[i], end[i]);
}
void ownfeat(long n, const uint8_t* a, const long* s, const int* p, const int64_t* ta, float* o) {
  for (long i = 0; i < n; i++) {
    Y y = {1, p[i], ta[i]};
    own(a[i], s[i], &y, o + i * NO);
  }
}

// one order per row placed at the best price in second s; true and estimated queue ahead after h seconds while the
// price is still within reach
void quecmp(long n, const uint8_t* a_, const long* s_, double dms, int h, float* tq, float* eq, uint8_t* ok) {
  int e0 = EST;
  for (long i = 0; i < n; i++) {
    int a = a_[i];
    long s = s_[i];
    Y y = {1, a ? sn[s].ba : sn[s].bb, T0 + s * SEC + (int64_t)(dms * 1e6)};
    born(a, &y, s);
    ok[i] = 0;
    int64_t e = y.ta;
    int B, A;
    bbo(e, &B, &A);
    if (a ? y.p <= B : y.p >= A) continue;
    if (fillt(a, y.p, e, e, T0 + (s + h) * SEC)) continue;
    int b = a ? sn[s + h].ba : sn[s + h].bb, d = a ? y.p - b : b - y.p;
    if (d < 0 || d >= LV) continue;
    float o[NO];
    EST = 0;
    own(a, s + h, &y, o);
    tq[i] = expm1(o[0]);
    EST = 1;
    own(a, s + h, &y, o);
    eq[i] = expm1(o[0]);
    ok[i] = 1;
  }
  EST = e0;
}
void ownfeat2(long n, const uint8_t* a, const long* s, const int* p, const int64_t* ta, const long* h, double* o) {
  for (long i = 0; i < n; i++) {
    Y y = {1, p[i], ta[i]};
    born(a[i], &y, s[i]);
    adv(a[i], &y, s[i] + h[i]);
    o[2 * i] = y.q;
    o[2 * i + 1] = y.q1;
  }
}
