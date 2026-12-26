"""레벨3 순번 정보를 빼고 학습했을 때의 비교"""

from paths import DATA, RESULTS, SRC

# how much of the gain needs level-3 queue information? same training and evaluation as roll.py, different own-order state
import sys
import paths

paths.SIMULATOR = paths.SRC + "/simulator_level2.so"
from walk_forward import *

ON.append("logq1")
VAR = dict(
    R=(OWN, 0, 0), E=(OWN + ["age", "logq1"], 1, 0), N=(["dist", "age"], 0, 0), W=(OWN + ["age", "logq1"], 1, 1)
)  # own state, estimated queue?, fills used in training
FZ = [None]


def l2(est, fl):
    L.level2(p(FZ[0]), C.c_int(est), C.c_int(fl))


def setup2(coin, days):
    K = setup(coin, "dec", days)
    FZ[0] = np.concatenate([np.load(f"{FEAT[0]}{coin}_{d:02d}.npz")["fz"] for d in days]).astype("f4") * np.float32(
        QN[coin]
    )
    assert len(FZ[0]) == len(K["ft"])
    l2(0, 0)
    return K


def jobv(a):
    v, sd, n = a
    own, e, fl = VAR[v]
    NP = cfg(ALL, own)
    l2(e, fl)
    t = time.time()
    th = train2(K, NP, n=n, H=H, d=500.0, BL=B2, seed=sd)
    return (v, sd), th, time.time() - t


def blockv(coin, train, test, vs="RENW", seeds=(1, 2), n=1500000, pool=2):
    global K
    import gc

    K = setup2(coin, train)
    J = [(v, sd, n) for sd in seeds for v in vs]
    R = {}
    with mp.Pool(pool) as P:
        for k, th, t in P.imap(jobv, J, chunksize=1):
            R[k] = th
            print(coin, test[0], k, "%.0fs" % t, flush=True)
    K = None
    KEEP.clear()
    gc.collect()
    dt_ = [test[0] - 1] + list(test)
    K = setup2(coin, dt_)
    dn = np.arange(K["N"]) // 86400 + dt_[0]
    s = starts(K, 60, H + 10)
    s = s[np.isin(dn[s], test)]
    S = np.concatenate([s, s])
    A = np.repeat([1, 0], len(s))
    m = len(s)
    rt = lambda c: c[:m] + c[m:]
    o = dict(s=s, day=dn[s], sec=s % 86400)
    for fl in range(4):
        l2(0, fl)
        c, w, k = run(1, S, A, H, 500.0)
        o[f"B_{fl}"], o[f"mB_{fl}"], o[f"wB_{fl}"] = rt(c), rt(k.astype(float)), rt(w)
    l2(0, 0)
    o["A"] = rt(run(0, S, A, H, 500.0)[0])
    for (v, sd), th in R.items():
        own, e, fl = VAR[v]
        cfg(ALL, own)
        t = th.mean(0)
        np.save(f"{DATA}/jul2026/l2/pol_{v}_{coin}_{test[0]}_{sd}.npy", t)
        for f in ((0, 1) if v == "W" else (0,)):
            l2(e, f)
            c, w, k = evalp(t, S, A, H, 500.0)
            o[f"{v}{sd}_{f}"], o[f"m{v}{sd}_{f}"] = rt(c), rt(k.astype(float))
    np.savez(f"{DATA}/jul2026/l2/{coin}_{test[0]}.npz", **o)
    return o


if __name__ == "__main__":
    co, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    o = blockv(
        co,
        list(range(a - 10, a)),
        list(range(a, b + 1)),
        *(sys.argv[4:5] or ["RENW"]),
        seeds=tuple(int(x) for x in (sys.argv[5] if len(sys.argv) > 5 else "1,2").split(",")),
    )
    print(co, a, {k: round(float(v.mean()), 3) for k, v in o.items() if k not in ("s", "day", "sec")}, flush=True)
