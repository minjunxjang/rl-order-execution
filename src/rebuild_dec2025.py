"""2025년 12월 호가창을 시간 순서로 복원한다"""

from paths import DATA, RESULTS, SRC

# same reconstruction as build2.py, but streaming hour by hour so that BTC and ETH fit in memory
import sys
from book_format import *
import pickle
import time
import rebuild_tools_dec2025 as B0

CO, SC = B0.CO, B0.SC
L = B0.L
p = B0.p
l = C.c_long
L.parse.restype = l
INF = 2**62
R = pickle.load(open(f"{DATA}/dec2025/passA_{CO}.pkl", "rb"))
BAD = {r[0] for r in R if not r[3]}


def raw(d, h):
    b = gzip.open(f"{DATA}/dec2025/{CO.lower()}/202512{d:02d}/{CO.lower()}_{h:02d}.data.gz").read()
    n = len(b) // 54
    b = np.frombuffer(b, "u1")
    o = [np.empty(n, t) for t in ("i8", "u8", "i4", "f8", "u1", "u1")]
    m = L.parse(p(b), l(n), C.c_double(SC), *map(p, o))
    return [x[:m] for x in o]


cat = lambda A: [np.concatenate(x) for x in zip(*A)]


def clean(E):
    k = np.argsort(E[0], kind="stable")
    E = [x[k] for x in E]
    key = E[1] * np.uint64(32) + E[5]
    k = np.argsort(key, kind="stable")
    q = key[k]
    t = E[0][k]
    w = np.zeros(len(q), bool)
    w[1:] = (q[1:] == q[:-1]) & (t[1:] == t[:-1])
    dup = np.zeros(len(q), bool)
    dup[k] = w
    if dup.any():
        print("  duplicate records dropped", dup.sum(), flush=True)
    return [x[~dup] for x in E]


def groups():
    H = [(d, h) for d in range(1, 32) for h in range(24)]
    i = 0
    while i < len(H):
        j = i
        while j + 1 < len(H) and (H[j + 1] in BAD or (j > i and H[j] in BAD)):
            j += 1
        yield H[i : j + 1]
        i = j + 1


