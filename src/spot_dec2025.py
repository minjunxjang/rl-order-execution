"""바이낸스 현물 체결, 2025년 12월"""

from paths import DATA, RESULTS, SRC
import requests
import io
import zipfile
import numpy as np
import sys
import pandas as pd

c = sys.argv[1]
for d in range(1, 32):
    f = f"{c}USDT-aggTrades-2025-12-{d:02d}"
    r = requests.get(f"https://data.binance.vision/data/spot/daily/aggTrades/{c}USDT/{f}.zip", timeout=120)
    r.raise_for_status()
    x = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(r.content)).read(f + ".csv")), header=None)
    t = x[5].values.astype("i8")
    assert 1.7e15 < t[0] < 1.8e15, t[0]  # microseconds
    np.savez(
        f"{DATA}/dec2025/spot/{c}_{d:02d}.npz",
        t=t * 1000,
        p=x[1].values.astype("f8"),
        q=x[2].values.astype("f4"),
        m=x[6].values.astype(bool),
    )  # m: buyer is maker = taker sell
    print(d, len(x), flush=True)
