"""다섯 지연의 체결 성과, 투자 성과, 강화학습의 추가 몫 (2026년 7월)

판정에는 500ms와 900ms만 쓴다. 200, 1200, 1500ms는 민감도 분석이다.
"""

from paths import DATA, RESULTS, SRC
from analyze_funding import *

LATENCIES = (200, 500, 900, 1200, 1500)
ROLE = {d: "test" if d in (500, 900) else "sensitivity" for d in LATENCIES}
TRIPS = np.array([TR[c] for c in CO])


def execution(F, k):
    pool = lambda q: np.concatenate([F["R1_" + q], F["R2_" + q]]) if k == "R" else F[f"{k}_{q}"].values
    mean = lambda q: 2 * daily(F, f"{k}_{q}").mean(1).mean()
    c = pool("cost")
    m, s = nw(daily(F, f"{k}_cost").mean(1).values * 2)
    v = np.quantile(c, 0.95)
    maker = pool("maker")
    return {
        "Number of Orders": len(F),
        "Average Execution Cost, round trip (bp)": m,
        "  95% CI low": m - 1.96 * s,
        "  95% CI high": m + 1.96 * s,
        "Median Execution Cost, one order (bp)": np.median(c),
        "Std. of Execution Cost, one order (bp)": c.std(ddof=1),
        "Trading Fee, round trip (bp)": mean("fee"),
        "Execution Slippage, round trip (bp)": m - mean("fee"),
        "Maker Fill Ratio (%)": maker.mean() * 100,
        "Taker Fill Ratio (%)": 100 - maker.mean() * 100,
        "Forced Execution Ratio (%)": pool("forced").mean() * 100,
        "Taker by choice before the deadline (%)": pool("early_taker").mean() * 100,
        "Average Execution Time (ms)": pool("t_done_ms").mean(),
        "95th Percentile Cost, one order (bp)": v,
        "Expected Shortfall 95%, one order (bp)": c[c >= v].mean(),
    }


def sides(F, k):
    o = {}
    for c in CO:
        g = F[F.coin == c]
        q = lambda s, col: float(g[g.side == s].groupby("day")[f"{k}_{col}"].mean().mean())
        o[c] = {s: (q(s, "cost"), q(s, "fee")) for s in (1, 0)}
    return o


def funding(o):
    R, y = additive(o)
    part = ("fund", "basis", "fee", "slip", "cap")
    tot = {q: sum(R[c][q] for c in CO) for q in part}
    x = day(sum(sum(y[c][q] for q in part) for c in CO))
    f = perf(x * WQ)
    cost = -(tot["fee"] + tot["slip"])
    held = sum(R[c]["settle"] for c in CO) / 8
    net = sum(tot.values())
    return cost, {
        "Funding Return (%)": tot["fund"] * WQ * 100,
        "Basis P&L (%)": tot["basis"] * WQ * 100,
        "Trading Fee (%)": -tot["fee"] * WQ * 100,
        "Execution Slippage (%)": -tot["slip"] * WQ * 100,
        "Total Trading Cost (%)": cost * WQ * 100,
        "Other Cost: T-bill on tied capital (%)": -tot["cap"] * WQ * 100,
        "Net Return (%)": net * WQ * 100,
        "Annualized Net Return, simple (%)": net * WQ / YR * 100,
        "Annualized Net Return on notional, simple (%)": net / 3 / YR * 100,
        "Annualized Volatility (%)": f["vol"],
        "Sharpe Ratio (excess over T-bill)": f["sharpe"],
        "Maximum Drawdown (%)": f["mdd"],
        "Net Return t-statistic (Newey-West)": f["t"],
        "Net Return p-value (one-sided)": f["p"],
        "Cost-to-Funding Ratio (%)": cost / tot["fund"] * 100,
        "Break-even Funding Rate, trading cost only (bp/8h)": cost / held * 1e4,
    }


if __name__ == "__main__":
    E, T = [], []
    for d in LATENCIES:
        F = orders(d=d, folder="orders_latency")
        ex = {k: execution(F, k) for k in POL}
        res = {k: funding(sides(F, k)) for k in POL}
        for part, tab in (("Execution", ex), ("Funding (equity)", {k: v[1] for k, v in res.items()})):
            for m in tab["A"]:
                row = dict(section=part, latency_ms=d, role=ROLE[d], Metrics=m)
                E.append(row | {NAME[k]: tab[k][m] for k in POL})
        for k in "ABC":
            X = 2 * (daily(F, f"{k}_cost") - daily(F, "R_cost"))[list(CO)]
            t = tests(X.mean(1).values)
            saved_cost = res[k][0] - res["R"][0]
            T.append(
                dict(
                    latency_ms=d,
                    role=ROLE[d],
                    comparison=f"{NAME[k]} - RL",
                    **{
                        q: t[q]
                        for q in ("N", "mean", "se", "lo", "hi", "t", "p", "boot_lo", "boot_hi", "p_boot", "p_wilcoxon")
                    },
                    days_cheaper=int((X.mean(1) > 0).sum()),
                    cost_reduction_pct=saved_cost / res[k][0] * 100,
                    extra_return_equity_pp_year=saved_cost * WQ / YR * 100,
                    extra_return_notional_pp_year=saved_cost / 3 / YR * 100,
                    extra_pnl_per_100k_usd=saved_cost * WQ * 1e5,
                )
            )
        print(d, {NAME[k]: round(ex[k]["Average Execution Cost, round trip (bp)"], 2) for k in POL}, flush=True)
    E, T = pd.DataFrame(E), pd.DataFrame(T)
    for name, col in (
        ("02_execution_performance", "Execution"),
        ("03_funding_arbitrage_performance", "Funding (equity)"),
    ):
        old = pd.read_csv(f"{RESULTS}/{name}.csv")
        if "return_basis" in old:
            old = old[old.return_basis == "equity"]
        j = E[E.section == col].merge(old, on=["latency_ms", "Metrics"], suffixes=("", "_old"))
        gap = max(abs(j[NAME[k]] - j[NAME[k] + "_old"]).max() for k in POL)
        print(name, "같은 지표", len(j), "최대 차이 %.1e" % gap)
    E.to_csv(f"{RESULTS}/10_latency_performance.csv", index=False)
    T.to_csv(f"{RESULTS}/11_latency_comparison.csv", index=False)
