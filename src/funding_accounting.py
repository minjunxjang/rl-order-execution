"""자기자본 기준 회계"""

from paths import DATA, RESULTS, SRC

# funding arbitrage: full accounting for four policies at two latencies. Thresholds and margins are the frozen ones.
import sys
from funding_strategy import *

CO = ("BTC", "ETH", "SOL")
S0 = json.load(open(f"{DATA}/jul2026/fund_rule.json"))
HR = 3600000


def frame(c, t0="2025-01-01", t1="2026-12-01"):
    X = pan2(c, t0, t1)
    q = hold(X.z.values, S0[c]["a"], S0[c]["b"])
    mu = S0[c]["mu"]
    n = len(X)
    e = np.full(n, np.nan)
    cur = np.nan
    p = 0
    for i in range(n):
        if q[i] and not p:
            cur = X.F.values[i]
        e[i] = cur if q[i] else np.nan
        p = q[i]
    d = pd.DataFrame(index=X.index)
    d["q"] = q
    d["F"], d["S"], d["hi"], d["z"], d["r"] = X.F, X.S, X.hi, X.z, X.r
    d["fund"] = X.fund * q
    d["basis"] = (X.g - X.fund) * q
    d["tied"] = np.nan_to_num(((1 + mu) * e - (X.F.values - X.S.values)) / X.S.values)
    d["cap"] = X.r * PER * d.tied * q
    prev = np.r_[0, q[:-1]]
    d["ent"] = (q > prev).astype(float)
    d["ext"] = (q < prev).astype(float)
    d["last"] = 0.0
    if q[-1]:
        d.iloc[-1, d.columns.get_loc("last")] = 1.0
    d["util"] = np.where(
        q > 0, LAM[c] * X.hi.values / np.maximum((1 + mu) * np.nan_to_num(e, nan=1) - X.hi.values, 1e-9), 0
    )
    return d
