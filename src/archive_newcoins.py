"""새 코인 다섯 개의 2026년 7월 자료를 읽는다"""

from paths import DATA, RESULTS, SRC

# July 2026 release: 70-byte records in xz files, read straight out of the tar
import sys
from book_format import *
import lzma
import tarfile
import os
import json

DJ = np.dtype([(n, DT.fields[n][0]) for n in DT.names] + [("bn", "<u8"), ("bt", "<u8")])
assert DJ.itemsize == 70
TICKS.update(SOLJ=1000, ETHJ=10, BTCJ=1)
QN.update(SOLJ=1.0, ETHJ=20.0, BTCJ=600.0)
NEWT = dict(XRP=10000, NEAR=10000, WLD=100000, ZEC=100, PUMP=1000000)
TICKS.update({k + "J": v for k, v in NEWT.items()})


def tj(day, h=0):
    return int(dt.datetime(2026, 7, day, h, tzinfo=dt.timezone.utc).timestamp()) * 10**9


def index(f):
    p = f"{DATA}/newcoins/z/{f}"
    q = p + ".idx.json"
    if not os.path.exists(q):
        json.dump(
            {m.name.split("./")[-1]: (m.offset_data, m.size) for m in tarfile.open(p) if m.isfile()}, open(q, "w")
        )
    return p, json.load(open(q))


def member(f, name):
    p, ix = index(f)
    if name not in ix:
        return None
    o, n = ix[name]
    with open(p, "rb") as h:
        h.seek(o)
        return lzma.decompress(h.read(n))
