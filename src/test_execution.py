"""체결 비용 가설의 판정. 시험 전에 고정한 코드와 같은 계산이다"""

from paths import DATA, RESULTS, SRC

# reads the saved test costs once and applies the fixed decision rules
import sys
import numpy as np
import json
import glob
from scipy.stats import norm, t as td

CO = ("BTC", "ETH", "SOL")
TAG, OUT = sys.argv[1], sys.argv[2]
BLK = [int(x) for x in sys.argv[3].split(",")]
DAYS = [int(x) for x in sys.argv[4].split(",")]


def nw(x):
    n = len(x)
    l_ = int(4 * (n / 100) ** (2 / 9))
    e = x - x.mean()
    v = e @ e / n + 2 * sum((1 - j / (l_ + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, l_ + 1))
    return x.mean(), np.sqrt(v / n)


D = {c: {} for c in CO}
for c in CO:
    Z = [np.load(f"{DATA}/jul2026/out/{TAG}_{c}_{b}.npz") for b in BLK]
    for k in Z[0].files:
        if k[:4] != "rule":
            D[c][k] = np.concatenate([z[k] for z in Z])
    print(
        c,
        "rules C",
        [(int(z["rule500"][0]), float(z["rule500"][1])) for z in Z],
        "starts",
        len(D[c]["s"]),
        "days",
        len(np.unique(D[c]["day"])),
    )


def day(c, k, sel=None):
    x = D[c]
    w = np.ones(len(x["day"]), bool) if sel is None else sel(x)
    return np.array([x[k][w & (x["day"] == j)].mean() for j in DAYS])


avg = lambda k, sel=None: np.mean([day(c, k, sel) for c in CO], 0)
P = {}
res = {}
hour = lambda x: x["sec"] % 3600 == 0
for d in (500, 900):
    if f"A{d}" not in D["BTC"]:
        continue
    print(f"\n== delay {d} ms, round trip bp, perpetual + spot, base fees")
    print("  mean", {m: round(avg(f"{m}{d}").mean(), 2) for m in "ABCR"})
    [
        print(
            "  ",
            c,
            {m: round(day(c, f"{m}{d}").mean(), 2) for m in "ABCR"},
            "maker share B %.3f R %.3f" % (day(c, f"mB{d}").mean() / 2, day(c, f"mR{d}").mean() / 2),
        )
        for c in CO
    ]
    for m in "ABC":
        x = avg(f"{m}{d}") - avg(f"R{d}")
        a, b = nw(x)
        P[(d, m)] = norm.sf(a / b)
        h = nw(avg(f"{m}{d}", hour) - avg(f"R{d}", hour))
        print(
            "  %s-R %.3f se %.3f t %.2f p %.3g (t dist p %.3g) days %d/%d"
            % (m, a, b, a / b, P[(d, m)], td.sf(a / b, len(x) - 1), (x > 0).sum(), len(x)),
            "|",
            {c: "%.2f (t %.1f)" % (lambda u: (u[0], u[0] / u[1]))(nw(day(c, f"{m}{d}") - day(c, f"R{d}"))) for c in CO},
            "| on the hour %.2f (se %.2f)" % h,
        )
        res[f"{m}{d}"] = (a, b, x.tolist())
    print("   B-R by day", dict(zip(DAYS, (avg(f"B{d}") - avg(f"R{d}")).round(2).tolist())))
z = norm.ppf(1 - 0.05 / 6)
cU = {}
cost = {m: {c: float(day(c, f"{m}500").mean()) for c in CO} for m in "ABCR"}
for c in CO:
    a, b = nw(day(c, "R500"))
    cU[c] = float(a + z * b)
mk = {m: {c: float(day(c, f"m{m}500").mean()) for c in CO} for m in "BCR"}
p = dict(H1=max(P[(500, "A")], P[(500, "B")]), H1a=P[(500, "C")])
if (900, "A") in P:
    p["H2"] = max(P[(900, "A")], P[(900, "B")])
json.dump(dict(p=p, cU=cU, cost=cost, maker_legs=mk, res=res, days=DAYS), open(OUT, "w"))
print("\np", p, "\nupper cost of R", cU)
x = avg("B500") - avg("R500")
y = avg("C500") - avg("R500")
print("daily sd B-R %.3f C-R %.3f" % (x.std(ddof=1), y.std(ddof=1)))
