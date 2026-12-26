"""체결 성과 표와 검정"""

from paths import DATA, RESULTS, SRC
from stats_tools import *

O = f"{DATA}/analysis/"
T1 = []
ST = []
OL = []
for d in (500, 900):
    F = orders(d=d)
    n = len(F)
    print(d, "orders", n)
    for k in POL:
        pool = lambda q: np.concatenate([F["R1_" + q], F["R2_" + q]]) if k == "R" else F[f"{k}_{q}"].values
        c = pool("cost")
        D = daily(F, f"{k}_cost").mean(1).values * 2
        m, s = nw(D)
        v = np.quantile(c, 0.95)
        fee = daily(F, f"{k}_fee").mean(1).mean() * 2
        mk = pool("maker")
        W = {"BTC": 4, "ETH": 5, "SOL": 9}
        g = F.groupby("coin")[f"{k}_cost"].mean() * 2
        T1.append(
            dict(
                latency_ms=d,
                policy=NAME[k],
                orders=n,
                avg_cost_roundtrip_bp=m,
                ci_lo=m - 1.96 * s,
                ci_hi=m + 1.96 * s,
                avg_cost_per_order_bp=c.mean(),
                notional_weighted_per_order_bp=c.mean(),
                strategy_weighted_roundtrip_bp=sum(W[x] * g[x] for x in W) / 18,
                median_per_order_bp=np.median(c),
                std_per_order_bp=c.std(ddof=1),
                fee_roundtrip_bp=fee,
                slippage_roundtrip_bp=m - fee,
                perp_spread_rt=2 * daily(F, f"{k}_perp_spread").mean(1).mean(),
                spot_spread_rt=2 * daily(F, f"{k}_spot_spread").mean(1).mean(),
                maker_ratio_pct=mk.mean() * 100,
                taker_ratio_pct=100 - mk.mean() * 100,
                fill_rate_pct=100.0,
                forced_pct=pool("forced").mean() * 100,
                early_taker_pct=pool("early_taker").mean() * 100,
                avg_time_ms=pool("t_done_ms").mean(),
                max_time_ms=pool("t_done_ms").max(),
                p95_cost_per_order_bp=v,
                es95_per_order_bp=c[c >= v].mean(),
                mark5_maker_bp=pool("mark5")[mk == 1].mean() if (mk == 1).any() else np.nan,
                mark60_maker_bp=pool("mark60")[mk == 1].mean() if (mk == 1).any() else np.nan,
            )
        )
        T1[-1]["delay_and_drift_rt"] = (
            T1[-1]["slippage_roundtrip_bp"] - T1[-1]["perp_spread_rt"] - T1[-1]["spot_spread_rt"]
        )
    for k in "ABC":
        X = 2 * (daily(F, f"{k}_cost") - daily(F, "R_cost"))
        x = X.mean(1).values
        ST.append(
            dict(
                family="Execution cost",
                latency_ms=d,
                comparison=f"{NAME[k]} - RL",
                unit="bp per round trip",
                sample="day (3-coin mean)",
                **tests(x),
            )
        )
        print(
            d,
            k,
            {
                q: round(float(v), 4)
                for q, v in ST[-1].items()
                if q in ("mean", "t", "p", "p_boot", "p_wilcoxon", "boot_lo", "boot_hi", "t_paired")
            },
            "acf1 %.2f" % np.corrcoef(x[1:], x[:-1])[0, 1],
            "coin corr",
            X.corr().values[np.triu_indices(3, 1)].round(2),
        )
        H = F.assign(h=F.day * 24 + F.sec // 3600)
        h = (
            2
            * (H.groupby(["h", "coin"])[f"{k}_cost"].mean() - H.groupby(["h", "coin"])["R_cost"].mean())
            .unstack("coin")
            .mean(1)
            .values
        )
        m, s = nw(h, 24)
        ci, pb = boot(h, 24)
        print(
            "    hourly N",
            len(h),
            "mean %.3f NW(24) t %.1f boot(24) ci [%.3f, %.3f]" % (m, m / s, *ci),
            "block lengths 1,2,5 days",
            [boot(x, b)[0].round(3).tolist() for b in (1, 2, 5)],
        )
        ST[-1].update(hour_t=m / s, hour_lo=ci[0], hour_hi=ci[1])
        for c in CO:
            ST.append(
                dict(
                    family="Execution cost by coin",
                    latency_ms=d,
                    comparison=f"{NAME[k]} - RL, {c}",
                    unit="bp per round trip",
                    sample="day",
                    **tests(X[c].values),
                )
            )
    G = F[["coin", "day", "sec", "side"]].copy()
    G.insert(0, "latency_ms", d)
    G["perp_side"] = np.where(G.side == 1, "sell", "buy")
    G["start_utc"] = [f"2026-07-{a:02d} {b//3600:02d}:{b//60%60:02d}" for a, b in zip(G.day, G.sec)]
    for k, nm in (("A", "market"), ("B", "limit"), ("C", "rule"), ("R1", "rl_run1"), ("R2", "rl_run2")):
        for q in ("cost", "fee", "maker", "t_done_ms"):
            G[f"{nm}_{q}"] = F[f"{k}_{q}"].round(4 if q == "cost" else 2 if q != "t_done_ms" else 0)
    G["rule_minus_rl_bp"] = (F.C_cost - F.R_cost).round(4)
    G["limit_minus_rl_bp"] = (F.B_cost - F.R_cost).round(4)
    OL.append(G.drop(columns=["day", "sec", "side"]))
T1 = pd.DataFrame(T1)
T1.to_csv(O + "t1_raw.csv", index=False)
ST = pd.DataFrame(ST)
e = ST.family == "Execution cost"
ST.loc[e, "p_holm"] = holm(ST.loc[e, "p"])
e = ~e
ST.loc[e, "p_holm"] = holm(ST.loc[e, "p"])
ST.to_csv(O + "st_exec.csv", index=False)
pd.concat(OL).to_csv(O + "09_order_level_comparison.csv", index=False)
print(T1.set_index(["latency_ms", "policy"]).T.round(3).to_string())
