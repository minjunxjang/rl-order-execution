"""순수익 가설의 판정과 수수료 민감도"""

from paths import DATA, RESULTS, SRC

# H3 and the fee table, computed once from the frozen thresholds and the July costs
import sys
from funding_strategy import *
from scipy.stats import norm, t as td

q_ = json.load(open(sys.argv[1]))
S = json.load(open(f"{DATA}/jul2026/fund_rule.json"))
CO = ("BTC", "ETH", "SOL")
X = {c: pan2(c, "2025-01-01", "2026-12-01") for c in CO}
idx = X["BTC"].index
ex = ((idx.year == 2025) & (idx.month == 12)) | ((idx.year == 2026) & (idx.month == 7))
keep = ~ex
yr = keep.sum() / 1095
print("periods", len(idx), idx[0], idx[-1], "kept", keep.sum(), "years %.2f" % yr, {c: len(X[c]) for c in CO})
Q = {c: hold(X[c].z.values, S[c]["a"], S[c]["b"]) for c in CO}


def port(cost, cA, show=False):
    P = {}
    info = {}
    for c in CO:
        y, tr, liq = pnl2(X[c], Q[c], cost[c], S[c]["mu"], LAM[c], cA[c])
        y = pd.Series(y, index=X[c].index)
        P[c] = y
        k = keep
        info[c] = dict(
            net=round(y[k].sum() / yr * 100, 2),
            trips=round(tr[k].sum() / yr, 1),
            liq=liq,
            inmkt=round(float(Q[c][k].mean()), 2),
            fund=round(float((X[c].fund.values * Q[c])[k].sum() / yr * 100), 2),
            gross=round(float((X[c].g.values * Q[c])[k].sum() / yr * 100), 2),
            meanfund=round(float(X[c].fund.values[k].sum() / yr * 100), 1),
            y25=round(float(y[k & (y.index.year == 2025)].sum() * 100), 2),
            y26=round(float(y[k & (y.index.year == 2026)].sum() * 100), 2),
        )
    d = pd.DataFrame(P)[keep].mean(axis=1)
    d = d.groupby(d.index.date).sum()
    a, b = nw(d.values)
    return d, a * len(d) / yr * 100, a / b, info


cost, mk = q_["cost"], q_["maker_legs"]
cA = cost["A"]
o = {}
for nm, c in (("A", cost["A"]), ("B", cost["B"]), ("C", cost["C"]), ("R", cost["R"]), ("R upper", q_["cU"])):
    d, J, t, info = port(c, cA)
    o[nm] = (J, t, norm.sf(t))
    print(
        "%-8s net %.2f%%/yr t %.2f p %.3f" % (nm, J, t, norm.sf(t)),
        "vol %.2f%%" % (d.std() * 365**0.5 * 100),
        "drawdown %.2f%%" % ((d.cumsum() - d.cumsum().cummax()).min() * 100),
        "by year (sum) ",
        {Y: round(d[[k.year == Y for k in d.index]].sum() * 100, 2) for Y in (2025, 2026)},
    )
for c in CO:
    print("  ", c, info[c])
p = dict(q_["p"], H3=min(1, 2 * o["R upper"][2]))
k = sorted(p, key=p.get)
ok = True
print("\nHolm")
for i, h in enumerate(k):
    ok = ok and p[h] <= 0.05 / (4 - i)
    print("  ", h, "p %.5f vs %.4f" % (p[h], 0.05 / (4 - i)), "confirmed" if ok else "not confirmed")
print("\nfee table (policy learned at base fees)")
for nm, (m, t, s) in {
    "base": (1.5, 4.5, 10.0),
    "base+BNB": (1.5, 4.5, 7.5),
    "middle": (0.4, 3.0, 3.1),
    "top": (0.0, 2.4, 2.3),
}.items():
    f = (
        lambda M, c: cost[M][c]
        - (mk[M][c] if M in mk else 0) * (1.5 - m)
        - (2 - (mk[M][c] if M in mk else 0)) * (4.5 - t)
        - 2 * (10 - s)
    )
    T = {M: {c: f(M, c) for c in CO} for M in "ABCR"}
    a = {M: np.mean(list(T[M].values())) for M in T}
    r = {M: port(T[M], T["A"])[1] for M in "ABR"}
    n = np.mean([info[c]["trips"] for c in CO])
    print(
        "  %-9s" % nm,
        {M: round(a[M], 2) for M in a},
        "B-R %.2f (%.1f%%)" % (a["B"] - a["R"], (a["B"] - a["R"]) / a["B"] * 100),
        "net",
        {M: round(r[M], 2) for M in r},
        "RL share %.3f%%p" % ((a["B"] - a["R"]) * n / 100),
    )
