"""새 코인의 2026년 7월 호가창을 복원한다"""

from paths import DATA, RESULTS, SRC

# July 2026: rebuild the level-3 book of one coin hour by hour. First pass finds orders never closed (vanished in a gap, or triggered orders that were rejected) and orders opened unseen
import sys
from archive_newcoins import *
import time
from multiprocessing import Pool

CO = sys.argv[1]
SC = TICKS[CO + "J"]
BASE[:] = [2026, 7]
L = C.CDLL(SRC + "/rebuild.so")
p = lambda x: x.ctypes.data_as(C.c_void_p)
l = C.c_long
L.parse70.restype = l
TAR = f"{CO.lower()}_orders_202607.tar"


def raw(d, h):
    b = member(TAR, f"202607{d:02d}/{CO.lower()}_{h:02d}.data.xz") or b""
    n = len(b) // 70
    b = np.frombuffer(b, "u1")
    o = [np.empty(n, t) for t in ("i8", "u8", "i4", "f8", "u1", "u1")]
    m = L.parse70(p(b), l(n), C.c_double(SC), *map(p, o)) if n else 0
    o = [x[:m] for x in o]
    if m and (np.diff(o[0]) < 0).any():  # file with records out of order: sort by block time, drop exact repeats
        k = np.argsort(o[0], kind="stable")
        o = [x[k] for x in o]
        y = o[1] * np.uint64(32) + o[5]
        k = np.argsort(y, kind="stable")
        w = np.zeros(m, bool)
        w[k[1:]] = (y[k][1:] == y[k][:-1]) & (o[0][k][1:] == o[0][k][:-1])
        print("  sorted", d, h, "repeats dropped", w.sum(), flush=True)
        o = [x[~w] for x in o]
    return o


