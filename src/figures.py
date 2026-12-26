"""그래프 15개"""

from figure_style import *

T1 = pd.read_csv(O + "t1_raw.csv")
T2 = pd.read_csv(O + "t2_raw.csv")
T2 = T2[T2.basis_of_return == "equity"]
IV = pd.read_csv(O + "t3_raw.csv")
SE = pd.read_csv(O + "st_exec.csv")
RB = pd.read_csv(O + "rob_raw.csv")


def g1(d, p, c, T):
    return float(T[(T.latency_ms == d) & (T.policy == p)][c].iloc[0])


# 1
f, ax = plt.subplots(1, 2, figsize=(9, 2.9), sharex=True, sharey=True)
for a, d in zip(ax, (500, 900)):
    for i, p_ in enumerate(PN):
        m, lo, hi = [g1(d, p_, c, T1) for c in ("avg_cost_roundtrip_bp", "ci_lo", "ci_hi")]
        y = 3 - i
        a.plot([lo, hi], [y, y], color=COL[p_], lw=2.4, solid_capstyle="butt")
        a.plot(m, y, "o", ms=6, color=COL[p_])
        a.annotate(
            f"{m:.2f} ± {hi-m:.2f}",
            (m, y),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            fontsize=9.5,
            fontweight="bold" if p_ == "RL" else "normal",
        )
    a.set_yticks(range(4), PN[::-1])
    a.set_ylim(-0.5, 3.7)
    a.set_xlim(24.2, 30.3)
    a.set_title(f"{d} ms latency")
    a.set_xlabel("Average cost per round trip (bp, fees included), ± 95% CI")
    a.grid(axis="y", visible=False)
save(f, "figure_01_average_execution_cost")
# 2
f, ax = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for a, d in zip(ax, (500, 900)):
    v = [g1(d, p_, "avg_cost_roundtrip_bp", T1) for p_ in PN]
    s = [v[0] - v[1], v[1] - v[2], v[2] - v[3]]
    b = 0
    for i, (q, x) in enumerate(zip(("Limit", "Rule", "RL"), s)):
        a.bar(i, x, bottom=b, width=0.58, color=COL[q])
        a.annotate(f"+{x:.2f}", (i, b + x), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=9.5)
        a.plot([i + 0.29, i + 0.71], [b + x] * 2, color="#b5b4af", lw=0.8)
        b += x
    a.bar(3, b, width=0.58, color="#3a3a38")
    a.annotate(
        f"{b:.2f}", (3, b), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=9.5, fontweight="bold"
    )
    a.set_xticks(range(4), ["Market\nto Limit", "Limit\nto Rule", "Rule\nto RL", "Total\nsaving"])
    a.set_title(f"{d} ms latency")
    a.set_ylim(0, 5.7)
    a.grid(axis="x", visible=False)
ax[0].set_ylabel("Cumulative saving vs. Market\n(bp per round trip)")
save(f, "figure_02_incremental_cost_saving")
# 3 and drawdown
nav = pd.read_csv(O + "nav_raw.csv", parse_dates=["time_utc"])
n9 = nav[nav.latency_ms == 900].reset_index(drop=True)


def shade(a):
    for x in (("2025-12-01", "2026-01-01"), ("2026-07-01", "2026-08-01")):
        a.axvspan(pd.Timestamp(x[0]), pd.Timestamp(x[1]), color="#f1f0ec", zorder=0, lw=0)


def dates_(a):
    a.xaxis.set_major_locator(md.MonthLocator(bymonth=(1, 7)))
    a.xaxis.set_major_formatter(md.DateFormatter("%Y-%m"))
    a.grid(axis="x", visible=False)


f, ax = plt.subplots(1, 2, figsize=(10.4, 3.7), gridspec_kw=dict(wspace=0.42))
for p_ in PN:
    ax[0].plot(n9.time_utc, n9[p_] * 100, color=COL[p_], lw=2 if p_ == "RL" else 1.5, zorder=5 if p_ == "RL" else 3)
    ax[1].plot(
        n9.time_utc,
        n9[p_] / n9["T-bill"] * 100,
        color=COL[p_],
        lw=2 if p_ == "RL" else 1.5,
        zorder=5 if p_ == "RL" else 3,
    )
