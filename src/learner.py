"""강화학습: 마감부터 거꾸로 비용을 선형 회귀로 배운다"""

import sys
from environment import *
import time

ON = ["logq", "frac", "dist", "logc", "qxbehind", "age"]


def cfg(mk, own, quad=(), inter=1):
    m = np.array([ZN.index(x) for x in mk] + [0], "i4")
    q = np.array([[ZN.index(a), ZN.index(b)] for a, b in quad] + [[0, 0]], "i4")
    o = np.array([ON.index(x) for x in own] + [0], "i4")
    L.config(C.c_int(len(mk)), p(m), C.c_int(len(quad)), p(q), C.c_int(len(own)), p(o), C.c_int(inter))
    return L.np_()


def fit(X, cls, Y, NP, lam=1e-3):
    T = np.zeros((3, 4, NP))
    for c in range(3):
        r = cls == c
        for u in range(4):
            if (c, u) in ((0, 2), (1, 0)):
                continue
            x = X[r]
            y = Y[r, u]
            if len(x) < 5 * NP:
                T[c, u, 0] = y.mean() if len(y) else 0
                continue
            m = x.mean(0)
            s = x.std(0)
            m[0] = 0
            s[0] = 1
            s[s < 1e-9] = 1
            z = (x - m) / s
            G = z.T @ z / len(z)
            G[np.diag_indices(NP)] += lam
            G[0, 0] -= lam
            b = np.linalg.solve(G, z.T @ y / len(z))
            w = b / s
            w[0] = b[0] - (b[1:] * m[1:] / s[1:]).sum()
            T[c, u] = w
    return T


def train(K, NP, H=60, d=500.0, n=60000, maxpre=30, seed=1, verbose=0, folds=2):
    rng = np.random.default_rng(seed)
    L.rseed(C.c_uint64(seed))
    day = np.arange(K["N"]) // 86400
    ok = K["ok"]
    c = np.concatenate([[0], np.cumsum(~ok)])
    s = np.arange(3700, K["N"] - H - 70)
    good = s[(c[s + H + 3] - c[s - maxpre - 1]) == 0]
    pool = [good[day[good] % folds == f] for f in range(folds)]
    TH = np.zeros((folds, H, 3, 4, NP))
    X = np.zeros((n, NP), "f4")
    cl = np.zeros(n, "i4")
    Y = np.zeros((n, 4))
    t = time.time()
    for k in range(H - 1, -1, -1):
        new = []
        for f in range(folds):
            th = TH[1 - f] if folds == 2 else TH[0]
            th = np.ascontiguousarray(th)
            L.policy(p(th), C.c_int(H))
            ss = rng.choice(pool[f], n).astype("i8")
            a = rng.integers(0, 2, n).astype("u1")
            r = L.collect(l(n), p(ss), p(a), C.c_int(k), C.c_int(H), f8(d), C.c_int(maxpre), p(X), p(cl), p(Y))
            new.append(fit(X[:r].astype("f8"), cl[:r], Y[:r], NP))
        for f in range(folds):
            TH[f, k] = new[f]
        if verbose and k % 10 == 0:
            print("stage", k, "rows", r, np.bincount(cl[:r], minlength=3), "%.0fs" % (time.time() - t), flush=True)
    return TH


def evalp(th, S, A, H=60, d=500.0):
    th = np.ascontiguousarray(th)
    L.policy(p(th), C.c_int(H))
    return run(3, S, A, H, d)


def summ(x, b, blk):
    d = x - b
    m = np.array([d[blk == i].mean() for i in np.unique(blk)])
    return d.mean(), m.std(ddof=1) / np.sqrt(len(m))


BL = [(1, 1), (2, 2), (3, 4), (5, 7), (8, 12), (13, 20), (21, 60)]


def train2(K, NP, H=60, d=500.0, n=300000, maxpre=30, seed=1, passes=1, verbose=0, BL=BL, lam=1e-4):
    """backward over blocks of remaining time; inside a block the coefficients are shared"""
    rng = np.random.default_rng(seed)
    L.rseed(C.c_uint64(seed))
    day = np.arange(K["N"]) // 86400
    ok = K["ok"]
    c = np.concatenate([[0], np.cumsum(~ok)])
    s = np.arange(3700, K["N"] - H - 70)
    good = s[(c[s + H + 3] - c[s - maxpre - 1]) == 0]
    pool = [good[day[good] % 2 == f] for f in (0, 1)]
    TH = np.zeros((2, H, 3, 4, NP))
    t = time.time()
    BB = [(a, min(b, H)) for a, b in BL if a <= H]
    BB[-1] = (BB[-1][0], H)
    for r1, r2 in BB:
        ks = np.unique(np.linspace(r1, r2, min(6, r2 - r1 + 1)).round().astype(int))
        m = n // len(ks)
        X = np.zeros((m, NP), "f4")
        cl = np.zeros(m, "i4")
        Y = np.zeros((m, 4))
        if r1 > 1:
            TH[:, H - r2 : H - r1 + 1] = TH[:, H - r1 + 1][:, None]
        for ps in range(passes if r2 > r1 else 1):
            new = []
            for f in (0, 1):
                th = np.ascontiguousarray(TH[1 - f])
                L.policy(p(th), C.c_int(H))
                G = np.zeros((3, 4, NP, NP))
                B = np.zeros((3, 4, NP))
                cnt = np.zeros(3)
                for r in ks:
                    ss = rng.choice(pool[f], m).astype("i8")
                    a = rng.integers(0, 2, m).astype("u1")
                    q = L.collect(
                        l(m), p(ss), p(a), C.c_int(int(H - r)), C.c_int(H), f8(d), C.c_int(maxpre), p(X), p(cl), p(Y)
                    )
                    for c_ in range(3):
                        w = cl[:q] == c_
                        if not w.any():
                            continue
                        x = X[:q][w].astype("f8")
                        g = x.T @ x
                        cnt[c_] += len(x)
                        for u in range(4):
                            if (c_, u) not in ((0, 2), (1, 0)):
                                G[c_, u] += g
                                B[c_, u] += x.T @ Y[:q][w, u]
                T = np.zeros((3, 4, NP))
                for c_ in range(3):
                    for u in range(4):
                        if (c_, u) in ((0, 2), (1, 0)) or cnt[c_] < 10 * NP:
                            continue
                        g = G[c_, u] / cnt[c_]
                        s = np.sqrt(np.maximum(np.diag(g), 1e-12))
                        gg = g / s / s[:, None]
                        gg[np.diag_indices(NP)] += lam
                        T[c_, u] = np.linalg.solve(gg, B[c_, u] / cnt[c_] / s) / s
                new.append(T)
            for f in (0, 1):
                TH[f, H - r2 : H - r1 + 1] = new[f]
        if verbose:
            print("remaining", r1, r2, cnt.astype(int), "%.0fs" % (time.time() - t), flush=True)
    return TH
