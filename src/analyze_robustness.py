"""강건성: 지연, 크기, 시장 상태, 시간, 수수료"""

from paths import DATA, RESULTS, SRC

# robustness: conservative fills, order size, latency, market states, time, fees, thresholds chosen with each policy's own cost
from analyze_funding import *

R = []
w = np.array([TR[c] for c in CO])
G0 = sum((D[c].fund + D[c].basis - D[c].cap).values[keep].sum() for c in CO)


def add(group, case, dl, X, unit="bp round trip", n=None, extra=None):
    """X: dict policy -> days x coins array of round-trip cost"""
    r = dict(group=group, case=case, latency_ms=dl, n_orders=n)
    r.update({f"cost_{NAME[k]}": X[k].mean() for k in POL if k in X})
    for k in "ABC":
        if k in X and "R" in X:
            t = tests((X[k] - X["R"]).mean(1))
            r.update(
                {
                    f"{NAME[k]}_minus_RL": t["mean"],
                    f"{NAME[k]}_lo": t["lo"],
                    f"{NAME[k]}_hi": t["hi"],
                    f"{NAME[k]}_t": t["t"],
                    f"{NAME[k]}_share_days": t["share_pos"],
                }
            )
    if all(k in X for k in POL) and X["R"].shape[1] == 3:
        r.update({f"net_equity_{NAME[k]}": (G0 - (X[k].mean(0) @ w) * 1e-4) * WQ / YR * 100 for k in POL})
    r.update(extra or {})
    R.append(r)
    return r


def cube(d, col="roundtrip_bp"):
    return {k: g.pivot(index="day", columns="coin", values=col)[list(CO)].values for k, g in d.groupby("policy")}


# 1 fills and order size
d = pd.read_csv(f"{DATA}/analysis/robust_BTC_ETH_SOL.csv")
d = d[d.day != 28]
for (dl, sc), g in d.groupby(["latency", "scenario"], sort=False):
    add("order size" if "size" in sc else "fill assumption", sc, dl, cube(g))
# 2 latency, July and December
for mon, dd in (("July 2026", DAYS), ("December 2025", list(range(11, 32)))):
    for dl in (200, 500, 900, 1200, 1500):
        X = {}
        for k in POL:
            M = []
            for c in CO:
                y = []
                for b in BK:
                    f = (
                        f"{DATA}/jul2026/lat/{c}_{b}.npz"
                        if mon[0] == "D"
                        else (
                            f"{DATA}/jul2026/out/test_{c}_{b}.npz"
                            if dl in (500, 900)
                            else f"{DATA}/jul2026/lat/jul_{c}_{b}.npz"
                        )
                    )
                    z = np.load(f)
                    y.append((z["day"], z[f"{k}{dl}"]))
                da, v = np.concatenate([a for a, _ in y]), np.concatenate([b for _, b in y])
                M.append([v[da == q].mean() for q in dd])
            X[k] = np.array(M).T
        add(f"latency, {mon}", f"{dl} ms", dl, X)