ax[0].plot(n9.time_utc, n9["T-bill"] * 100, color="#52514e", lw=1.3, ls=(0, (4, 3)))
e = n9.iloc[-1]
end = n9.time_utc.iloc[-1]
ax[0].annotate(
    f"RL {e.RL*100:.2f}\nRule {e.Rule*100:.2f}\nLimit {e.Limit*100:.2f}\nMarket {e.Market*100:.2f}",
    (end, e.RL * 100),
    xytext=(6, -2),
    textcoords="offset points",
    fontsize=8.5,
    va="center",
)
ax[0].annotate(
    f"T-bill {e['T-bill']*100:.2f}",
    (end, e["T-bill"] * 100),
    xytext=(6, -4),
    textcoords="offset points",
    fontsize=8.5,
    va="center",
)
x = e[PN] / e["T-bill"]
ax[1].annotate(
    f"RL {x.RL*100:.2f}\nRule {x.Rule*100:.2f}\nLimit {x.Limit*100:.2f}",
    (end, x.RL * 100),
    xytext=(6, 0),
    textcoords="offset points",
    fontsize=8.5,
    va="center",
)
ax[1].annotate(
    f"Market {x.Market*100:.2f}",
    (end, x.Market * 100),
    xytext=(6, -6),
    textcoords="offset points",
    fontsize=8.5,
    va="center",
)
ax[0].set_title("Net asset value")
ax[1].set_title("Net asset value relative to T-bill")
ax[0].set_ylabel("Start of 2025 = 100")
for a in ax:
    shade(a)
    dates_(a)
    a.tick_params(axis="x", labelsize=8.5)
f.legend(
    handles=[plt.Line2D([], [], color=COL[p_], lw=2, label=p_) for p_ in PN]
    + [
        plt.Line2D([], [], color="#52514e", lw=1.3, ls=(0, (4, 3)), label="T-bill"),
        plt.Rectangle((0, 0), 1, 1, color="#f1f0ec", label="Months not counted"),
    ],
    loc="upper center",
    ncol=6,
    bbox_to_anchor=(0.5, -0.02),
    fontsize=9,
)
save(f, "figure_03_cumulative_nav")
f, a = plt.subplots(figsize=(8, 3))
for p_ in PN:
    v = n9[p_] / n9["T-bill"]
    a.plot(
        n9.time_utc,
        (v / v.cummax() - 1) * 100,
        color=COL[p_],
        lw=1.8 if p_ == "RL" else 1.2,
        label=p_,
        zorder=5 if p_ == "RL" else 3,
    )
shade(a)
dates_(a)
a.set_ylabel("Drawdown of excess NAV (%)")
a.legend(ncol=4, loc="lower left", fontsize=9)
save(f, "figure_12_drawdown")
# 4
f, ax = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw=dict(width_ratios=[2.1, 1], wspace=0.28))
r = T2[(T2.latency_ms == 900) & (T2.policy == "RL")].iloc[0]
S = [
    ("Funding\nincome", r.funding_ret),
    ("Basis\nP&L", r.basis_ret),
    ("Trading\nfees", -r.trading_fee),
    ("Slippage", -r.slippage),
    ("Capital cost\n(T-bill)", -r.other_cost),
]
b = 0
for i, (n_, v) in enumerate(S):
    ax[0].bar(i, v, bottom=b, width=0.6, color="#00b894" if v > 0 else "#ec4647")
    ax[0].annotate(
        f"{v:+.2f}", (i, max(b, b + v)), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=9.5
    )
    ax[0].plot([i + 0.3, i + 0.7], [b + v] * 2, color="#b5b4af", lw=0.8)
    b += v
ax[0].bar(5, b, width=0.6, color=COL["RL"])
ax[0].annotate(
    f"{b:.2f}", (5, b), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=9.5, fontweight="bold"
)
ax[0].set_xticks(range(6), [s[0] for s in S] + ["Net"])
ax[0].set_ylabel("% of equity over the test period")
ax[0].set_title("RL, 900 ms: where the return comes from")
ax[0].grid(axis="x", visible=False)
ax[0].set_ylim(0, 4.4)
for i, p_ in enumerate(PN):
    v = g1(900, p_, "net_ret", T2)
    ax[1].bar(i, v, width=0.6, color=COL[p_])
    ax[1].annotate(f"{v:.3f}", (i, v), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=9.5)
