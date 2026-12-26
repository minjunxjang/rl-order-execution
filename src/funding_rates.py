"""국채 금리와 8시간 단위 표"""

import sys
from funding_panel import *

rf = (
    pd.read_csv(D + "DTB3.csv", parse_dates=["observation_date"])
    .set_index("observation_date")
    .DTB3.replace(".", np.nan)
    .astype(float)
    .ffill()
    / 100
)
rf.index = rf.index.tz_localize("UTC")


def build(c, t0, t1):
    f, F, S = panel(c)
    t = F.index[(F.index >= t0) & (F.index <= t1)]
    F = F.reindex(t)
    Sx = S.reindex(t)
    O = S.reindex(f.index, method="ffill")
    fo = f * O
    cs = fo.cumsum()
    cnt = pd.Series(1, index=f.index).cumsum()
    a = cs.reindex(t, method="ffill").fillna(0)
    g = a.shift(-1) - a
    n = cnt.reindex(t, method="ffill").fillna(0)
    nh = n.shift(-1) - n
    B = F - Sx
    G = (g - (B.shift(-1) - B)) / Sx
    f8 = f.rolling(9999, min_periods=1).sum()
    fs = f.cumsum().reindex(t, method="ffill").fillna(0)
    r = rf.reindex(t, method="ffill")
    return pd.DataFrame(
        dict(
            F=F,
            S=Sx,
            B=B / Sx,
            g=G,
            nh=nh,
            f1=fs - fs.shift(1),
            f3=(fs - fs.shift(3)) / 3,
            f9=(fs - fs.shift(9)) / 9,
            f21=(fs - fs.shift(21)) / 21,
            r=r,
        )
    ).dropna()


def rule(z, a, b):
    q = np.zeros(len(z))
    s = 0
    for i, v in enumerate(z):
        if s == 0 and v > a:
            s = 1
        elif s == 1 and v < b:
            s = 0
        q[i] = s
    return q


if __name__ == "__main__":
    f, _, _ = panel("SOL")
    h = pd.date_range(f.index[0], f.index[-1], freq="h").difference(f.index)
    print("missing", h[0], h[-1], pd.Series(1, index=h).groupby(h.to_period("M")).sum().to_dict())
    for c in ("BTC", "ETH", "SOL"):
        X = build(c, "2023-05-13", "2024-12-31 16:00")
        yr = len(X) / 1095
        # always-in
        for nm in ("f1", "f3", "f9", "f21"):
            print(c, nm, "corr with next g %.3f" % np.corrcoef(X[nm], X.g)[0, 1], "with next funding", end=" | ")
        print()
        print(
            "   hold always: gross %.1f%%/yr" % (X.g.sum() / yr * 100),
            "rf %.1f%%" % (X.r.mean() * 100),
            "nh",
            X.nh.value_counts().head(3).to_dict(),
        )