def one(k):
    b = member(TAR, f"202607{k[0]:02d}/{CO.lower()}_{k[1]:02d}.data.xz")
    if b is None:
        return k, None
    a = np.frombuffer(b, DJ, count=len(b) // 70)
    ts = a["ts"].astype("i8")
    op = ((a["st"] == 1) & (a["ot"] == 0) & (a["tif"] <= 1)) | ((a["st"] == 9) & np.isin(a["ot"], [4, 5]))
    cz = ~np.isin(a["st"], [1, 9])
    O, T = a["oid"][op], a["oid"][cz]
    cl = np.setdiff1d(O, T)
    un = a[cz]
    un = un[(un["ot"] == 0) & (un["tif"] <= 1) | np.isin(un["ot"], [4, 5]) & (un["trg"] | (un["td"] > 0))]
    un = un[~np.isin(un["oid"], O)]
    un = un[~((un["ot"] != 0) & (un["st"] != 5) & ~un["trg"])]
    oi = a[op]
    oi = oi[np.isin(oi["oid"], cl)]
    return k, (
        int(ts[0]),
        int(ts[-1]),
        bool((np.diff(ts) >= 0).all()),
        oi[["oid", "ts", "st"]].copy(),
        un[["oid", "ts", "td", "px", "sz", "ask", "st", "ot"]].copy(),
        len(a),
    )


cat = lambda A: [np.concatenate(x) for x in zip(*A)]


def trades(d):
    Z = [np.load(f"{DATA}/newcoins/tr/{CO}_{d:02d}_{h:02d}.npz") for h in range(24)]
    Z = {k: np.concatenate([z[k] for z in Z]) for k in ("t", "pas", "agg", "px", "sz", "buy")}
    k = np.argsort(Z["t"], kind="stable")
    return {q: v[k] for q, v in Z.items()}


if __name__ == "__main__":
    os.makedirs(f"{DATA}/newcoins/feat", exist_ok=True)
    index(TAR)
    T_ = time.time()
    K = [(d, h) for d in range(1, 32) for h in range(24)]
    with Pool(2) as P:
        R = [r for r in P.map(one, K, chunksize=4) if r[1]]
    print(
        CO,
        "hours",
        len(R),
        "records",
        sum(r[1][5] for r in R),
        "unsorted",
        [r[0] for r in R if not r[1][2]],
        round(time.time() - T_),
        "s",
        flush=True,
    )
    cl = np.concatenate([r[1][3] for r in R])
    un = np.concatenate([r[1][4] for r in R])
    ph = cl[~np.isin(cl["oid"], un["oid"])]
    ph = ph[np.unique(ph["oid"], return_index=True)[1]]
    bad9 = np.sort(ph["oid"])
    nb9 = (ph["st"] == 9).sum()
    ph = ph[:0]  # orders whose closing record is missing are left out of the book
    ms = un[~np.isin(un["oid"], cl["oid"]) & (un["ot"] == 0)]
    ms = ms[np.unique(ms["oid"], return_index=True)[1]]
    arr = ms["ts"].astype("i8") - ms["td"].astype("i8") * 10**6
    TR = {}
    fl = {}
    for d in range(1, 32):
        z = trades(d)
        k = np.isin(z["pas"], ms["oid"])
        for o, s in zip(z["pas"][k].tolist(), z["sz"][k].tolist()):
            fl[o] = fl.get(o, 0) + s
    msz = np.where(ms["st"] == 5, 0, np.nan_to_num(dec(ms["sz"]))) + np.array(
        [fl.get(o, 0) for o in ms["oid"].tolist()]
    )
    print(
        "left out: closing record missing",
        len(bad9),
        "of which triggered",
        nb9,
        "|",
        "opened unseen",
        len(ms),
        "before July",
        (arr < t0(1)).sum(),
        flush=True,
    )
    L.init()
    k = np.where(arr < t0(1))[0]
    k = k[np.lexsort((ms["oid"][k], arr[k]))]
    S = (
        ms["oid"][k].copy(),
        arr[k].copy(),
        np.round(dec(ms["px"][k]) * SC).clip(0, 131071).astype("i4"),
        msz[k].copy(),
        ms["ask"][k].astype("u1"),
    )
    L.seed(l(len(k)), *map(p, S))
    inj = arr < t0(1)
    used = np.zeros(len(ph), bool)
    last = None
    nxt = raw(1, 0)
    D = None
    for gi, (d, h) in enumerate(K):
        cur = nxt
        nxt = raw(*K[gi + 1]) if gi + 1 < len(K) else None
        a0 = t0(d, h)
        a1 = a0 + 3600 * 10**9
        if nxt is not None and len(nxt[0]):
            j = np.searchsorted(nxt[0], a1)
            if j:
                cur = cat([cur, [x[:j] for x in nxt]])
                nxt = [x[j:] for x in nxt]
        ts = cur[0]
        if (np.diff(ts) < 0).any():
            k = np.argsort(ts, kind="stable")
            print("  merged out of order", d, h, flush=True)
            cur = [x[k] for x in cur]
            ts = cur[0]
        if len(ts) and ts[-1] >= a1 + 10**9:
            print("  late records", d, h, (ts >= a1).sum(), flush=True)
        if len(ts):
            i = np.minimum(np.searchsorted(bad9, cur[1]), len(bad9) - 1)
            w = (bad9[i] == cur[1]) & ((cur[5] == 1) | (cur[5] == 9))
            if w.any():
                cur = [x[~w] for x in cur]
            cur[5] = np.where(cur[5] == 9, 1, cur[5]).astype("u1")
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
                        np.round(dec(ms["px"][o]) * SC).clip(0, 131071).astype("i4"),
                        msz[o],
                        ms["ask"][o].astype("u1"),
                        np.full(n, 1, "u1"),
                        np.ones(n, "i1"),
                    )
                )
            E = cat(E)
            k = np.lexsort((np.arange(len(E[0])), E[6], E[0]))
            cur = [x[k] for x in E[:6]]
        if h == 0:
            D = dict(sn=[], qa=[], qs=[], F=[], B=[], gaps=[])
            z = trades(d)
        j0, j1 = np.searchsorted(z["t"], [a0, a1])
        y = {k: v[j0:j1].copy() for k, v in z.items()}
        n = len(cur[0])
        m = j1 - j0
        ns = 3600
        tp = np.round(y["px"] * SC).clip(0, 131071).astype("i4")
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
            p(y["t"]),
            p(y["pas"]),
            p(tp),
            p(y["sz"]),
            p(y["agg"]),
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
        D["sn"].append(sn)
        D["qa"].append(((np.minimum(qa, t0(31) + 2 * 86400 * 10**9) - t0(1)) // 10**6).clip(-1, None).astype("i4"))
        D["qs"].append(qs)
        D["F"].append((y["t"], tp, y["sz"], y["buy"], fa, y["pas"]))
        D["B"].append(tuple(x[:k].copy() for x in (bt, b1, b2, q1, q2)))
        D["gaps"] += gaps
        if len(ts) == 0:
            D["gaps"].append((a0, a1))
        if h == 23:
            if last is not None and last < a1 - 3 * 10**9:
                D["gaps"].append((max(last, t0(d)), a1))
            sn = np.concatenate(D["sn"])
            f = cat(D["F"])
            b = cat(D["B"])
            ok = np.ones(86400, bool)
            for g0, g1 in D["gaps"]:
                ok[max(0, (g0 - t0(d)) // 10**9 - 61) : max(0, (g1 - t0(d)) // 10**9 + 61)] = False
            np.savez(
                f"{DATA}/newcoins/feat/{CO}_{d:02d}.npz",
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
            x = x if len(x) else np.array([0])
            g = [round((y - w) / 6e10, 1) for w, y in D["gaps"]]
            print(
                d,
                "ok %.3f" % ok.mean(),
                "gaps",
                len(g),
                "max min",
                max(g + [0]),
                "spread ticks %.2f" % x.mean(),
                "crossed sec",
                (x <= 0).sum(),
                "orders at best %.1f" % ((sn["nb"] + sn["na"]) / 2).mean(),
                "unk fills %.4f" % (f[4] < 0).mean(),
                st.tolist(),
                round(time.time() - T_),
                "s",
                flush=True,
            )
