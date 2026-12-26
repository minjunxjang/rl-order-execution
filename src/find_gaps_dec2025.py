"""2025년 12월: 기록이 끊긴 구간과 짝이 없는 주문을 찾는다"""

from paths import DATA, RESULTS, SRC

# one pass over a coin's order files: gaps, vanished/unseen orders (passA) and orders resting before the month (seed)
import sys
from book_format import *
import pickle
from multiprocessing import Pool

CO = sys.argv[1]


def one(k):
    d, h = k
    a = np.frombuffer(gzip.open(f"{DATA}/dec2025/{CO.lower()}/202512{d:02d}/{CO.lower()}_{h:02d}.data.gz").read(), DT)
    arr = a["ts"].astype("i8") - a["td"].astype("i8") * 10**6
    sd = a[(arr < t0(1)) & np.isin(a["st"], TERM + [9])].copy()
    rest = ((a["st"] == 1) & (a["ot"] == 0) & (a["tif"] <= 1)) | ((a["st"] == 9) & np.isin(a["ot"], [4, 5]))
    kp = rest | np.isin(a["st"], TERM)
    a = a[kp]
    rest = rest[kp]
    ts = a["ts"].astype("i8")
    srt = bool((np.diff(ts) >= 0).all())
    u = np.unique(ts)
    g = np.diff(u)
    w = np.where(g > 2e9)[0]
    O, To = a["oid"][rest], a["oid"][~rest]
    cl = np.setdiff1d(O, To)
    un = a[~rest]
    un = un[(un["ot"] == 0) & (un["tif"] <= 1) & ~np.isin(un["st"], [0, 3, 4, 6, 8, 15, 17])]
    un = un[~np.isin(un["oid"], O)]
    oi = a[rest]
    oi = oi[np.isin(oi["oid"], cl)]
    return (
        (
            k,
            int(u[0]),
            int(u[-1]),
            srt,
            [(int(u[i]), int(u[i + 1])) for i in w],
            oi[["oid", "ts"]].copy(),
            un[["oid", "ts", "td", "px", "sz", "ask", "st"]].copy(),
        ),
        sd,
        len(a),
    )


if __name__ == "__main__":
    K = [(d, h) for d in range(1, 32) for h in range(24)]
    with Pool(2) as p:
        R = p.map(one, K, chunksize=4)
    pickle.dump([r[0] for r in R], open(f"{DATA}/dec2025/passA_{CO}.pkl", "wb"))
    np.save(f"{DATA}/dec2025/seed_raw_{CO}.npy", np.concatenate([r[1] for r in R]))
    n = np.array([r[2] for r in R]).reshape(31, 24).sum(1)
    print(CO, "records", n.sum(), "max day", n.max(), "unsorted hours", [r[0][0] for r in R if not r[0][3]])
