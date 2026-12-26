"""레벨3와 레벨2 비교 요약"""

from paths import DATA, RESULTS, SRC

# daily paired comparison, three-coin mean
import numpy as np
import glob
import sys
from scipy.stats import t as td


def nw(x):
    n = len(x)
    l_ = int(4 * (n / 100) ** (2 / 9))
    e = x - x.mean()
    v = e @ e / n + 2 * sum((1 - j / (l_ + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, l_ + 1))
    return x.mean(), np.sqrt(v / n)


CO = ("SOL", "BTC", "ETH")
B = [b for b in (11, 16, 21, 26) if all(glob.glob(f"{DATA}/jul2026/l2/{c}_{b}.npz") for c in CO)]
D = {}
for c in CO:
    Z = [np.load(f"{DATA}/jul2026/l2/{c}_{b}.npz") for b in B]
    D[c] = {k: np.concatenate([z[k] for z in Z]) for k in Z[0].files}
    for v in "RENW":
        for f in ("0", "1") if v == "W" else ("0",):
            for m in ("", "m"):
                D[c][f"{m}{v}_{f}"] = np.mean([D[c][f"{m}{v}{s}_{f}"] for s in (1, 2)], 0)
days = np.unique(D["SOL"]["day"])
day = lambda c, k, sel=None: np.array(
    [D[c][k][(D[c]["day"] == j) & (True if sel is None else sel(D[c]))].mean() for j in days]
)
avg = lambda k, sel=None: np.mean([day(c, k, sel) for c in CO], 0)
hr = lambda x: x["sec"] % 3600 == 0
print("blocks", B, "days", len(days), "starts", {c: len(D[c]["s"]) for c in CO})
for k in ("A", "B_0", "R_0", "E_0", "N_0", "W_0"):
    print(k, "%.3f" % avg(k).mean(), {c: round(day(c, k).mean(), 3) for c in CO})
for a in ("R", "E", "N", "W"):
    x = avg("B_0") - avg(a + "_0")
    m, s = nw(x)
    h = nw(avg("B_0", hr) - avg(a + "_0", hr))
    print(
        "B-%s %.3f se %.3f t %.1f days %d/%d | on the hour %.2f (%.2f)" % (a, m, s, m / s, (x > 0).sum(), len(x), *h),
        {c: "%.2f" % (day(c, "B_0") - day(c, a + "_0")).mean() for c in CO},
    )
for a in ("E", "N", "W"):
    x = avg(a + "_0") - avg("R_0")
    m, s = nw(x)
    print(
        "%s-R %.3f se %.3f t %.1f p(t) %.2g days %d/%d"
        % (a, m, s, m / s, td.sf(m / s, len(x) - 1), (x > 0).sum(), len(x)),
        {c: "%.3f (t %.1f)" % (lambda u: (u[0], u[0] / u[1]))(nw(day(c, a + "_0") - day(c, "R_0"))) for c in CO},
    )
for s in (1, 2):
    print("seed", s, {a: round((avg(f"{a}{s}_0") - avg(f"R{s}_0")).mean(), 3) for a in "ENW"})
print(
    "B by fill rule 0 exact 1 est queue 2 touch 3 through",
    [round(avg(f"B_{f}").mean(), 3) for f in range(4)],
    {c: [round(day(c, f"B_{f}").mean(), 2) for f in range(4)] for c in CO},
)
print(
    "W: claimed in level-2 world %.3f, true %.3f; claimed B-W %.3f, true B-W %.3f"
    % (avg("W_1").mean(), avg("W_0").mean(), (avg("B_1") - avg("W_1")).mean(), (avg("B_0") - avg("W_0")).mean())
)
print("maker share", {a: round(avg(f"m{a}_0").mean() / 2, 3) for a in "BRENW"})
