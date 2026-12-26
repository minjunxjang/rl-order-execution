"""2025년 12월 거래 기록을 npz로 바꾼다"""

from paths import DATA, RESULTS, SRC
import tarfile
import gzip
import orjson
import numpy as np
import sys
import re
from datetime import datetime, timezone
from multiprocessing import Pool

F = f"{DATA}/dec2025/z/trades_2025_12.tar"
C = ("SOL", "ETH", "BTC")


def one(a):
    nm, off, sz = a
    with open(F, "rb") as h:
        h.seek(off)
        b = gzip.decompress(h.read(sz))
    R = {c: [] for c in C}
    cache = {}
    for l in b.split(b"\n"):
        if b'"SOL"' not in l and b'"ETH"' not in l and b'"BTC"' not in l:
            continue
        d = orjson.loads(l)
        c = d["coin"]
        if c not in R:
            continue
        s = d["time"]
        x, f = s.split(".")
        if x not in cache:
            cache[x] = int(datetime.fromisoformat(x + "+00:00").timestamp()) * 10**9
        buy = d["side"] == "B"
        i = d["side_info"]
        R[c].append(
            (
                cache[x] + int(f.ljust(9, "0")[:9]),
                i[1 if buy else 0]["oid"],
                i[0 if buy else 1]["oid"],
                float(d["px"]),
                float(d["sz"]),
                buy,
            )
        )
    m = re.match(r"(\d{8})/(\d+)\.gz", nm)
    k = f"{m[1]}_{int(m[2]):02d}"
    for c in C:
        z = R[c]
        z.sort(key=lambda r: r[0])
        np.savez(
            f"{DATA}/dec2025/tr/{c}_{k}.npz",
            t=np.array([r[0] for r in z], "i8"),
            pas=np.array([r[1] for r in z], "u8"),
            agg=np.array([r[2] for r in z], "u8"),
            px=np.array([r[3] for r in z], "f8"),
            sz=np.array([r[4] for r in z], "f8"),
            buy=np.array([r[5] for r in z], "u1"),
        )
    return k, len(R["SOL"])


if __name__ == "__main__":
    M = [(m.name, m.offset_data, m.size) for m in tarfile.open(F) if m.isfile()]
    print(len(M), flush=True)
    with Pool(2) as p:
        for i, r in enumerate(p.imap_unordered(one, M)):
            if i % 60 == 0:
                print(i, r, flush=True)
    print("DONE", flush=True)
