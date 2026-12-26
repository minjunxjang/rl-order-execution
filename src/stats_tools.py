"""하루 평균, Newey-West, 블록 부트스트랩, Holm 보정"""

from paths import DATA, RESULTS, SRC

# shared pieces of the evaluation: day averages, HAC errors, stationary bootstrap
import numpy as np
import pandas as pd
import json
import glob
from scipy.stats import norm, t as td, wilcoxon, ttest_rel

SEED = 20261226
NB = 10000
CO = ("BTC", "ETH", "SOL")
BK = (11, 16, 21, 26)
DAYS = [d for d in range(11, 31) if d != 28]
POL = ("A", "B", "C", "R")
NAME = dict(A="Market", B="Limit", C="Rule", R="RL")
COLS = [
    "cost",
    "fee",
    "perp_slip",
    "spot_slip",
    "perp_spread",
    "spot_spread",
    "maker",
    "t_avg_ms",
    "t_done_ms",
    "forced",
    "early_taker",
    "mark5",
    "mark60",
    "posts",
    "cancels",
]


def lag(n):
    return int(4 * (n / 100) ** (2 / 9))


def nw(x, L=None):
    x = np.asarray(x, float)
    n = len(x)
    L = lag(n) if L is None else L
    e = x - x.mean()
    v = e @ e / n + 2 * sum((1 - j / (L + 1)) * (e[j:] @ e[:-j]) / n for j in range(1, L + 1))
    return x.mean(), np.sqrt(v / n)


def boot_idx(n, b, rng, B=NB):
    """stationary bootstrap: blocks of geometric length with mean b"""
    i = np.empty((B, n), "i4")
    i[:, 0] = rng.integers(0, n, B)
    new = rng.random((B, n)) < 1 / b
    st = rng.integers(0, n, (B, n))
    for k in range(1, n):
        i[:, k] = np.where(new[:, k], st[:, k], (i[:, k - 1] + 1) % n)
    return i


def boot(x, b, seed=SEED):
    x = np.asarray(x, float)
    m = x[boot_idx(len(x), b, np.random.default_rng(seed))].mean(1)
    p = (1 + (m - x.mean() >= x.mean()).sum()) / (NB + 1)
    return np.quantile(m, [0.025, 0.975]), p  # percentile interval; p from the distribution recentred at zero


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    a = np.empty(len(p))
    c = 0
    for r, i in enumerate(o):
        c = max(c, min(1, p[i] * (len(p) - r)))
        a[i] = c
    return a


def tests(x, b=3):
    x = np.asarray(x, float)
    m, s = nw(x)
    n = len(x)
    ci, pb = boot(x, b)
    pt = ttest_rel(x, np.zeros(n))
    return dict(
        N=n,
        mean=m,
        se=s,
        lo=m - 1.96 * s,
        hi=m + 1.96 * s,
        t=m / s,
        p=norm.sf(m / s),
        p_tdist=td.sf(m / s, n - 1),
        t_paired=pt.statistic,
        p_paired=pt.pvalue / 2 if pt.statistic > 0 else 1 - pt.pvalue / 2,
        boot_lo=ci[0],
        boot_hi=ci[1],
        p_boot=pb,
        p_wilcoxon=wilcoxon(x, alternative="greater").pvalue,
        share_pos=(x > 0).mean(),
    )


def orders(coins=CO, d=500, folder="orders"):
    """one row per order: side 1 sells the perpetual (entry), side 0 buys it back (exit)"""
    F = []
    for c in coins:
        for a in BK:
            z = np.load(f"{DATA}/{folder}/{c}_{a}.npz")
            m = len(z["s"])
            for side, sl in ((1, slice(0, m)), (0, slice(m, 2 * m))):
                f = dict(coin=np.full(m, c), block=a, day=z["day"], sec=z["sec"], side=side)
                for k in ("A", "B", "C", "R1", "R2"):
                    v = z[f"{k}{d}"][sl]
                    for j, q in enumerate(COLS):
                        f[f"{k}_{q}"] = v[:, j]
                for j, q in enumerate(("vol", "spread", "depth", "imb", "volume")):
                    f[q] = z["state"][:, j]
                f["imb"] = f["imb"] * (1 if side else -1)
                for j, q in enumerate(("vol", "spread", "depth", "imb", "volume")):
                    f["c1_" + q], f["c2_" + q] = z["cut"][j]
                F.append(pd.DataFrame(f))
    F = pd.concat(F, ignore_index=True)
    F = F[F.day != 28].reset_index(drop=True)
    for q in COLS:
        F["R_" + q] = (F["R1_" + q] + F["R2_" + q]) / 2
    return F


def daily(F, col, by=("coin",)):
    return F.groupby(["coin", "day"])[col].mean().unstack("coin")[list(dict.fromkeys(F.coin))]
