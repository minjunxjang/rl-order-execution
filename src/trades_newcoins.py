"""새 코인의 거래 기록을 npz로 바꾼다"""

from paths import DATA, RESULTS, SRC
import sys
from archive_newcoins import *
import orjson
from multiprocessing import Pool

C3 = ("XRP", "NEAR", "WLD", "ZEC", "PUMP")
Q3 = [('"%s"' % c).encode() for c in C3]


def one(k):
    d, h = k
    b = member("trades_202607.tar", f"202607{d:02d}/{h}.jsonl.xz")
    R = {c: [] for c in C3}
    cache = {}
    un = 0
    for l in (b or b"").split(b"\n"):
        if not any(q in l for q in Q3):
            continue
        t = orjson.loads(l)
        c = t["coin"]
        if c not in R:
            continue
        s = t["time"]
        x, f = s.split(".") if "." in s else (s, "0")
        if x not in cache:
            cache[x] = int(dt.datetime.fromisoformat(x + "+00:00").timestamp()) * 10**9
        buy = t["side"] == "B"
        i = t["side_info"]
        if len(i) < 2:
            un += 1
            pas = agg = 0
        else:
            pas, agg = i[1 if buy else 0]["oid"], i[0 if buy else 1]["oid"]
        R[c].append((cache[x] + int(f.ljust(9, "0")[:9]), pas, agg, float(t["px"]), float(t["sz"]), buy))
    for c in C3:
        z = R[c]
        z.sort(key=lambda r: r[0])
        np.savez(
            f"{DATA}/newcoins/tr/{c}_{d:02d}_{h:02d}.npz",
            t=np.array([r[0] for r in z], "i8"),
            pas=np.array([r[1] for r in z], "u8"),
            agg=np.array([r[2] for r in z], "u8"),
            px=np.array([r[3] for r in z], "f8"),
            sz=np.array([r[4] for r in z], "f8"),
            buy=np.array([r[5] for r in z], "u1"),
        )
    return k, len(R["XRP"]), un, b is None


if __name__ == "__main__":
    os.makedirs(f"{DATA}/newcoins/tr", exist_ok=True)
    index("trades_202607.tar")
    with Pool(2) as p:
        r = p.map(one, [(d, h) for d in range(1, 32) for h in range(24)], chunksize=8)
    print(
        "hours",
        len(r),
        "without file",
        sum(x[3] for x in r),
        "SOL trades",
        sum(x[1] for x in r),
        "unpaired",
        sum(x[2] for x in r),
        "DONE",
        flush=True,
    )
