"""복원한 호가창을 모의실험기에 올리고 상태 변수를 만든다"""

from paths import DATA, RESULTS, SRC
import sys
import paths
from book_format import *

L = C.CDLL(paths.SIMULATOR)
p = lambda x: x.ctypes.data_as(C.c_void_p)
l = C.c_long
f8 = C.c_double
L.low.restype = L.passive.restype = L.market.restype = f8
L.collect.restype = l
ZN = [
    "imb",
    "cnt",
    "dep5",
    "spr",
    "flow1",
    "flow5",
    "pret1",
    "pret5",
    "sret1",
    "sret5",
    "bas60",
    "bas600",
    "bas3600",
    "vol60",
    "sflow1",
    "sflow5",
    "noise",
    "lown",
    "lopp",
]
KEEP = {}


def roll(x, n):
    c = np.concatenate([[0], np.cumsum(x, dtype="f8")])
    i = np.arange(len(x)) + 1
    j = np.maximum(i - n, 0)
    return (c[i] - c[j]) / (i - j)


LEG = f"{DATA}/dec2025/spot/"
FEAT = [f"{DATA}/dec2025/feat/"]


def use_july(coin):
    BASE[:] = [2026, 7]
    FEAT[0] = f"{DATA}/jul2026/feat/"
    TICKS["SOL"] = 1000  # SOL trades below 100 dollars in July 2026: tick 0.001


