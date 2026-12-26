"""바이낸스 현물 체결, 새 코인"""

from paths import DATA, RESULTS, SRC
import requests
import io
import zipfile
import numpy as np
import pandas as pd
import os
import sys
from concurrent.futures import ThreadPoolExecutor


def one(a):
    c, d = a
    out = f"{DATA}/newcoins/spot/{c}_{d:02d}.npz"
    if os.path.exists(out):
        return
    f = f"{c}USDT-aggTrades-2026-07-{d:02d}"
    for t in range(5):
        r = requests.get(f"https://data.binance.vision/data/spot/daily/aggTrades/{c}USDT/{f}.zip", timeout=180)
        if r.status_code == 200:
            break
    r.raise_for_status()
    x = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(r.content)).read(f + ".csv")), header=None)
    t = x[5].values.astype("i8")
    assert 1.7e15 < t[0] < 1.9e15
    np.savez(
        out,
        t=t * 1000,
        p=x[1].values.astype("f8"),
        q=x[2].values.astype("f4"),
        m=x[6].astype(str).str.lower().values == "true",
    )


with ThreadPoolExecutor(4) as P:
    list(P.map(one, [(c, d) for c in ("XRP", "NEAR", "WLD", "ZEC", "PUMP") for d in range(1, 32)]))
print("spot done")
