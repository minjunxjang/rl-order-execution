"""펀딩 차익거래 성과와 강화학습의 추가 몫"""

from paths import DATA, RESULTS, SRC

# funding arbitrage: additive accounting (experiment A) and full dollar simulation with compounding and sampled fills (experiment B)
from stats_tools import *
from funding_accounting import frame, LAM, PER, S0

O = f"{DATA}/analysis/"
W = {c: 1 / sum(1 + S0[x]["mu"] for x in CO) for c in CO}
WQ = W["BTC"]  # equal notional per coin; all three positions together use all equity
D = {c: frame(c) for c in CO}
ix = D["BTC"].index
ex = ((ix.year == 2025) & (ix.month == 12)) | ((ix.year == 2026) & (ix.month == 7))
keep = ~ex
YR = keep.sum() / 1095
dates = np.array([str(t)[:10] for t in ix])
dk = np.unique(dates[keep])
print(
    "equity per unit notional",
    {c: round(1 + S0[c]["mu"], 3) for c in CO},
    "notional per coin / equity %.4f" % WQ,
    "all three %.4f" % (3 * WQ),
    "years %.4f" % YR,
    "days",
    len(dk),
)
RF = D["BTC"].r.values * PER


def leg(d, k):
    F = orders(d=d)
    o = {}
    for c in CO:
        g = F[F.coin == c]
        q = lambda s, col: float(g[g.side == s].groupby("day")[f"{k}_{col}"].mean().mean())
        o[c] = {s: (q(s, "cost"), q(s, "fee")) for s in (1, 0)}
    return o


def additive(o, mask=keep, w=None):
    """simple sums per unit of notional by coin; entry and exit each pay half of the average round trip, as in the existing test"""
    R = {}
    y = {}
    for c in CO:
        d = D[c]
        rt = o[c][1][0] + o[c][0][0]
        fee = o[c][1][1] + o[c][0][1]
        tr = (d.ent + d.ext + d["last"]).values / 2
        y[c] = dict(
            fund=d.fund.values,
            basis=d.basis.values,
            fee=-tr * fee * 1e-4,
            slip=-tr * (rt - fee) * 1e-4,
            cap=-d.cap.values,
            tr=tr,
        )
        R[c] = {k: v[mask].sum() for k, v in y[c].items()}
        R[c].update(entries=int(d.ent[mask].sum()), settle=int(d.q[mask].sum() * 8), rt=rt, fee_rt=fee)
    return R, y


def day(v):
    return pd.Series(v[keep]).groupby(dates[keep]).sum().reindex(dk).values


def perf(x, ann=365):
    c = np.cumsum(x)
    q = np.quantile(x, 0.05)
    m, s = nw(x)
    return dict(
        vol=x.std(ddof=1) * ann**0.5 * 100,
        sharpe=x.mean() / x.std(ddof=1) * ann**0.5,
        mdd=(c - np.maximum.accumulate(np.r_[0, c])[1:]).min() * 100,
        worst=x.min() * 100,
        es95=x[x <= q].mean() * 100,
        t=m / s,
        p=norm.sf(m / s),
        ann=m * len(x) / YR * 100,
        ann_se=s * len(x) / YR * 100,
    )


TR = {c: float((D[c].ent + D[c].ext + D[c]["last"])[keep].sum() / 2) for c in CO}
ent = {c: D[c].ent.values > 0 for c in CO}
ext = {c: D[c].ext.values > 0 for c in CO}


def dollars(cost, B=1, skip=None):
    """experiment B. Start with 1 dollar; size of a position is set from equity at entry and the coin quantity is then fixed; idle cash earns the T-bill.
    cost(c,side,k) gives the cost in bp of the k-th entry (side 1) or exit (side 0) as an array (policies, draws)"""
    use = keep if skip is None else skip
    E = np.ones((len(POL), B))
    bench = 1.0
    q = {c: None for c in CO}
    n = {c: 0 for c in CO}
    path = []
    bp = []
    for i in range(len(ix)):
        gain = 0.0
        tied = 0.0
        for c in CO:
            d = D[c]
            s = SP[c][i]
            if ent[c][i]:
                q[c] = WQ * E / s
                if use[i]:
                    gain = gain - cost(c, 1, n[c]) * 1e-4 * q[c] * s
            if ext[c][i]:
                if use[i]:
                    gain = gain - cost(c, 0, n[c]) * 1e-4 * q[c] * s
                q[c] = None
                n[c] += 1
            if q[c] is not None:
                tied = tied + q[c] * s * TI[c][i]
                gain = gain + q[c] * s * GR[c][i]
        if use[i]:
            E = E + gain + (E - tied) * RF[i]
            bench *= 1 + RF[i]
        path.append(E.copy())
        bp.append(bench)
    for c in CO:
        if q[c] is not None:
            E = E - cost(c, 0, n[c]) * 1e-4 * q[c] * SP[c][-1]
    path[-1] = E.copy()
    return path, np.array(bp)