if __name__ == "__main__":
    cl = np.concatenate([r[5] for r in R])
    un = np.concatenate([r[6] for r in R])
    ph = cl[~np.isin(cl["oid"], un["oid"])]
    ph = ph[np.unique(ph["oid"], return_index=True)[1]]
    ms = un[~np.isin(un["oid"], cl["oid"])]
    arr = ms["ts"].astype("i8") - ms["td"].astype("i8") * 10**6
    k = arr >= t0(1)
    ms = ms[k]
    arr = arr[k]
    fl = {}
    for d in range(1, 32):
        for h in range(24):
            z = B0.trades(d, h)
            k = np.isin(z["pas"], ms["oid"])
            for o, s in zip(z["pas"][k].tolist(), z["sz"][k].tolist()):
                fl[o] = fl.get(o, 0) + s
    msz = np.where(ms["st"] == 5, 0, dec(ms["sz"])) + np.array([fl.get(o, 0) for o in ms["oid"].tolist()])
    print("never closed", len(ph), "opened unseen", len(ms), flush=True)
    L.init()
    s = B0.seeds()
    L.seed(l(len(s[0])), *map(p, s))
    last = None
    used = np.zeros(len(ph), bool)
    inj = np.zeros(len(ms), bool)
    G = list(groups())
    carry = None
    day = {}
    T_ = time.time()

    def getg(g):
        E = [raw(d, h) for d, h in g]
        E = cat(E) if len(E) > 1 else E[0]
        return clean(E) if any(x in BAD for x in g) else E

    nxt = getg(G[0])
    TR = {}
    for gi, g in enumerate(G):
        cur = nxt
        nxt = getg(G[gi + 1]) if gi + 1 < len(G) else None
        d, h = g[0]
        a0 = t0(d, h)
        nh = len(g)
        a1 = a0 + nh * 3600 * 10**9
        if carry is not None and len(carry[0]):
            cur = cat([carry, cur])
        i = np.searchsorted(cur[0], a1)
        carry = [x[i:] for x in cur]
        cur = [x[:i] for x in cur]
        if nxt is not None:
            j = np.searchsorted(nxt[0], a1)
            if j:
                cur = cat([cur, [x[:j] for x in nxt]])
                nxt = [x[j:] for x in nxt]
        ts = cur[0]
        if len(ts) and (np.diff(ts) < 0).any():
            print("  resorted", g[0], flush=True)
            cur = clean(cur)
            ts = cur[0]
        u = ts if last is None else np.concatenate([[last], ts])
        w = np.where(np.diff(u) > 3e9)[0]
        gaps = [(int(u[i]), int(u[i + 1])) for i in w]
        last = int(ts[-1]) if len(ts) else last
        if gaps:
            E = [tuple(cur) + (np.full(len(ts), 2, "i1"),)]
            for g0, g1 in gaps:
                k = (ph["ts"].astype("i8") <= g0) & ~used
                used |= k
                n = k.sum()
                E.append(
                    (
                        np.full(n, g1 - 2, "i8"),
                        ph["oid"][k],
                        np.zeros(n, "i4"),
                        np.zeros(n),
                        np.zeros(n, "u1"),
                        np.full(n, 2, "u1"),
                        np.zeros(n, "i1"),
                    )
                )
                q = (arr > g0 - 10**9) & (arr <= g1) & ~inj
                inj |= q
                o = np.where(q)[0]
                o = o[np.argsort(arr[o])]
                n = len(o)
                E.append(
                    (
                        np.full(n, g1 - 1, "i8"),
                        ms["oid"][o],
                        np.round(dec(ms["px"][o]) * SC).astype("i4"),
                        msz[o],
                        ms["ask"][o].astype("u1"),
                        np.full(n, 1, "u1"),
                        np.ones(n, "i1"),
                    )
                )
            E = cat(E)
            k = np.lexsort((np.arange(len(E[0])), E[6], E[0]))
            cur = [x[k] for x in E[:6]]
        for dd in (d, d + 1):
            if dd <= 31 and dd not in TR:
                Z = [B0.trades(dd, hh) for hh in range(24)]
                Z = {k: np.concatenate([z[k] for z in Z]) for k in Z[0]}
                k = np.argsort(Z["t"], kind="stable")
                TR[dd] = {q: v[k] for q, v in Z.items()}
        TR = {k: v for k, v in TR.items() if k >= d - 1}
        q = []
        for dd in sorted(TR):
            z = TR[dd]
            j0, j1 = np.searchsorted(z["t"], [a0 if (d, h) != (1, 0) else 0, a1])
            q.append({k: v[j0:j1] for k, v in z.items()})
        z = {k: np.concatenate([x[k] for x in q]).copy() for k in q[0]}
        n = len(cur[0])
        m = len(z["t"])
        ns = nh * 3600
        tp = np.round(z["px"] * SC).clip(0, 131071).astype("i4")
        fa = np.zeros(m, "i8")
        sn = np.zeros(ns, SD)
        qa = np.zeros((ns, 2, LV, MO), "i8")
        qs = np.zeros((ns, 2, LV, MO), "f4")
        bt = np.zeros(n + m + 1, "i8")
        b1, b2 = np.zeros(n + m + 1, "i4"), np.zeros(n + m + 1, "i4")
        q1, q2 = np.zeros(n + m + 1, "f4"), np.zeros(n + m + 1, "f4")
        nb = C.c_long(0)
        nf = C.c_long(0)
        st = np.zeros(6, "i8")
        cur = [np.ascontiguousarray(x) for x in cur]
        L.hour(
            l(n),
            *map(p, cur),
            l(m),
            p(z["t"]),
            p(z["pas"]),
            p(tp),
            p(z["sz"]),
            p(z["agg"]),
            C.c_int64(a0),
            C.c_int(ns),
            p(sn),
            p(qa),
            p(qs),
            C.byref(nf),
            p(fa),
            C.byref(nb),
            p(bt),
            p(b1),
            p(b2),
            p(q1),
            p(q2),
            p(st),
        )
        k = nb.value
        D = day.setdefault(d, dict(sn=[], qa=[], qs=[], F=[], B=[], gaps=[]))
        D["sn"].append(sn)
        D["qa"].append(((np.minimum(qa, t0(31) + 2 * 86400 * 10**9) - t0(1)) // 10**6).clip(-1, None).astype("i4"))
        D["qs"].append(qs)
        D["F"].append((z["t"], tp, z["sz"], z["buy"], fa, z["pas"]))
        D["B"].append(tuple(x[:k].copy() for x in (bt, b1, b2, q1, q2)))
        D["gaps"] += gaps
        if g[-1][1] == 23:
            D = day.pop(d)
            sn = np.concatenate(D["sn"])
            assert len(sn) == 86400
            f = cat(D["F"])
            b = cat(D["B"])
            ok = np.ones(86400, bool)
            for g0, g1 in D["gaps"]:
                ok[max(0, (g0 - t0(d)) // 10**9 - 61) : max(0, (g1 - t0(d)) // 10**9 + 61)] = False
            np.savez(
                f"{DATA}/dec2025/feat/{CO}_{d:02d}.npz",
                sn=sn,
                qa=np.concatenate(D["qa"]),
                qs=np.concatenate(D["qs"]),
                ft=f[0],
                fp=f[1],
                fz=f[2],
                fb=f[3],
                fa=f[4],
                fo=f[5],
                bt=b[0],
                bb=b[1],
                ba=b[2],
                bqb=b[3],
                bqa=b[4],
                ok=ok,
            )
            x = (sn["ba"] - sn["bb"])[ok]
            print(
                d,
                "gaps min",
                [round((y - w) / 6e10, 1) for w, y in D["gaps"]],
                "ok %.3f" % ok.mean(),
                "spread %.2f" % x.mean(),
                "crossed sec",
                (x <= 0).sum(),
                "orders at best %.1f" % ((sn["nb"] + sn["na"]) / 2).mean(),
                "px",
                sn["bb"][ok].min() / SC,
                sn["ba"][ok].max() / SC,
                "unk fills %.4f" % (f[4] < 0).mean(),
                st.tolist(),
                round(time.time() - T_),
                "s",
                flush=True,
            )
