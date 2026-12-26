"""2023~2024년으로 문턱과 증거금 비율을 고른다"""

from paths import DATA, RESULTS, SRC
import sys
from funding_strategy import *

cR = dict(BTC=24.37, ETH=24.55, SOL=25.20)
cA = dict(BTC=29.13, ETH=29.40, SOL=30.63)
P = {}
S = {}
half = {}
for c in cR:
    X = pan2(c, "2023-05-13", "2024-12-31 16:00")
    J, (a, b, mu) = select(X, cR[c], LAM[c], cA[c])
    q = hold(X.z.values, a, b)
    y, tr, liq = pnl2(X, q, cR[c], mu, LAM[c], cA[c])
    yr = len(X) / 1095
    P[c] = pd.Series(y, index=X.index)
    S[c] = dict(a=a, b=b, mu=mu)
    print(
        c,
        "enter %.3f exit %.3f bp per 8h" % (a * 1e4, b * 1e4),
        "= annual %.1f%% / %.1f%%" % (a * 109500, b * 109500),
        "margin %.2f" % mu,
        "net %.2f%%/yr trips %.1f in market %.2f" % (J / yr * 100, tr.sum() / yr, q.mean()),
    )
    m = len(X) // 2
    h = []
    for tr_, te in ((X[:m], X[m:]), (X[m:], X[:m])):
        _, (a2, b2, m2) = select(tr_, cR[c], LAM[c], cA[c])
        y2, _, lq = pnl2(te, hold(te.z.values, a2, b2), cR[c], m2, LAM[c], cA[c])
        h.append(pd.Series(y2, index=te.index))
        print("    swapped half: net %.2f%%/yr liquidations %d" % (y2.sum() / (len(te) / 1095) * 100, lq))
    half[c] = pd.concat(h).sort_index()
json.dump(S, open(f"{DATA}/jul2026/fund_rule.json", "w"))
for nm, Q in (("in-sample", P), ("swapped halves", half)):
    d = pd.DataFrame(Q).fillna(0).mean(axis=1)
    d = d.groupby(d.index.date).sum()
    m, s = nw(d.values)
    print(
        nm,
        "three coins %.2f%%/yr t %.1f vol %.1f%%" % (m * 36500, m / s, d.std() * 365**0.5 * 100),
        "SE per yr with 21 months %.2f%%" % (s * len(d) ** 0.5 / (21 * 30.4) ** 0.5 * 36500),
    )
