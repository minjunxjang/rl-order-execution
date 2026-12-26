"""문턱을 정책별 비용으로 다시 골랐을 때"""

from paths import DATA, RESULTS, SRC

# would cheaper execution open more trades? thresholds are chosen again on 2023-05..2024-12 with the December 2025 cost of each policy, then counted on the test period
from analyze_funding import *
from funding_strategy import select, hold, pan2, pnl2
from multiprocessing import Pool


def cost(k, c, dl):
    y = [np.load(f"{DATA}/jul2026/lat/{c}_{b}.npz") for b in BK]
    d, v = np.concatenate([z["day"] for z in y]), np.concatenate([z[f"{k}{dl}"] for z in y])
    return float(np.mean([v[d == q].mean() for q in np.unique(d)]))


def one(a):
    k, c, dl = a
    X = pan2(c, "2023-05-13", "2024-12-31 16:00")
    cc = cost(k, c, dl)
    J, (p, q, mu) = select(X, cc, LAM[c], cost("A", c, dl))
    Y = pan2(c, "2025-01-01", "2026-12-01")
    h = hold(Y.z.values, p, q)
    rt = 2 * np.mean([leg(dl, k)[c][s][0] for s in (1, 0)])
    y, tr, liq = pnl2(Y, h, rt, mu, LAM[c], 30.0)
    return dict(
        latency_ms=dl,
        policy=NAME[k],
        coin=c,
        cost_used_bp=cc,
        enter_bp=p * 1e4,
        exit_bp=q * 1e4,
        margin=mu,
        test_round_trips=tr[keep].sum(),
        test_share_held=h[keep].mean(),
        test_net_notional_pct_yr=y[keep].sum() / YR * 100,
    )


if __name__ == "__main__":
    with Pool(2) as P:
        r = pd.DataFrame(P.map(one, [(k, c, 900) for c in CO for k in POL], chunksize=1))
    r.to_csv(O + "opp_raw.csv", index=False)
    print(r.round(3).to_string())
    print(
        r.groupby("policy")[["test_round_trips", "test_net_notional_pct_yr"]].agg(
            {"test_round_trips": "sum", "test_net_notional_pct_yr": "mean"}
        )
    )