SP = {c: D[c].S.values for c in CO}
TI = {c: D[c].tied.values for c in CO}
GR = {c: (D[c].fund + D[c].basis).values for c in CO}
if __name__ == "__main__":
    T2 = []
    DR = []
    IV = []
    ST = []
    A = {}
    print("round trips in the test", TR)
    for dl in (500, 900):
        L = {k: leg(dl, k) for k in POL}
        X = {}
        for k in POL:
            R, y = additive(L[k])
            A[(dl, k)] = (R, y)
            tot = {q: sum(R[c][q] for c in CO) for q in ("fund", "basis", "fee", "slip", "cap")}
            net = sum(tot.values())
            X[k] = day(sum(sum(y[c][q] for q in ("fund", "basis", "fee", "slip", "cap")) for c in CO))
            pn = perf(X[k] / 3)
            pe = perf(X[k] * WQ)
            cost = -(tot["fee"] + tot["slip"])
            hold = sum(R[c]["settle"] for c in CO) / 8
            for base, w, pf in (("equity", WQ, pe), ("notional", 1 / 3, pn)):
                T2.append(
                    dict(
                        latency_ms=dl,
                        policy=NAME[k],
                        basis_of_return=base,
                        signals_checked=int(keep.sum()) * 3,
                        completed_trades=sum(R[c]["entries"] for c in CO),
                        funding_settlements=sum(R[c]["settle"] for c in CO),
                        funding_ret=tot["fund"] * w * 100,
                        basis_ret=tot["basis"] * w * 100,
                        gross_ret=(tot["fund"] + tot["basis"]) * w * 100,
                        trading_fee=-tot["fee"] * w * 100,
                        slippage=-tot["slip"] * w * 100,
                        trading_cost=cost * w * 100,
                        other_cost=-tot["cap"] * w * 100,
                        net_ret=net * w * 100,
                        ann_simple=net * w / YR * 100,
                        ann_compound=(np.prod(1 + X[k] * w) ** (1 / YR) - 1) * 100,
                        turnover=4 * sum(TR.values()) * w / YR,
                        turnover_perp=2 * sum(TR.values()) * w / YR,
                        vol=pf["vol"],
                        sharpe=pf["sharpe"],
                        mdd=pf["mdd"],
                        worst_day=pf["worst"],
                        es95=pf["es95"],
                        max_margin_util=max(D[c].util.max() for c in CO) * 100,
                        cfr=cost / tot["fund"] * 100,
                        fcr=100.0,
                        be_trade=cost / hold * 1e4,
                        be_other=(cost - tot["cap"]) / hold * 1e4,
                        be_post=(cost - tot["cap"] - tot["basis"]) / hold * 1e4,
                        mean_funding=tot["fund"] / hold * 1e4,
                        t=pf["t"],
                        p=pf["p"],
                        ann_se=pf["ann_se"],
                    )
                )
            for i, dd in enumerate(dk):
                DR.append((dd, dl, NAME[k], X[k][i] / 3, X[k][i] * WQ))
        F = orders(d=dl)
        dc = {
            k: np.c_[[2 * F[F.coin == c].groupby("day")[f"{k}_cost"].mean()[DAYS].values for c in CO]].T for k in POL
        }  # days x coins
        w = np.array([TR[c] for c in CO])
        for k in "ABC":
            s = (dc[k] - dc["R"]) @ w * 1e-4
            te = tests(s * WQ / YR * 100)
            tn = tests(s / 3 / YR * 100)
            pd_ = tests((X["R"] - X[k]) * WQ, 10)
            RK = A[(dl, k)][0]
            RR = A[(dl, "R")][0]
            ck = -sum(RK[c]["fee"] + RK[c]["slip"] for c in CO)
            cr = -sum(RR[c]["fee"] + RR[c]["slip"] for c in CO)
            f = sum(RR[c]["fund"] for c in CO)
            hold = sum(RR[c]["settle"] for c in CO) / 8
            a, b = [
                next(
                    t
                    for t in T2
                    if t["latency_ms"] == dl and t["policy"] == NAME[q] and t["basis_of_return"] == "equity"
                )
                for q in (k, "R")
            ]
            IV.append(
                dict(
                    latency_ms=dl,
                    comparison=f"RL vs {NAME[k]}",
                    cost_saving_equal_weight_bp=(dc[k] - dc["R"]).mean(),
                    cost_saving_trade_weighted_bp=(ck - cr) / sum(TR.values()) * 1e4,
                    total_cost_reduction_pct=(1 - cr / ck) * 100,
                    period_ret_pp=(ck - cr) * WQ * 100,
                    ann_ret_pp=(ck - cr) * WQ / YR * 100,
                    ann_ret_notional_pp=(ck - cr) / 3 / YR * 100,
                    pnl_per_100k_usd_equity=(ck - cr) * WQ * 1e5,
                    pnl_per_trade_bp_notional=(ck - cr) / sum(TR.values()) * 1e4,
                    d_sharpe=b["sharpe"] - a["sharpe"],
                    mdd_reduction_pp=abs(a["mdd"]) - abs(b["mdd"]),
                    cfr_reduction_pp=(ck - cr) / f * 100,
                    be_reduction_bp=(ck - cr) / hold * 1e4,
                    ci_lo_ann_pp=te["lo"],
                    ci_hi_ann_pp=te["hi"],
                    t_cost_sample=te["t"],
                    p_cost_sample=te["p"],
                    boot_lo=te["boot_lo"],
                    boot_hi=te["boot_hi"],
                    p_boot=te["p_boot"],
                    t_daily_returns=pd_["t"],
                    p_daily=pd_["p"],
                    days_nonzero=int(((X["R"] - X[k]) != 0).sum()),
                )
            )
            ST.append(
                dict(
                    family="Incremental return",
                    latency_ms=dl,
                    comparison=f"RL - {NAME[k]}",
                    unit="%p of equity per year",
                    sample="July day of measured cost (trades fixed)",
                    **te,
                )
            )
        for k in POL:
            ST.append(
                dict(
                    family="Net return",
                    latency_ms=dl,
                    comparison=f"{NAME[k]} net > 0",
                    unit="% of equity per day",
                    sample="day (2025-01..2026-11)",
                    **tests(X[k] * WQ * 100, 10),
                )
            )
        A[(dl, "X")] = X
    T2, IV, ST = map(pd.DataFrame, (T2, IV, ST))
    IV["p_holm"] = holm(IV.p_cost_sample)
    e = ST.family == "Incremental return"
    ST.loc[e, "p_holm"] = holm(ST.loc[e, "p"])
    ST.loc[~e, "p_holm"] = holm(ST.loc[~e, "p"])
    T2.to_csv(O + "t2_raw.csv", index=False)
    IV.to_csv(O + "t3_raw.csv", index=False)
    ST.to_csv(O + "st_fund.csv", index=False)
    pd.DataFrame(
        DR, columns=["date", "latency_ms", "policy", "net_excess_return_on_notional", "net_excess_return_on_equity"]
    ).to_csv(O + "daily_raw.csv", index=False)
    print(T2[T2.basis_of_return == "equity"].set_index(["latency_ms", "policy"]).T.to_string())
    print(
        T2[T2.basis_of_return == "notional"]
        .set_index(["latency_ms", "policy"])[
            [
                "funding_ret",
                "basis_ret",
                "trading_cost",
                "other_cost",
                "net_ret",
                "ann_simple",
                "ann_compound",
                "t",
                "vol",
                "mdd",
            ]
        ]
        .T.to_string()
    )
    print(IV.set_index(["latency_ms", "comparison"]).T.to_string())
    print(ST[["latency_ms", "comparison", "mean", "t", "p", "boot_lo", "boot_hi", "p_boot", "p_wilcoxon"]].to_string())