# 3 market state at the start of the order. Cut points come from the ten days before each test window
fr = {
    c: {
        round(x["time"] / 3.6e6): float(x["fundingRate"]) * 1e4
        for x in json.load(open(f"{DATA}/dec2025/raw/funding_{c}.json"))
    }
    for c in CO
}
h0 = int(pd.Timestamp("2026-07-01").timestamp() // 3600)
for dl in (500, 900):
    F = orders(d=dl)
    F["fund"] = [fr[c].get(h0 + (a - 1) * 24 + b // 3600, np.nan) for c, a, b in zip(F.coin, F.day, F.sec)]
    q = {
        (c, b): np.nanquantile(
            [fr[c].get(h0 + (a - 1) * 24 + h, np.nan) for a in range(b - 10, b) for h in range(24)], [1 / 3, 2 / 3]
        )
        for c in CO
        for b in BK
    }
    F["c1_fund"] = [q[(c, b)][0] for c, b in zip(F.coin, F.block)]
    F["c2_fund"] = [q[(c, b)][1] for c, b in zip(F.coin, F.block)]
    F["c2_imb"] = F.c1_imb
    F["c1_imb"] = -F.c1_imb
    for s, nm in (
        ("vol", "Volatility (10 min)"),
        ("spread", "Bid-ask spread"),
        ("depth", "Best-level depth"),
        ("imb", "Queue imbalance against the order"),
        ("volume", "Trading volume (10 min)"),
        ("fund", "Last hourly funding rate"),
    ):
        z = (
            np.where(F[s] <= F["c1_" + s], 0, np.where(F[s] <= F["c2_" + s], 1, 2))
            if s != "fund"
            else np.where(F.fund < 0.1249, 0, np.where(F.fund <= 0.1251, 1, 2))
        )  # 0.125 bp per hour is the exchange's base rate, where the values pile up
        for i, t in enumerate(
            ("low", "middle", "high") if s != "fund" else ("below base rate", "at base rate", "above base rate")
        ):
            g = F[z == i]
            if len(g) < 2000:
                R.append(dict(group="market state", case=f"{nm}: {t}", latency_ms=dl, n_orders=len(g)))
                continue
            # by day: average the coins that have orders in this state
            m = {k: 2 * g.groupby(["day", "coin"])[f"{k}_cost"].mean().unstack("coin") for k in POL}
            r = dict(
                group="market state",
                case=f"{nm}: {t}",
                latency_ms=dl,
                n_orders=len(g),
                days=len(m["R"]),
                coins=",".join(m["R"].columns),
            )
            r.update({f"cost_{NAME[k]}": m[k].mean(1).mean() for k in POL})
            for k in "ABC":
                te = tests((m[k] - m["R"]).mean(1).dropna().values)
                r.update(
                    {
                        f"{NAME[k]}_minus_RL": te["mean"],
                        f"{NAME[k]}_lo": te["lo"],
                        f"{NAME[k]}_hi": te["hi"],
                        f"{NAME[k]}_t": te["t"],
                        f"{NAME[k]}_share_days": te["share_pos"],
                    }
                )
            R.append(r)
    # 4 time
    H8 = F[F.sec % 28800 == 0]
    H = F[F.sec % 3600 == 0]
    M = lambda g: {
        k: 2 * g.groupby(["day", "coin"])[f"{k}_cost"].mean().unstack("coin")[list(CO)].reindex(DAYS).values
        for k in POL
    }
    add("start time", "on the hour", dl, M(H), n=len(H))
    add("start time", "00, 08 and 16 UTC only", dl, M(H8), n=len(H8))
    a = M(F)
    x = a["C"] - a["R"]
    for nm, lo, hi in (("11-17 July", 11, 17), ("18-24 July", 18, 24), ("25-30 July", 25, 30)):
        j = [i for i, q_ in enumerate(DAYS) if lo <= q_ <= hi]
        add("week", nm, dl, {k: v[j] for k, v in a.items()})
    for i, c in enumerate(CO):
        add("leave one coin out", f"without {c}", dl, {k: np.delete(v, i, 1) for k, v in a.items()})
    y = x.mean(1)
    o = np.sort(y)[::-1]
    print(
        dl,
        "share of the total rule-RL saving from the best 3 of 19 days %.2f" % (o[:3].sum() / y.sum()),
        "by coin",
        (x.mean(0) / x.mean(0).sum()).round(2),
        "leave-one-day-out t min %.1f" % min(tests(np.delete(y, i))["t"] for i in range(len(y))),
        "best day share if equal %.2f" % (3 / 19),
    )
    for i, q_ in enumerate(DAYS):
        R.append(
            dict(
                group="day",
                case=f"2026-07-{q_:02d}",
                latency_ms=dl,
                **{f"cost_{NAME[k]}": a[k][i].mean() for k in POL},
                **{f"{NAME[k]}_minus_RL": (a[k] - a["R"])[i].mean() for k in "ABC"},
            )
        )
    # 5 fees: the saved fills keep their maker or taker label, only the fee changes
    for nm, (m, t, s) in {
        "base (1.5/4.5, spot 10)": (1.5, 4.5, 10.0),
        "base + BNB discount": (1.5, 4.5, 7.5),
        "middle tier (0.4/3.0, spot 3.1)": (0.4, 3.0, 3.1),
        "top tier (0.0/2.4, spot 2.3)": (0.0, 2.4, 2.3),
    }.items():
        X = {}
        for k in POL:
            mk = 2 * F.groupby(["day", "coin"])[f"{k}_maker"].mean().unstack("coin")[list(CO)].reindex(DAYS).values
            X[k] = a[k] - mk * (1.5 - m) - (2 - mk) * (4.5 - t) - 2 * (10 - s)
        add("fees", nm, dl, X)
R = pd.DataFrame(R)
R.to_csv(O + "rob_raw.csv", index=False)
pd.set_option("display.width", 250)
print(
    R[(R.group != "day")][
        [
            "group",
            "case",
            "latency_ms",
            "n_orders",
            "cost_RL",
            "Market_minus_RL",
            "Limit_minus_RL",
            "Limit_t",
            "Rule_minus_RL",
            "Rule_lo",
            "Rule_hi",
            "Rule_t",
            "net_equity_RL",
        ]
    ]
    .round(3)
    .to_string()
)