ax[1].set_xticks(range(4), PN)
ax[1].set_title("Net return by policy")
ax[1].grid(axis="x", visible=False)
ax[1].set_ylim(0, 1.35)
save(f, "figure_04_pnl_decomposition")
# 5
rng = np.random.default_rng(SEED)
F = orders(d=900)
ev = sorted(
    [
        (i, c, s)
        for c in CO
        for i in range(len(ix))
        for s in (1, 0)
        if keep[i] and ((s and ent[c][i]) or (not s and (ext[c][i] or D[c]["last"].values[i] > 0)))
    ]
)
t = [pd.Timestamp(str(ix[i])[:16]) for i, _, _ in ev]
f, ax = plt.subplots(1, 3, figsize=(11, 3.3), gridspec_kw=dict(wspace=0.3))
G = {(c, s): F[(F.coin == c) & (F.side == s)] for c in CO for s in (1, 0)}
for a, (k, p_) in zip(ax, (("C", "Rule"), ("B", "Limit"), ("A", "Market"))):
    dm = []
    ds = []
    for i, c, s in ev:
        x = (G[(c, s)][f"{k}_cost"] - G[(c, s)]["R1_cost"]).values * 1e-4 * WQ * 1e5
        dm.append(
            (
                (G[(c, 1)][f"{k}_cost"] - G[(c, 1)].R_cost).groupby(G[(c, 1)].day).mean().mean()
                + (G[(c, 0)][f"{k}_cost"] - G[(c, 0)].R_cost).groupby(G[(c, 0)].day).mean().mean()
            )
            / 2
            * 1e-4
            * WQ
            * 1e5
        )
        ds.append(x[rng.integers(0, len(x), NB)])
    m = np.cumsum(dm)
    q = np.quantile(np.cumsum(ds, 0), [0.025, 0.975], axis=1)
    a.fill_between(t, q[0], q[1], step="post", color=COL["RL"], alpha=0.16, lw=0)
    a.step(t, m, where="post", color=COL["RL"], lw=2)
    a.axhline(0, color="#52514e", lw=0.9)
    shade(a)
    dates_(a)
    a.tick_params(axis="x", labelsize=8)
    a.set_title(f"RL minus {p_}")
    a.annotate(
        f"${m[-1]:.1f}",
        (t[-1], m[-1]),
        xytext=(-4, 8),
        textcoords="offset points",
        ha="right",
        fontsize=9.5,
        fontweight="bold",
    )