def load(days, coin="SOL", leg=None):
    KEEP.clear()
    D = [np.load(f"{FEAT[0]}{coin}_{d:02d}.npz") for d in days]
    cat = lambda k: np.concatenate([z[k] for z in D])
    sn = cat("sn")
    qn = QN[coin]
    L.tick(f8(1 / TICKS[coin]))
    for k in ("qb", "qa", "q5b", "q5a"):
        sn[k] = np.maximum(sn[k], 0) * qn
    ok = cat("ok")
    T0 = t0(days[0])
    N = len(sn)
    sec = T0 + np.arange(N + 1) * 10**9
    off = (T0 - t0(1)) // 10**6
    q = []
    for z in D:  # arrival times were stored in 32 bits and wrap after 24.86 days
        x = z["qa"].astype("i8")
        x[x < -1] += 2**32
        x -= off
        q.append(np.clip(x, -1, 2**31 - 1).astype("i4"))
        del x
    qa = np.concatenate(q)
    del q
    qs = cat("qs") * np.float32(qn)
    ft, fp, fz, fb, fa = [cat(k) for k in ("ft", "fp", "fz", "fb", "fa")]
    fz = fz * qn
    bt, bb, ba = [cat(k) for k in ("bt", "bb", "ba")]
    del D
    S = [np.load(f"{leg or LEG}{coin}_{d:02d}.npz") for d in days]
    st, sp, sq, sm = [np.concatenate([z[k] for z in S]) for k in "tpqm"]
    sq = sq * np.float32(qn)
    fi = np.searchsorted(ft, sec, "right")
    bi = np.searchsorted(bt, sec, "right")
    si = np.searchsorted(st, sec, "left")

    # spot reference: midpoint of the last taker-buy and last taker-sell prices
    def last(k):
        t = st[k]
        x = sp[k]
        i = np.searchsorted(t, sec[:-1], "right") - 1
        return x[np.maximum(i, 0)]

    sb, ss = last(~sm), last(sm)
    smid = (sb + ss) / 2
    mid = (sn["bb"] + sn["ba"]) * (0.5 / TICKS[coin])

    def flow(t, z, b, n):
        s = np.where(b, z, -z).astype("f8")
        c = np.concatenate([[0], np.cumsum(s)])
        a = np.concatenate([[0], np.cumsum(z, dtype="f8")])
        i = np.searchsorted(t, sec[:-1], "right")
        j = np.searchsorted(t, sec[:-1] - n * 10**9, "right")
        return (c[i] - c[j]) / (a[i] - a[j] + 20)

    lag = lambda x, n: np.concatenate([np.repeat(x[0], n), x[:-n]])
    bas = (mid - smid) / smid * 1e4
    r1 = (mid / lag(mid, 1) - 1) * 1e4
    v = np.sqrt(np.maximum(roll(r1**2, 60), 0))
    q = sn
    im = lambda a, b: ((a - b) / np.maximum(a + b, 1e-9)).clip(-1, 1)
    c = [
        im(q["qa"], q["qb"]),
        im(q["na"].astype("f8"), q["nb"]),
        im(q["q5a"], q["q5b"]),
        None,
        flow(ft, fz, fb.astype(bool), 1),
        flow(ft, fz, fb.astype(bool), 5),
        r1,
        (mid / lag(mid, 5) - 1) * 1e4,
        (smid / lag(smid, 1) - 1) * 1e4,
        (smid / lag(smid, 5) - 1) * 1e4,
        bas - roll(bas, 60),
        bas - roll(bas, 600),
        bas - roll(bas, 3600),
        None,
        flow(st, sq, ~sm, 1),
        flow(st, sq, ~sm, 5),
        np.random.default_rng(days[0]).standard_normal(N),
        None,
        None,
    ]
    Z = np.zeros((N, 2, len(c)), "f4")
    for i, x in enumerate(c):
        if x is not None:
            x = np.clip(x, -15, 15)
            Z[:, 1, i] = x
            Z[:, 0, i] = -x
    s = np.clip(sn["ba"] - sn["bb"] - 1, 0, 5)
    Z[:, :, 3] = s[:, None]
    Z[:, :, 13] = np.log(v + 0.05)[:, None]
    a, b = np.log1p(sn["qa"]) / 5 - 1, np.log1p(sn["qb"]) / 5 - 1
    Z[:, 1, 17] = a
    Z[:, 0, 17] = b
    Z[:, 1, 18] = b
    Z[:, 0, 18] = a
    KEEP.clear()
    KEEP.update(
        sn=sn.copy(),
        qa=qa.copy(),
        qs=qs,
        ft=ft,
        fp=fp.astype("i4"),
        fb=fb.astype("u1"),
        fa=fa,
        fi=fi,
        bt=bt,
        bb=bb,
        ba=ba,
        bi=bi,
        st=st,
        sp=sp,
        sm=sm.astype("u1"),
        si=si,
        mid=mid.astype("f4").copy(),
        smid=smid.astype("f4").copy(),
        Z=Z,
        ok=ok,
        T0=T0,
        N=N,
        bas=bas,
    )
    K = KEEP
    L.setup(
        l(N),
        C.c_int64(T0),
        p(K["sn"]),
        p(K["qa"]),
        p(K["qs"]),
        l(len(ft)),
        p(ft),
        p(K["fp"]),
        p(K["fb"]),
        p(fa),
        p(fi),
        l(len(bt)),
        p(bt),
        p(bb),
        p(ba),
        p(bi),
        l(len(st)),
        p(st),
        p(sp),
        p(K["sm"]),
        p(si),
        p(K["mid"]),
        p(K["smid"]),
        C.c_int(len(c)),
        p(Z),
    )
    return K


def starts(K, every, H, off=0):
    s = np.arange(3600 + off, K["N"] - H - 5, every)
    ok = K["ok"]
    c = np.concatenate([[0], np.cumsum(~ok)])
    s = s[(c[s + H + 3] - c[s - 1]) == 0]
    return s


def run(m, s, a, H=60, d=500.0):
    n = len(s)
    c = np.zeros(n)
    k = np.zeros(n, "i4")
    mk = np.zeros(n, "u1")
    s = s.astype("i8").copy()
    a = a.astype("u1").copy()
    L.run(C.c_int(m), l(n), p(s), p(a), C.c_int(H), f8(d), p(c), p(k), p(mk))
    return c, k, mk
