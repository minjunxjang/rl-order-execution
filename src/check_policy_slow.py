"""강화학습 규칙을 따로 짠 느린 코드로 다시 실행한다"""

from paths import DATA, RESULTS, SRC

# slow, separate re-implementation of the learned rule (states, choices, fills, costs) in plain python
import sys
from book_format import *
import math

CO, DD, BK = sys.argv[1], int(sys.argv[2]), sys.argv[4]
BASE[:] = [2026, 7]
TICKS["SOL"] = 1000
TKS = TICKS[CO]
q_ = QN[CO]
n = int(sys.argv[3])
TH = np.load(f"{DATA}/jul2026/pol/test_{CO}_{BK}_500_1.npy")
PRI = 4 * 10**8
G = 10**9
D = 5 * 10**8
H = 240
f = np.load(f"{DATA}/jul2026/feat/{CO}_{DD:02d}.npz")
sn = f["sn"]
qa = f["qa"].astype("i8")
qa = np.where(qa < -1, qa + 2**32, qa)
qs = f["qs"]
ft, fp, fz, fb, fa = [f[k] for k in ("ft", "fp", "fz", "fb", "fa")]
bt, bb, ba = f["bt"], f["bb"], f["ba"]
z = np.load(f"{DATA}/jul2026/spot/{CO}_{DD:02d}.npz")
zt, zp, zq, zm = z["t"], z["p"], z["q"], z["m"]
S0 = t0(DD)
ok = f["ok"]
mid = (sn["bb"].astype(float) + sn["ba"]) / 2 / TKS
sec = S0 + np.arange(86400) * G


def lastp(k):
    t = zt[k]
    x = zp[k]
    i = np.searchsorted(t, sec, "right") - 1
    return x[np.maximum(i, 0)]


sm = (lastp(~zm) + lastp(zm)) / 2
bas = (mid - sm) / sm * 1e4


def flow(t, z, buy, s, w):
    i = np.searchsorted(t, sec[s], "right")
    j = np.searchsorted(t, sec[s] - w * G, "right")
    v = z[j:i] * q_
    b = buy[j:i].astype(bool)
    return (v[b].sum() - v[~b].sum()) / (v.sum() + 20)


rel = lambda a, b: (a - b) / max(a + b, 1e-9)


def market(s, sell):
    x = sn[s]
    sg = 1 if sell else -1
    r = lambda p, k: (p[s] / p[s - k] - 1) * 1e4
    c = lambda v: max(-15, min(15, v))
    d = mid[s - 59 : s + 1] / mid[s - 60 : s] - 1
    vol = math.log(math.sqrt(np.mean((d * 1e4) ** 2)) + 0.05)
    m = lambda w: bas[s] - bas[s - w + 1 : s + 1].mean()
    qa_, qb_ = max(x["qa"], 0) * q_, max(x["qb"], 0) * q_
    la, lb = math.log1p(qa_) / 5 - 1, math.log1p(qb_) / 5 - 1
    v = [
        sg * rel(float(x["qa"]), float(x["qb"])),
        sg * rel(float(x["na"]), float(x["nb"])),
        sg * rel(float(x["q5a"]), float(x["q5b"])),
        min(max(x["ba"] - x["bb"] - 1, 0), 5),
        sg * flow(ft, fz, fb, s, 1),
        sg * flow(ft, fz, fb, s, 5),
    ] + [
        sg * c(r(mid, 1)),
        sg * c(r(mid, 5)),
        sg * c(r(sm, 1)),
        sg * c(r(sm, 5)),
        sg * c(m(60)),
        sg * c(m(600)),
        sg * c(m(3600)),
        vol,
        sg * flow(zt, zq, ~zm, s, 1),
        sg * flow(zt, zq, ~zm, s, 5),
        (la if sell else lb),
        (lb if sell else la),
    ]
    return np.array(v, float)


