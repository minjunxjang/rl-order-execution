"""투자 성과를 원자료에서 따로 짠 코드로 다시 계산한다"""

from paths import DATA, RESULTS, SRC

# independent check of the full simulation: raw files only, plain loops, no shared code
import json
import csv
import glob
import datetime as dt

R = f"{DATA}/dec2025/raw/"
H = 3600000
S = json.load(open(f"{DATA}/jul2026/fund_rule.json"))
ord_ = list(csv.DictReader(open(f"{DATA}/analysis/t1_raw.csv")))
rf = [
    (int(dt.datetime.fromisoformat(r[0]).replace(tzinfo=dt.timezone.utc).timestamp() * 1000), float(r[1]) / 100)
    for r in csv.reader(open(R + "DTB3.csv"))
    if r[0][:1] == "2" and r[1] not in ("", ".")
]


def rate(t):
    lo = 0
    hi = len(rf)
    while lo < hi:
        m = (lo + hi) // 2
        if rf[m][0] <= t:
            lo = m + 1
        else:
            hi = m
    return rf[lo - 1][1]


f, k, s = {}, {}, {}
for c in ("BTC", "ETH", "SOL"):
    f[c] = {round(x["time"] / H): float(x["fundingRate"]) for x in json.load(open(R + f"funding_{c}.json"))}
    k[c] = {x["t"] // H: float(x["o"]) for x in json.load(open(R + f"candle_8h_{c}.json"))}
    s[c] = {}
    for p in glob.glob(R + f"{c}USDT-1h-202[456]-*.csv"):
        for v in csv.reader(open(p)):
            if v[0].isdigit():
                t = int(v[0])
                t = t // 1000 if t > 1e14 else t
                s[c][t // H] = float(v[1])
u = lambda y, m, d, h=0: int(dt.datetime(y, m, d, h, tzinfo=dt.timezone.utc).timestamp() * 1000) // H


def costs(pol, lat):
    import collections

    a = collections.defaultdict(lambda: [0, 0])
    names = dict(Market=["market"], Limit=["limit"], Rule=["rule"], RL=["rl_run1", "rl_run2"])[pol]
    for r in csv.DictReader(open(f"{DATA}/analysis/09_order_level_comparison.csv")):
        if r["latency_ms"] == str(lat):
            q = a[(r["coin"], r["start_utc"][:10], r["perp_side"])]
            q[0] += sum(float(r[n + "_cost"]) for n in names) / len(names)
            q[1] += 1
    o = {}
    for c in ("BTC", "ETH", "SOL"):
        d = [v[0] / v[1] for q, v in a.items() if q[0] == c]
        o[c] = sum(d) / len(d)
    return o  # average cost of one side, days weighted equally


for pol in ("Market", "Limit", "Rule", "RL"):
    c1 = costs(pol, 900)
    w = 1 / sum(1 + S[c]["mu"] for c in S)
    E = 1.0
    B = 1.0
    q = {c: 0.0 for c in S}
    e = {}
    add = 0
    for t in range(u(2025, 1, 1), u(2026, 11, 30, 16), 8):
        m = dt.datetime.fromtimestamp(t * 3600, dt.timezone.utc)
        use = (m.year, m.month) not in ((2025, 12), (2026, 7))
        g = 0
        tied = 0
        E0 = E
        for c in S:
            z = sum(f[c].get(h, 0) for h in range(t - 23, t + 1)) / 3
            new = (z > S[c]["a"]) if not q[c] else not (z < S[c]["b"])
            if new and not q[c]:
                q[c] = w * E0 / s[c][t]
                e[c] = k[c][t]
                g -= c1[c] * 1e-4 * q[c] * s[c][t] * use
            if not new and q[c]:
                g -= c1[c] * 1e-4 * q[c] * s[c][t] * use
                q[c] = 0.0
            if q[c]:
                last = s[c][t]
                fu = 0
                for h in range(t + 1, t + 9):
                    last = s[c].get(h, last)
                    fu += f[c].get(h, 0) * last
                pnl = fu - (k[c][t + 8] - k[c][t]) + (s[c][t + 8] - s[c][t])
                g += q[c] * pnl * use
                tied += q[c] * ((1 + S[c]["mu"]) * e[c] - (k[c][t] - s[c][t]))
        if use:
            r = rate(t * H) * 8 / 8760
            E = E0 + g + (E0 - tied) * r
            B *= 1 + r
    for c in S:
        if q[c]:
            E -= c1[c] * 1e-4 * q[c] * s[c][t]
    y = 1910 / 1095
    print(pol, "final %.5f T-bill %.5f excess %.4f%% a year" % (E, B, ((E / B) ** (1 / y) - 1) * 100), flush=True)
