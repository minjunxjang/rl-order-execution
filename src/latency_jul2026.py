"""지연 민감도, 2026년 7월"""

from paths import DATA, RESULTS, SRC

# execution cost against latency: July 2026, same windows and settings as the test. 500 and 900 ms are taken from the test itself.
import sys
from latency_dec2025 import *

NEW = (200.0, 1200.0, 1500.0)


def jobl2(a):
    d, sd, n = a
    NP = cfg(ALL, OWN)
    return (d, sd), train2(K, NP, n=n, H=H, d=d, BL=B2, seed=sd)


def ev(coin, a, b):
    global K
    dt_ = [a - 1] + list(range(a, b + 1))
    K = setup(coin, "jul", dt_)
    dn = np.arange(K["N"]) // 86400 + dt_[0]
    s = starts(K, 60, H + 10)
    s = s[np.isin(dn[s], list(range(a, b + 1)))]
    S = np.concatenate([s, s])
    A = np.repeat([1, 0], len(s))
    cfg(ALL, OWN)
    return s, dn, S, A


def blkj(coin, a, b, n=1500000, pool=2):
    global K
    import gc

    K = setup(coin, "jul", list(range(a - 10, a)))
    st = starts(K, 20, H + 10)
    rules = {d: pick_c(st, d) for d in NEW}
    with mp.Pool(pool) as P:
        R = dict(P.imap(jobl2, [(d, 1, n) for d in NEW], chunksize=1))
    K = None
    KEEP.clear()
    gc.collect()
    s, dn, S, A = ev(coin, a, b)
    m = len(s)
    rt = lambda c: c[:m] + c[m:]
    o = dict(s=s, day=dn[s], sec=s % 86400)
    P5 = np.load(f"{DATA}/jul2026/pol/test_{coin}_{a}_500_1.npy")
    for d in DL:
        k = int(d)
        o[f"X{k}"] = rt(evalp(P5, S, A, H, d)[0])
        if d not in NEW:
            continue
        o[f"A{k}"] = rt(run(0, S, A, H, d)[0])
        o[f"B{k}"] = rt(run(1, S, A, H, d)[0])
        _, f, kap = rules[d]
        L.rule(f8(kap), C.c_int(ZN.index(f)), f8(1e9), C.c_int(0))
        o[f"C{k}"] = rt(run(2, S, A, H, d)[0])
        o[f"rule{k}"] = np.array([ZN.index(f), kap])
        t = R[(d, 1)].mean(0)
        np.save(f"{DATA}/jul2026/lat/polj_{coin}_{a}_{k}.npy", t)
        c, _, mk = evalp(t, S, A, H, d)
        o[f"R{k}"], o[f"mR{k}"] = rt(c), rt(mk.astype(float))
    np.savez(f"{DATA}/jul2026/lat/jul_{coin}_{a}.npz", **o)
    return o


if __name__ == "__main__":
    co, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    if len(sys.argv) > 4:  # reproduce the saved test costs with this simulator
        z = np.load(f"{DATA}/jul2026/out/test_{co}_{a}.npz")
        s, dn, S, A = ev(co, a, b)
        m = len(s)
        rt = lambda c: c[:m] + c[m:]
        for d in (500, 900):
            print(
                co,
                a,
                d,
                "same starts",
                np.array_equal(s, z["s"]),
                "B",
                abs(rt(run(1, S, A, H, float(d))[0]) - z[f"B{d}"]).max(),
                "R",
                abs(
                    np.mean(
                        [
                            rt(evalp(np.load(f"{DATA}/jul2026/pol/test_{co}_{a}_{d}_{q}.npy"), S, A, H, float(d))[0])
                            for q in (1, 2)
                        ],
                        0,
                    )
                    - z[f"R{d}"]
                ).max(),
            )
    else:
        t = time.time()
        o = blkj(co, a, b)
        print(co, a, "done %.0fs" % (time.time() - t), flush=True)
