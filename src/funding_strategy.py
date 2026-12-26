"""펀딩 차익거래 규칙, 손익, 문턱 고르기"""

# H3: funding arbitrage. `select` picks the two thresholds on 2023-05-13..2024-12-31; `test` applies them once to 2025-01..2026-11 without 2025-12 and 2026-07
import sys
from funding_rates import *

LAM = {"BTC": 0.0125, "ETH": 0.02, "SOL": 0.025}
PER = 8 / 8760


def pan2(c, t0, t1):
    f, F, S = panel(c)
    k = pd.DataFrame(json.load(open(D + f"candle_8h_{c}.json")))
    k.index = pd.to_datetime(k.t, unit="ms", utc=True)
    t = F.index[(F.index >= t0) & (F.index <= t1)]
    X = pd.DataFrame(
        dict(
            F=F.reindex(t),
            S=S.reindex(t),
            hi=k.h.astype(float).reindex(t),
            lo=k.l.astype(float).reindex(t),
            r=rf.reindex(t, method="ffill"),
        )
    )
    O = S.reindex(f.index, method="ffill")
    cs = (f * O).cumsum().reindex(t, method="ffill").fillna(0)
    cr = f.cumsum().reindex(t, method="ffill").fillna(0)
    X["g"] = ((cs.shift(-1) - cs) - ((X.F - X.S).shift(-1) - (X.F - X.S))) / X.S  # funding received minus basis change
    X["fund"] = (cs.shift(-1) - cs) / X.S
    c0 = f.cumsum()
    X["z"] = (
        cr - f.cumsum().reindex(t - pd.Timedelta("24h"), method="ffill").fillna(0).values
    ) / 3  # last 24 h of funding, per 8 h
    return X.dropna()


def hold(z, a, b):
    q = np.zeros(len(z))
    s = 0
    for i, v in enumerate(z):
        if s == 0 and v > a:
            s = 1
        elif s == 1 and v < b:
            s = 0
        q[i] = s
    return q


def need(X, q, lam):
    F, hi = X.F.values, X.hi.values
    m = 0
    e = None
    p = 0
    for i in range(len(q)):
        if q[i] and not p:
            e = F[i]
        if q[i]:
            m = max(m, hi[i] / e * (1 + lam) - 1)
        p = q[i]
    return m


def pnl2(X, q, c, mu, lam, cA):
    """8-hour net profit per unit of notional; a liquidation closes both legs at market and reopens at the next decision"""
    F, hi, S = X.F.values, X.hi.values, X.S.values
    y = np.zeros(len(q))
    p = 0
    e = None
    liq = 0
    tr = np.zeros(len(q))
    for i in range(len(q)):
        if q[i] != p:
            y[i] -= c * 1e-4 / 2
            tr[i] += 0.5
        if q[i] and not p:
            e = F[i]
        if q[i]:
            y[i] += X.g.values[i] - X.r.values[i] * PER * ((1 + mu) * e - (F[i] - S[i])) / S[i]
            if hi[i] >= e * (1 + mu) / (1 + lam):
                liq += 1
                y[i] -= cA * 1e-4
                tr[i] += 1
                e = F[min(i + 1, len(F) - 1)]
        p = q[i]
    if p:
        y[-1] -= c * 1e-4 / 2
        tr[-1] += 0.5
    return y, tr, liq


def nw(x):
    n = len(x)
    l_ = int(4 * (n / 100) ** (2 / 9))
    e = x - x.mean()
    v = e @ e / n + 2 * sum((1 - j / (l_ + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, l_ + 1))
    return x.mean(), np.sqrt(v / n)


def select(X, c, lam, cA):
    gr = np.quantile(X.z, np.linspace(0, 1, 61))
    best = (0, None)
    for a in gr:
        for b in gr:
            if b > a:
                continue
            q = hold(X.z.values, a, b)
            if not q.any():
                continue
            mu = need(X, q, lam)
            y, tr, _ = pnl2(X, q, c, mu, lam, cA)
            if y.sum() > best[0]:
                best = (y.sum(), (float(a), float(b), float(mu)))
    return best