ax[0].set_ylabel("Cumulative extra P&L\n(USD per 100,000 USD of equity)")
save(f, "figure_05_incremental_cumulative_pnl")
# 6
f, a = plt.subplots(figsize=(7, 2.9))
w = 0.38
for j, d in enumerate((500, 900)):
    for i, p_ in enumerate(PN):
        v = g1(d, p_, "cfr", T2)
        y = 3 - i + (0.2 if j == 0 else -0.2)
        a.barh(y, v, height=0.34, color=COL[p_], alpha=1 if j == 0 else 0.55)
        a.annotate(f"{v:.1f}%  ({d} ms)", (v, y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8.8)
a.axvline(100, color="#52514e", lw=1.2, ls=(0, (4, 3)))
a.annotate(
    "100%: costs eat\nall funding income",
    (100, 3.2),
    xytext=(-6, 0),
    textcoords="offset points",
    ha="right",
    va="center",
    fontsize=8.8,
)
a.set_yticks(range(4), PN[::-1])
a.set_xlim(0, 105)
a.set_xlabel("Trading cost as a share of funding income (%)")
a.grid(axis="y", visible=False)
save(f, "figure_06_cost_to_funding_ratio")
# 7
f, a = plt.subplots(figsize=(8, 3.1))
mf = g1(900, "RL", "mean_funding", T2)
for i, p_ in enumerate(PN):
    y = 3 - i
    v = [g1(900, p_, c, T2) for c in ("be_trade", "be_post", "be_other")]
    a.plot([v[0], v[2]], [y, y], color="#d5d4cf", lw=1.5, zorder=1)
    for x, m in zip(v, ("o", "s", "D")):
        a.plot(x, y, m, ms=8, color=COL[p_], mec="white", mew=1)
        a.annotate(f"{x:.3f}", (x, y), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8.8)
a.axvline(mf, color="#52514e", lw=1.2, ls=(0, (4, 3)))
a.annotate(
    f"Average funding received\nwhile holding: {mf:.3f}",
    (mf, -0.05),
    xytext=(5, 0),
    textcoords="offset points",
    fontsize=8.8,
    va="center",
)
a.set_yticks(range(4), PN[::-1])
a.set_ylim(-0.5, 3.6)
a.set_xlim(0.15, 1.5)
a.set_xlabel("Break-even funding rate (bp per 8 hours), 900 ms")
a.grid(axis="y", visible=False)
a.legend(
    handles=[
        plt.Line2D([], [], marker=m, ls="", color="#52514e", ms=7, label=l_)
        for m, l_ in (
            ("o", "Trading cost only"),
            ("s", "+ capital cost, after realised basis"),
            ("D", "+ capital cost"),
        )
    ],
    loc="upper center",
    ncol=3,
    bbox_to_anchor=(0.45, -0.2),
    fontsize=9,
)
save(f, "figure_07_break_even_funding")
# 8
f, ax = plt.subplots(2, 2, figsize=(10, 4), gridspec_kw=dict(height_ratios=[1, 1.7], hspace=0.42, wspace=0.42))
for j, (src, cmpn, un) in enumerate(
    (
        (SE[SE.family == "Execution cost"], lambda q: f"{q} - RL", "Cost saving (bp per round trip)"),
        (
            pd.read_csv(O + "st_fund.csv").query("family=='Incremental return'"),
            lambda q: f"RL - {q}",
            "Extra annual return on equity (%p)",
        ),
    )
):
    for r_, qs in enumerate((("Market",), ("Limit", "Rule"))):
        a = ax[r_][j]
        lab = []
        y = 0
        for q in qs:
            for d in (500, 900):
                z = src[(src.comparison == cmpn(q)) & (src.latency_ms == d)].iloc[0]
                a.plot([z.lo, z.hi], [-y] * 2, color=COL["RL"], lw=2.4, solid_capstyle="butt")
                a.plot(z["mean"], -y, "o" if d == 500 else "D", ms=5.5, color=COL["RL"])
                a.annotate(
                    f"{z['mean']:.2f}" if j == 0 else f"{z['mean']:.4f}",
                    (z["mean"], -y),
                    xytext=(0, 8),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8.8,
                )
                lab.append(f"vs {q}, {d} ms")
                y += 1
        a.axvline(0, color="#52514e", lw=1)
        a.set_yticks([-i for i in range(y)], lab)
        a.set_ylim(-y + 0.4, 0.75)
        a.grid(axis="y", visible=False)
        a.set_xlim(left=0 - 0.04 * a.get_xlim()[1])
    ax[0][j].set_title("Execution cost" if j == 0 else "Funding arbitrage return")
    ax[1][j].set_xlabel(un)
save(f, "figure_08_confidence_intervals")
# 9 market states
M = RB[(RB.group == "market state") & (RB.latency_ms == 900) & RB.Rule_minus_RL.notna()]
nm = [n for n in dict.fromkeys(M.case.str.split(": ").str[0]) if "funding" not in n]
Z = np.array([[M[M.case == f"{n}: {t}"].Rule_minus_RL.iloc[0] for t in ("low", "middle", "high")] for n in nm])
f, a = plt.subplots(figsize=(6.4, 3.3))
cm = matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#e8f1fc", "#7fb2ee", "#1b5fb0"])
h = a.imshow(Z, cmap=cm, vmin=0.08, vmax=0.24, aspect="auto")
for i in range(len(nm)):
    for j in range(3):
        z = M[M.case == f"{nm[i]}: {('low','middle','high')[j]}"].iloc[0]
        a.text(
            j,
            i,
            f"{Z[i,j]:.2f}" + ("" if z.Rule_lo > 0 else " (n.s.)"),
            ha="center",
            va="center",
            color="white" if Z[i, j] > 0.17 else "#191919",
            fontsize=9.5,
        )
a.set_xticks(range(3), ("Low", "Middle", "High"))
a.set_yticks(range(len(nm)), nm)
a.grid(False)
a.tick_params(length=0)
[s.set_visible(False) for s in a.spines.values()]
c_ = f.colorbar(h, ax=a, shrink=0.85)
c_.set_label("Rule minus RL (bp per round trip)")
c_.outline.set_visible(False)
save(f, "figure_09_market_state_heatmap")
# 10 days
f, ax = plt.subplots(2, 1, figsize=(9, 4), sharex=True, gridspec_kw=dict(hspace=0.35))
Dd = RB[(RB.group == "day") & (RB.latency_ms == 900)]
for a, p_ in zip(ax, ("Rule", "Limit")):
    v = Dd[f"{p_}_minus_RL"].values
    a.bar(range(len(v)), v, width=0.7, color=[COL["RL"] if q > 0 else "#ec4647" for q in v])
    a.axhline(v.mean(), color="#52514e", lw=1.1, ls=(0, (4, 3)))
    a.axhline(0, color="#52514e", lw=0.8)
    a.set_title(f"{p_} minus RL, 900 ms (mean {v.mean():.2f}, positive on {(v>0).sum()} of {len(v)} days)")
    a.set_ylabel("bp per round trip")
    a.grid(axis="x", visible=False)
ax[1].set_xticks(range(len(Dd)), [c[-2:] for c in Dd.case])
ax[1].set_xlabel("Day of July 2026 (28 July left out: incomplete records)")
save(f, "figure_10_daily_saving")
# 11 distribution
f, a = plt.subplots(figsize=(7.6, 3.3))
bn = np.arange(9, 20.01, 0.2)
for k, p_ in (("B", "Limit"), ("C", "Rule"), ("R1", "RL")):
    h, _ = np.histogram(F[f"{k}_cost"].clip(9, 20), bn)
    a.step(bn[:-1], h / len(F) * 100, where="post", color=COL[p_], lw=2 if p_ == "RL" else 1.4, label=p_)
a.set_xlabel("Cost of one order (bp, fees included), 900 ms")
a.set_ylabel("Share of orders (%)")
a.legend(fontsize=9)
a.set_xlim(9, 20)
save(f, "figure_11_cost_distribution")
# 13 order size, 14 latency
f, a = plt.subplots(figsize=(7.6, 3.5))
Y = RB[(RB.group == "order size") & (RB.latency_ms == 900)]
xs = range(5)
for p_ in ("Limit", "Rule"):
    a.plot(xs, Y[f"{p_}_minus_RL"], "-o", color=COL[p_], lw=2, ms=7, mec="white")
    a.fill_between(xs, Y[f"{p_}_lo"], Y[f"{p_}_hi"], color=COL[p_], alpha=0.15, lw=0)
a.axhline(0, color="#52514e", lw=1)
a.set_xticks(xs, ["$1k", "$10k", "$50k", "$100k", "$250k"])
a.set_xlabel("Size of one order")
a.set_ylabel("Benchmark minus RL\n(bp per round trip)")
a.text(4.05, Y.Limit_minus_RL.iloc[-1], "vs Limit", va="center", fontsize=9.5)
a.text(4.05, Y.Rule_minus_RL.iloc[-1], "vs Rule", va="center", fontsize=9.5)
a.text(0, -0.75, "Below zero: RL is more expensive", fontsize=9)
a.set_xlim(-0.2, 4.6)
save(f, "figure_13_order_size")
f, ax = plt.subplots(1, 2, figsize=(9.4, 3.3), sharey=True, gridspec_kw=dict(wspace=0.12))
for a, m in zip(ax, ("July 2026", "December 2025")):
    Y = RB[RB.group == f"latency, {m}"]
    for p_ in ("Limit", "Rule"):
        a.plot(Y.latency_ms, Y[f"{p_}_minus_RL"], "-o", color=COL[p_], lw=2, ms=7, mec="white", label=f"vs {p_}")
        a.fill_between(Y.latency_ms, Y[f"{p_}_lo"], Y[f"{p_}_hi"], color=COL[p_], alpha=0.15, lw=0)
    a.set_title(m + (" (test month)" if m[0] == "J" else " (design month)"))
    a.set_xlabel("Latency (ms)")
    a.set_xticks([200, 500, 900, 1200, 1500])
    a.set_ylim(0, 1.3)
ax[0].set_ylabel("Benchmark minus RL\n(bp per round trip)")
ax[0].legend(fontsize=9.5)
save(f, "figure_14_latency")
# 15 quarters
L = leg(900, "R")
R_, y = additive(L)
net = sum(sum(y[c][q] for q in ("fund", "basis", "fee", "slip", "cap")) for c in CO)
qt = pd.PeriodIndex(ix.tz_localize(None), freq="Q")
mf_ = np.mean([D[c].z.values for c in CO], 0) * 1e4
tb = (
    pd.DataFrame(dict(q=qt, net=net * keep * WQ * 100, f=mf_, held=np.mean([D[c].q.values for c in CO], 0)))
    .groupby("q")
    .agg(net=("net", "sum"), f=("f", "mean"), held=("held", "mean"))
)
tb.to_csv(O + "quarter_raw.csv")
f, ax = plt.subplots(2, 1, figsize=(8, 4), sharex=True, gridspec_kw=dict(hspace=0.32))
ax[0].bar(range(len(tb)), tb.f, width=0.62, color="#8a8984")
ax[0].set_title("Average funding rate, three coins (bp per 8 hours)")
ax[1].bar(range(len(tb)), tb.net, width=0.62, color=[COL["RL"] if v > 0 else "#ec4647" for v in tb.net])
ax[1].axhline(0, color="#52514e", lw=0.8)
ax[1].set_title("Net return of the RL strategy (% of equity in the quarter)")
ax[1].set_xticks(range(len(tb)), [f"{p_.year} Q{p_.quarter}" for p_ in tb.index])
for a, c in zip(ax, ("f", "net")):
    a.grid(axis="x", visible=False)
    [
        a.annotate(f"{v:.2f}", (i, max(v, 0)), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)
        for i, v in enumerate(tb[c])
    ]
    a.margins(y=0.18)
save(f, "figure_15_funding_level_and_profit")
print(tb.round(3).to_string())
