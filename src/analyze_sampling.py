"""18번의 거래를 다시 뽑는 모의실험"""

# experiment B, sampled fills, alternative costs, and the sources of the difference from the additive result
from analyze_funding import *

rng = np.random.default_rng(SEED)
OUT = {}
rows = []
A4 = [float(sum((D[c].fund + D[c].basis - D[c].cap).values[keep].sum() for c in CO))]


def summary(E, b, tag, dl):
    e = E[-1].mean(1)
    x = (e / b[-1]) ** (1 / YR) - 1
    print(
        tag,
        dl,
        {NAME[k]: "final %.5f excess %.4f%%/yr" % (e[i], x[i] * 100) for i, k in enumerate(POL)},
        "T-bill %.5f" % b[-1],
        "RL-Rule %.5f%%p RL-Limit %.5f RL-Market %.5f" % tuple((x[3] - x[j]) * 100 for j in (2, 1, 0)),
    )
    return e, x


nav = []
for dl in (500, 900):
    L = {k: leg(dl, k) for k in POL}
    avg = lambda c, s, k: np.array([[(L[p][c][1][0] + L[p][c][0][0]) / 2] for p in POL])
    E, b = dollars(avg)
    e, x = summary(E, b, "average cost", dl)
    OUT[f"B_mean_{dl}"] = dict(final=e.tolist(), excess=(x * 100).tolist(), tbill=float(b[-1]))
    for i, t in enumerate(ix):
        nav.append((str(t)[:16], dl, int(keep[i]), *E[i][:, 0], b[i]))
    # sampled fills: every entry and exit draws one real July order of the same coin and side, the same one for all policies
    F = orders(d=dl)
    M = {
        (c, s): np.stack(
            [
                (
                    F[(F.coin == c) & (F.side == s)][f"{k}_cost"].values
                    if k != "R"
                    else F[(F.coin == c) & (F.side == s)]["R1_cost"].values
                )
                for k in POL
            ]
        )
        for c in CO
        for s in (1, 0)
    }
    J = {(c, s): rng.integers(0, M[(c, s)].shape[1], (12, NB)) for c in CO for s in (1, 0)}
    E, b = dollars(lambda c, s, k: M[(c, s)][:, J[(c, s)][k]], NB)
    x = ((E[-1] / b[-1]) ** (1 / YR) - 1) * 100
    d = {k: x[3] - x[i] for i, k in enumerate("ABC")}
    for k, v in d.items():
        print(
            "  sampled fills RL - %s: mean %.5f%%p, 95%% of paths [%.4f, %.4f], share of paths above zero %.3f"
            % (NAME[k], v.mean(), *np.quantile(v, [0.025, 0.975]), (v > 0).mean())
        )
    OUT[f"B_sampled_{dl}"] = {
        NAME[k]: dict(
            mean=float(v.mean()),
            lo=float(np.quantile(v, 0.025)),
            hi=float(np.quantile(v, 0.975)),
            share_pos=float((v > 0).mean()),
        )
        for k, v in d.items()
    }
    OUT[f"B_sampled_net_{dl}"] = dict(
        mean=x.mean(1).tolist(), lo=np.quantile(x, 0.025, axis=1).tolist(), hi=np.quantile(x, 0.975, axis=1).tolist()
    )
pd.DataFrame(nav, columns=["time_utc", "latency_ms", "counted", *[NAME[k] for k in POL], "T-bill"]).to_csv(
    O + "nav_raw.csv", index=False
)
E, b = dollars(avg, skip=np.ones(len(ix), bool))
yr = len(ix) / 1095
print("including the two months: excess", ((E[-1][:, 0] / b[-1]) ** (1 / yr) - 1) * 100)
OUT["with_two_months_900"] = (((E[-1][:, 0] / b[-1]) ** (1 / yr) - 1) * 100).tolist()
# joint uncertainty of the net return: resample days of profit and days of measured cost separately
for dl in (500, 900):
    F = orders(d=dl)
    C_ = np.c_[[2 * F[F.coin == c].groupby("day")["R_cost"].mean()[DAYS].values for c in CO]].T
    g = day(sum((D[c].fund + D[c].basis - D[c].cap).values for c in CO))
    w = np.array([TR[c] for c in CO])
    tr = day(sum(((D[c].ent + D[c].ext + D[c]["last"]).values / 2) * C_.mean(0)[j] * 1e-4 for j, c in enumerate(CO)))
    net = g - tr
    for bl in (5, 10, 20, 40):
        m = net[boot_idx(len(net), bl, np.random.default_rng(SEED))].sum(1)
        cb = C_[boot_idx(len(C_), 3, np.random.default_rng(SEED + 1))].mean(1) @ w * 1e-4 - C_.mean(0) @ w * 1e-4
        tot = (m - cb) * WQ / YR * 100
        ob = net.sum() * WQ / YR * 100
        p_ = (1 + (tot - tot.mean() >= ob).sum()) / (NB + 1)
        print(
            dl,
            "net RL joint bootstrap, block",
            bl,
            "days: ci [%.3f, %.3f] p %.4f" % (*np.quantile(tot, [0.025, 0.975]), p_),
        )
        OUT[f"joint_{dl}_{bl}"] = dict(
            lo=float(np.quantile(tot, 0.025)), hi=float(np.quantile(tot, 0.975)), p=float(p_)
        )
    yv = np.array([d[:4] for d in dk])
    for y in ("2025", "2026"):
        m, s = nw(net[yv == y])
        print(
            "  ",
            y,
            "days",
            (yv == y).sum(),
            "sum on notional %.2f%% on equity %.2f%% t %.2f"
            % (net[yv == y].sum() / 3 * 100, net[yv == y].sum() * WQ * 100, m / s),
        )
        OUT[f"year_{dl}_{y}"] = dict(
            notional=float(net[yv == y].sum() / 3 * 100),
            equity=float(net[yv == y].sum() * WQ * 100),
            t=float(m / s),
            days=int((yv == y).sum()),
        )
    x = net
    print(
        "   autocorrelation of daily net",
        [round(float(np.corrcoef(x[k:], x[:-k])[0, 1]), 2) for k in (1, 2, 5, 10, 20)],
    )
# where the full simulation differs from the additive one: fixed quantity instead of constant notional, then compounding
dl = 900
L = {k: leg(dl, k) for k in POL}


def fixedq(k):
    tot = 0
    for c in CO:
        n = 0
        q = None
        rt = (L[k][c][1][0] + L[k][c][0][0]) / 2 * 1e-4
        for i in range(len(ix)):
            if ent[c][i]:
                q = 1 / SP[c][i]
                tot -= rt * keep[i]
            if ext[c][i]:
                tot -= rt * q * SP[c][i] * keep[i]
                q = None
            if q is not None and keep[i]:
                tot += q * SP[c][i] * (GR[c][i] - RF[i] * TI[c][i])
        if q is not None:
            tot -= rt * q * SP[c][-1]
    return tot * WQ / YR * 100


OUT["fixed_quantity_900"] = {NAME[k]: fixedq(k) for k in POL}
print("fixed quantity, no compounding (900 ms)", OUT["fixed_quantity_900"])
json.dump(OUT, open(O + "b_raw.json", "w"), indent=1)
