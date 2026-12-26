"""지연 민감도 요약, 2026년 7월"""

from paths import DATA, RESULTS, SRC

# July 2026: 500 and 900 ms from the test files, 200, 1200 and 1500 ms from latj.py
import numpy as np
from scipy.stats import t as td

DL = (200, 500, 900, 1200, 1500)
CO = ("BTC", "ETH", "SOL")
BK = (11, 16, 21, 26)
DAYS = [d for d in range(11, 31) if d != 28]
D = {}


def nw(x):
    n = len(x)
    l_ = int(4 * (n / 100) ** (2 / 9))
    e = x - x.mean()
    v = e @ e / n + 2 * sum((1 - j / (l_ + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, l_ + 1))
    return x.mean(), np.sqrt(v / n)


for c in CO:
    D[c] = {}
    for b in BK:
        z = np.load(f"{DATA}/jul2026/lat/jul_{c}_{b}.npz")
        y = np.load(f"{DATA}/jul2026/out/test_{c}_{b}.npz")
        assert np.array_equal(z["s"], y["s"]) and np.array_equal(z["day"], y["day"])
        for k in (
            ["day"] + [f"{m}{d}" for d in (200, 1200, 1500) for m in ("A", "B", "C", "R", "mR")] + [f"X{d}" for d in DL]
        ):
            D[c].setdefault(k, []).append(z[k])
        for d in (500, 900):
            for m in ("A", "B", "C", "R", "mR"):
                D[c].setdefault(f"{m}{d}", []).append(y[f"{m}{d}"])
    D[c] = {k: np.concatenate(v) for k, v in D[c].items()}
day = lambda c, k: np.array([D[c][k][D[c]["day"] == j].mean() for j in DAYS])
avg = lambda k: np.mean([day(c, k) for c in CO], 0)
print("days", len(DAYS))
for d in DL:
    print(
        d,
        {m: round(float(avg(f"{m}{d}").mean()), 2) for m in "ABCRX"},
        "cross share R %.3f" % (1 - avg(f"mR{d}").mean() / 2),
    )
    for m in "ABC":
        x = avg(f"{m}{d}") - avg(f"R{d}")
        a, s = nw(x)
        print(
            "   %s-R %.3f ci95 [%.3f, %.3f] t %.1f p(t) %.1g days %d/%d"
            % (m, a, a - 1.96 * s, a + 1.96 * s, a / s, td.sf(a / s, len(x) - 1), (x > 0).sum(), len(x)),
            {c: "%.2f (t %.1f)" % (lambda u: (u[0], u[0] / u[1]))(nw(day(c, f"{m}{d}") - day(c, f"R{d}"))) for c in CO},
        )
    x = avg(f"B{d}") - avg(f"X{d}")
    a, s = nw(x)
    print("   B - rule learned at 500 ms: %.3f t %.1f" % (a, a / s))
