"""직전 며칠로 배우고 다음 며칠로 평가한다 (비교 방법 A, B, C 포함)"""

from paths import DATA, RESULTS, SRC

# train on one window of days, evaluate on the days that follow. Two legs: Hyperliquid perpetual by the policy, Binance spot at once at the implied quote.
import sys
from policy_settings import *
import json

H = 240
GR = {"imb": (-0.95, -0.8, -0.6, -0.4, -0.2), "bas60": (-1, -0.6, -0.4, -0.2, 0, 0.2), "sret5": (-3, -1.5, -0.5, 0)}


def setup(coin, mon, days, fees=(1.5, 4.5, 10.0)):
    if mon == "jul":
        use_july(coin)
        L.priority(f8(400.0))
        leg = f"{DATA}/jul2026/spot/"
    else:
        leg = f"{DATA}/dec2025/spot/"
    K = load(days, coin=coin, leg=leg)
    L.oneleg(C.c_int(0))
    L.spotmode(C.c_int(1), f8(0.01))
    L.fees(*[f8(x) for x in fees])
    return K


def jobr(a):
    d, sd, n = a
    NP = cfg(ALL, OWN)
    return (d, sd), train2(K, NP, n=n, H=H, d=d, BL=B2, seed=sd)


def pick_c(s, d):
    S = np.concatenate([s, s])
    A = np.repeat([1, 0], len(s))
    best = None
    for f, G_ in GR.items():
        for kap in G_:
            L.rule(f8(kap), C.c_int(ZN.index(f)), f8(1e9), C.c_int(0))
            m = 2 * run(2, S, A, H, d)[0].mean()
            if best is None or m < best[0]:
                best = (m, f, kap)
    return best


def block(
    coin,
    mon,
    train,
    test,
    delays=(500.0, 900.0),
    seeds=(1, 2),
    n=1500000,
    every=60,
    tag="x",
    fees=(1.5, 4.5, 10.0),
    pool=2,
):
    global K
    import gc

    d0 = train[0]
    K = setup(coin, mon, train, fees)
    st = starts(K, 20, H + 10)
    rules = {d: pick_c(st, d) for d in delays}
    J = [(d, sd, n) for sd in seeds for d in delays]
    if pool > 1:
        with mp.Pool(pool) as P:
            R = dict(P.map(jobr, J, chunksize=1))
    else:
        R = dict(jobr(j) for j in J)
    K = None
    KEEP.clear()
    gc.collect()
    dt_ = [test[0] - 1] + list(test)
    K = setup(coin, mon, dt_, fees)
    dn = np.arange(K["N"]) // 86400 + dt_[0]  # one day in front warms up the rolling states
    s = starts(K, every, H + 10)
    s = s[np.isin(dn[s], test)]
    S = np.concatenate([s, s])
    A = np.repeat([1, 0], len(s))
    m_ = len(s)
    rt = lambda c: c[:m_] + c[m_:]
    o = dict(s=s, day=dn[s], sec=s % 86400)
    for d in delays:
        a, _, _ = run(0, S, A, H, d)
        b, _, mb = run(1, S, A, H, d)
        _, f, kap = rules[d]
        L.rule(f8(kap), C.c_int(ZN.index(f)), f8(1e9), C.c_int(0))
        c, _, mc = run(2, S, A, H, d)
        k = int(d)
        o[f"A{k}"], o[f"B{k}"], o[f"C{k}"], o[f"mB{k}"], o[f"mC{k}"] = (
            rt(a),
            rt(b),
            rt(c),
            rt(mb.astype(float)),
            rt(mc.astype(float)),
        )
        q = []
        mk = []
        for sd in seeds:
            th = R[(d, sd)].mean(0)
            np.save(f"{DATA}/jul2026/pol/{tag}_{coin}_{test[0]}_{k}_{sd}.npy", th)
            cfg(ALL, OWN)
            r, w, m = evalp(th, S, A, H, d)
            q.append(rt(r))
            mk.append(rt(m.astype(float)))
        o[f"R{k}"] = np.mean(q, 0)
        o[f"mR{k}"] = np.mean(mk, 0)
        o[f"rule{k}"] = np.array([ZN.index(f), kap])
    np.savez(f"{DATA}/jul2026/out/{tag}_{coin}_{test[0]}.npz", **o)
    return o, rules
