"""다섯 지연의 주문별 비용 내역 (2026년 7월). 저장된 정책을 쓰며 새로 학습하지 않는다. 인자: 코인

500, 900ms는 시험에 쓴 정책(두 번 학습), 200, 1200, 1500ms는 latency_jul2026.py가 저장한 정책(한 번 학습)이다.
"""

from order_detail import *

LATENCIES = (200, 500, 900, 1200, 1500)


def saved(coin, a, d):
    """시작 시각, 저장된 비용, 단순 규칙, 강화학습 정책"""
    if d in (500, 900):
        return pols(coin, a, d)
    z = np.load(f"{DATA}/jul2026/lat/jul_{coin}_{a}.npz")
    f, kap = z[f"rule{d}"]
    th = np.load(f"{DATA}/jul2026/lat/polj_{coin}_{a}_{d}.npy")
    return z, int(f), float(kap), [th]


if __name__ == "__main__":
    coin = sys.argv[1]
    for a, b in BKS.items():
        K = ready(coin, [a - 1] + list(range(a, b + 1)))
        out = {}
        gap = 0
        for d in LATENCIES:
            z, f, kap, th = saved(coin, a, d)
            s = z["s"]
            m = len(s)
            S = np.concatenate([s, s]).astype("i8")
            A = np.repeat([1, 0], m).astype("u1")
            r = allpol(coin, a, d, S, A, z, f, kap, th)
            r.setdefault("R2", r["R1"])
            rt = lambda x: x[:m, 0] + x[m:, 0]
            gap = max(gap, max(abs(rt(r[k]) - z[f"{k}{d}"]).max() for k in "ABC"))
            gap = max(gap, abs((rt(r["R1"]) + rt(r["R2"])) / 2 - z[f"R{d}"]).max())
            for k, v in r.items():
                out[f"{k}{d}"] = v.astype("f4")
        base = np.load(f"{DATA}/orders/{coin}_{a}.npz")
        assert np.array_equal(base["s"], s)
        np.savez(
            f"{DATA}/orders_latency/{coin}_{a}.npz",
            s=s,
            day=z["day"],
            sec=z["sec"],
            state=base["state"],
            cut=base["cut"],
            **out,
        )
        print(coin, a, "주문", 2 * m, "저장된 비용과의 최대 차이 %.1e" % gap, flush=True)
        K = None
        KEEP.clear()
