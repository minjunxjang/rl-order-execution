"""레벨3 원자료의 기록 형식과 공통 상수"""

from paths import DATA, RESULTS, SRC
import numpy as np
import gzip
import ctypes as C
import datetime as dt

DT = np.dtype(
    [
        ("ts", "<u8"),
        ("uid", "<u4"),
        ("bld", "?"),
        ("st", "<u1"),
        ("ask", "?"),
        ("px", "<u4"),
        ("sz", "<u4"),
        ("oid", "<u8"),
        ("td", "<u4"),
        ("tc", "<i4"),
        ("trg", "?"),
        ("ist", "?"),
        ("hc", "?"),
        ("pt", "?"),
        ("ro", "?"),
        ("ot", "<u1"),
        ("tif", "<u1"),
        ("tpx", "<u4"),
        ("osz", "<u4"),
    ]
)
P10 = 10.0 ** np.arange(8)
dec = lambda x: (x & ((1 << 29) - 1)) / P10[x >> 29]
LV, MO = 3, 32
TICKS = {"SOL": 100, "ETH": 10, "BTC": 1}  # price ticks per dollar
QN = {"SOL": 1.0, "ETH": 20.0, "BTC": 600.0}  # size in SOL-equivalent units (fixed constants)
SD = np.dtype(
    [("bb", "i4"), ("ba", "i4"), ("qb", "f4"), ("qa", "f4"), ("q5b", "f4"), ("q5a", "f4"), ("nb", "i4"), ("na", "i4")]
)
TERM = [0, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 17]
BASE = [2025, 12]  # month of the data in use


def t0(day, h=0):
    return int(dt.datetime(BASE[0], BASE[1], day, h, tzinfo=dt.timezone.utc).timestamp()) * 10**9


def orders(day, h, coin="sol"):
    coin = coin.lower()
    a = np.frombuffer(gzip.open(f"{DATA}/dec2025/{coin}/202512{day:02d}/{coin}_{h:02d}.data.gz").read(), DT)
    rest = ((a["st"] == 1) & (a["ot"] == 0) & (a["tif"] <= 1)) | ((a["st"] == 9) & np.isin(a["ot"], [4, 5]))
    # an order whose final fill is in the block it was opened in never rested
    return a[rest | np.isin(a["st"], TERM)], rest[rest | np.isin(a["st"], TERM)]
