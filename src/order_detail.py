"""저장된 정책으로 주문별 비용 내역을 만든다. 인자: 코인"""

from paths import DATA, RESULTS, SRC

# order-level detail for the four policies on the July test days (no training: saved policies and saved rules are applied)
import sys
from walk_forward import *

NO_ = 15
COLS = [
    "cost",
    "fee",
    "perp_slip",
    "spot_slip",
    "perp_spread",
    "spot_spread",
    "maker",
    "t_avg_ms",
    "t_done_ms",
    "forced",
    "early_taker",
    "mark5",
    "mark60",
    "posts",
    "cancels",
]
BKS = {11: 15, 16: 20, 21: 25, 26: 30}


def rund(m, S, A, d):
    o = np.zeros((len(S), NO_))
    L.rund(C.c_int(m), l(len(S)), p(S), p(A), C.c_int(H), f8(d), p(o))
    return o


def ready(coin, days, mon="jul"):
    K = setup(coin, mon, days)
    qn = np.float32(QN[coin])
    X = [np.load(f"{FEAT[0]}{coin}_{d:02d}.npz") for d in days]
    g = lambda k: np.concatenate([x[k] for x in X]).astype("f4") * qn
    K["bqb"], K["bqa"], K["fz"] = g("bqb"), g("bqa"), g("fz")
    L.extra(p(K["bqb"]), p(K["bqa"]), p(K["fz"]))
    L.opts(f8(0.0), C.c_int(0), C.c_int(0))
    return K


def pols(coin, a, d):
    z = np.load(f"{DATA}/jul2026/out/test_{coin}_{a}.npz")
    f, kap = z[f"rule{d}"]
    th = [np.load(f"{DATA}/jul2026/pol/test_{coin}_{a}_{d}_{q}.npy") for q in (1, 2)]
    return z, int(f), float(kap), th


def allpol(coin, a, d, S, A, z, f, kap, th):
    r = {"A": rund(0, S, A, float(d)), "B": rund(1, S, A, float(d))}
    L.rule(f8(kap), C.c_int(f), f8(1e9), C.c_int(0))
    r["C"] = rund(2, S, A, float(d))
    for q, t in enumerate(th):
        t = np.ascontiguousarray(t)
        cfg(ALL, OWN)
        L.policy(p(t), C.c_int(H))
        r[f"R{q+1}"] = rund(3, S, A, float(d))
    return r


def light(coin, days):
    """state of the market once a minute, from past data only"""
    F = []
    for d in days:
        z = np.load(f"{FEAT[0]}{coin}_{d:02d}.npz")
        sn = z["sn"]
        mid = (sn["bb"] + sn["ba"]) / 2 / TICKS[coin]
        r = np.zeros(86400)
        r[1:] = np.diff(mid) / mid[:-1] * 1e4
        c = np.concatenate([[0], np.cumsum(r**2)])
        s = np.arange(0, 86400, 60)
        j = np.maximum(s - 600, 0)
        vol = np.sqrt((c[s + 1] - c[j + 1 * (j > 0)]) / np.maximum(s - j, 1))
        v = np.concatenate([[0], np.cumsum(z["fz"] * z["fp"] / TICKS[coin])])
        t = (z["ft"] - t0(d)) / 1e9
        vv = (v[np.searchsorted(t, s, "right")] - v[np.searchsorted(t, j, "right")]) * 600 / np.maximum(s - j, 1)
        F.append(
            np.c_[
                np.full(len(s), d),
                s,
                vol,
                (sn["ba"] - sn["bb"])[s] / TICKS[coin] / mid[s] * 1e4,
                ((sn["qb"] + sn["qa"]) / 2)[s] * mid[s],
                ((sn["qa"] - sn["qb"]) / np.maximum(sn["qa"] + sn["qb"], 1e-9))[s],
                vv,
                z["ok"][s],
            ]
        )
    return np.concatenate(F)


if __name__ == "__main__":
    coin = sys.argv[1]
    for a, b in BKS.items():
        K = ready(coin, [a - 1] + list(range(a, b + 1)))
        o = {}
        z = None
        t = time.time()
        for d in (500, 900):
            z, f, kap, th = pols(coin, a, d)
            s = z["s"]
            S = np.concatenate([s, s]).astype("i8")
            A = np.repeat([1, 0], len(s)).astype("u1")
            m = len(s)
            r = allpol(coin, a, d, S, A, z, f, kap, th)
            rt = lambda x: x[:m, 0] + x[m:, 0]
            print(
                coin,
                a,
                d,
                "n",
                2 * m,
                "max gap to the saved test",
                {k: "%.1e" % abs(rt(v) - z[f"{k}{d}"]).max() for k, v in r.items() if k in "ABC"},
                "R %.1e" % abs((rt(r["R1"]) + rt(r["R2"])) / 2 - z[f"R{d}"]).max(),
                {k: round(2 * v[:, 0].mean(), 2) for k, v in r.items()},
                "%.0fs" % (time.time() - t),
                flush=True,
            )
            for k, v in r.items():
                o[f"{k}{d}"] = v.astype("f4")
        X = light(coin, range(a, b + 1))
        T = light(coin, range(a - 10, a))
        key = {(int(x[0]), int(x[1])): i for i, x in enumerate(X)}
        ix = np.array([key[(int(q), int(w))] for q, w in zip(z["day"], z["sec"])])
        T = T[T[:, -1] > 0]
        cut = np.array([np.quantile(np.abs(T[:, j]) if j == 5 else T[:, j], [1 / 3, 2 / 3]) for j in range(2, 7)])
        np.savez(
            f"{DATA}/orders/{coin}_{a}.npz",
            s=z["s"],
            day=z["day"],
            sec=z["sec"],
            state=X[ix][:, 2:7],
            cut=cut,
            price=K["mid"][z["s"]],
            **o,
        )
        K = None
        KEEP.clear()
