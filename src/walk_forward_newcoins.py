"""새 코인 시험. 인자: 코인 시험시작 시험끝"""

from paths import DATA, RESULTS, SRC

# the July test repeated on five coins never used before: ten days of training, next five days, same settings
import sys
from walk_forward import *
from newcoin_settings import *
import gc


def setupx(coin, days):
    use_x(coin)
    L.priority(f8(400.0))
    K = load(days, coin=coin, leg=f"{DATA}/newcoins/spot/")
    L.oneleg(C.c_int(0))
    L.spotmode(C.c_int(1), f8(SPOTTICK[coin]))
    L.fees(f8(1.5), f8(4.5), f8(10.0))
    K["ok"][:] = np.concatenate([np.load(f"{DATA}/jul2026/feat/BTC_{d:02d}.npz")["ok"] for d in days])
    return K  # recording gaps hit the whole exchange at once, so BTC, which has records in every block, marks them


def jobx(a):
    d, sd, n = a
    NP = cfg(ALL, OWN)
    return (d, sd), train2(K, NP, n=n, H=H, d=d, BL=B2, seed=sd)


def go(coin, a, b, DL=(500.0, 900.0), n=1500000):
    global K
    K = setupx(coin, list(range(a - 10, a)))
    st = starts(K, 20, H + 10)
    rules = {d: pick_c(st, d) for d in DL}
    with mp.Pool(2) as P:
        R = dict(P.map(jobx, [(d, 1, n) for d in DL], chunksize=1))
    K = None
    KEEP.clear()
    gc.collect()
    dt_ = [a - 1] + list(range(a, b + 1))
    K = setupx(coin, dt_)
    dn = np.arange(K["N"]) // 86400 + dt_[0]
    s = starts(K, 60, H + 10)
    s = s[dn[s] >= a]
    S = np.concatenate([s, s])
    A = np.repeat([1, 0], len(s))
    m = len(s)
    rt = lambda c: c[:m] + c[m:]
    o = dict(s=s, day=dn[s], sec=s % 86400)
    for d in DL:
        k = int(d)
        x, _, _ = run(0, S, A, H, d)
        o[f"A{k}"] = rt(x)
        x, _, mk = run(1, S, A, H, d)
        o[f"B{k}"], o[f"mB{k}"] = rt(x), rt(mk.astype(float))
        _, f, kap = rules[d]
        L.rule(f8(kap), C.c_int(ZN.index(f)), f8(1e9), C.c_int(0))
        x, _, mk = run(2, S, A, H, d)
        o[f"C{k}"], o[f"mC{k}"] = rt(x), rt(mk.astype(float))
        o[f"rule{k}"] = np.array([ZN.index(f), kap])
        cfg(ALL, OWN)
        th = R[(d, 1)].mean(0)
        np.save(f"{DATA}/newcoins/pol/{coin}_{a}_{k}.npy", th)
        x, _, mk = evalp(th, S, A, H, d)
        o[f"R{k}"], o[f"mR{k}"] = rt(x), rt(mk.astype(float))
        o[f"T{k}"] = rt(evalp(np.load(f"{DATA}/jul2026/pol/test_SOL_{a}_{k}_1.npy"), S, A, H, d)[0])
    np.savez(f"{DATA}/newcoins/out/{coin}_{a}.npz", **o)


if __name__ == "__main__":
    t = time.time()
    go(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
    print(sys.argv[1], sys.argv[2], "saved %.0fs" % (time.time() - t), flush=True)