def own(s, sell, o):
    if o is None:
        return 0, np.zeros(5)
    b = sn["ba"][s] if sell else sn["bb"][s]
    d = (o[0] - b) if sell else (b - o[0])
    cls = 2 if d > 0 else 1
    q = l = c = 0.0
    if 0 <= d < 3:
        a = qa[s, int(sell), d]
        w = qs[s, int(sell), d] * q_
        t = (o[1] - t0(1)) // 10**6
        for i in range(32):
            if w[i] <= 0:
                break
            l += w[i]
            if a[i] < t:
                q += w[i]
                c += 1
    elif d >= 3:
        q = l = 3000.0
        c = 20
    lq = math.log1p(q)
    return cls, np.array([lq, q / l if l > 0 else 0, max(-3, min(5, d)), math.log1p(c), lq * 0.1 * (d > 0)])


def book(t):
    i = np.searchsorted(bt, t, "right") - 1
    return bb[i], ba[i]


def fill(o, u, v, sell):
    i, j = np.searchsorted(ft, [u, v], "right")
    k = slice(i, j)
    x = (fb[k].astype(bool) == sell) & (
        ((fp[k] > o[0]) if sell else (fp[k] < o[0])) | ((fp[k] == o[0]) & (fa[k] > o[1] + PRI))
    )
    T = [ft[k][x][0]] if x.any() else []
    i, j = np.searchsorted(bt, [u, v], "right")
    y = (bb[i:j] >= o[0]) if sell else (ba[i:j] <= o[0])
    T += [bt[i:j][y][0]] if y.any() else []
    return min(T) if T else None


def spot(t, buy):
    i = np.searchsorted(zt, t, "right") - 1
    return (zp[i] + 0.01 if buy else zp[i]) if zm[i] else (zp[i] if buy else zp[i] - 0.01)


AL = {0: (0, 1, 3), 1: (1, 2, 3), 2: (0, 1, 2, 3)}


def ep(s0, sell):
    sg = 1 if sell else -1
    o = None
    ref = mid[s0]
    S = sm[s0]
    for k in range(H + 1):
        s = s0 + k
        now = sec[s]
        cls, ow = own(s, sell, o)
        u = 3
        if k < H:
            m = market(s, sell)
            x = np.concatenate([[1], m, ow, np.outer(ow, m).ravel()])
            Q = {a: TH[k, cls, a] @ x for a in AL[cls]}
            u = min(Q, key=Q.get)
        if o is not None:
            T = fill(o, now, now + (G if u == 1 else D), sell)
            if T is not None:
                return sg * ((ref - o[0] / TKS) + (spot(T + D, sell) - S)) / S * 1e4 + 11.5
        if u == 1:
            continue
        B, A = book(now + D)
        if u == 3:
            return sg * ((ref - (B if sell else A) / TKS) + (spot(now + D, sell) - S)) / S * 1e4 + 14.5
        o = None
        if u == 0:
            p = int(sn["ba"][s] if sell else sn["bb"][s])
            if (p > B) if sell else (p < A):
                o = (p, now + D)
                T = fill(o, now + D, now + G, sell)
                if T is not None:
                    return sg * ((ref - o[0] / TKS) + (spot(T + D, sell) - S)) / S * 1e4 + 11.5


rng = np.random.default_rng(3)
s = rng.choice([x for x in range(3700, 86000, 60) if ok[x - 60 : x + 250].all()], n)
a = rng.integers(0, 2, n)
x = np.array([ep(int(i), bool(j)) for i, j in zip(s, a)])
from walk_forward import *

K = setup(CO, "jul", [DD])
cfg(ALL, OWN)
y = evalp(TH, s, a, H, 500.0)[0]
d = np.abs(x - y)
print(
    CO,
    DD,
    "episodes",
    n,
    "same within 0.01bp: %d" % (d < 0.01).sum(),
    "mean slow %.4f fast %.4f" % (x.mean(), y.mean()),
)
