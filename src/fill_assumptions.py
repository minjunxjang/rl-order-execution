"""불리한 체결 가정과 주문 크기"""

from paths import DATA, RESULTS, SRC

# same saved policies under stricter fill assumptions and larger orders (July test days). Nothing is retrained.
from order_detail import *

SC = [
    ("base", 400, 0, 0, 0),
    ("queue_1s", 1000, 0, 0, 0),
    ("queue_3s", 3000, 0, 0, 0),
    ("through_only", 400, 1, 0, 0),
    ("replace_after_cancel", 400, 0, 1, 0),
    ("through_and_replace", 400, 1, 1, 0),
] + [(f"size_{u}", 400, 0, 0, u) for u in (1000, 10000, 50000, 100000, 250000)]
if __name__ == "__main__":
    out = []
    for coin in sys.argv[1:]:
        for a, b in BKS.items():
            K = ready(coin, [a - 1] + list(range(a, b + 1)))
            px = float(np.median(K["mid"]))
            for d in (500, 900):
                z, f, kap, th = pols(coin, a, d)
                s = z["s"]
                S = np.concatenate([s, s]).astype("i8")
                A = np.repeat([1, 0], len(s)).astype("u1")
                m = len(s)
                for nm, pri, thru, seq, usd in SC:
                    L.priority(f8(float(pri)))
                    L.opts(f8(usd / px * QN[coin]), C.c_int(thru), C.c_int(seq))
                    r = allpol(coin, a, d, S, A, z, f, kap, th)
                    r["R"] = (r.pop("R1") + r.pop("R2")) / 2
                    for q in np.unique(z["day"]):
                        w = np.concatenate([z["day"] == q] * 2)
                        for k, v in r.items():
                            out.append(
                                (
                                    coin,
                                    int(q),
                                    d,
                                    nm,
                                    k,
                                    2 * v[w, 0].mean(),
                                    v[w, 6].mean(),
                                    v[w, 9].mean(),
                                    v[w, 8].mean(),
                                )
                            )
                L.priority(f8(400.0))
                L.opts(f8(0.0), C.c_int(0), C.c_int(0))
            K = None
            KEEP.clear()
            print(coin, a, flush=True)
        import pandas as pd

        pd.DataFrame(
            out,
            columns=["coin", "day", "latency", "scenario", "policy", "roundtrip_bp", "maker", "forced", "t_done_ms"],
        ).to_csv(f'{DATA}/analysis/robust_{"_".join(sys.argv[1:])}.csv', index=False)
