"""바이낸스 현물 체결, 2026년 7월"""

from paths import DATA, RESULTS, SRC

# Binance spot trades: July 2026 for three coins, December 2025 for BTC and ETH
import requests
import io
import zipfile
import numpy as np
import pandas as pd
import os

os.makedirs(f"{DATA}/jul2026/spot", exist_ok=True)


def one(c, y, m, d, out):
    if os.path.exists(out):
        return
    f = f"{c}USDT-aggTrades-{y}-{m:02d}-{d:02d}"
    for t in range(5):
        r = requests.get(f"https://data.binance.vision/data/spot/daily/aggTrades/{c}USDT/{f}.zip", timeout=180)
        if r.status_code == 200:
            break
    r.raise_for_status()
    x = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(r.content)).read(f + ".csv")), header=None)
    t = x[5].values.astype("i8")
    assert 1.7e15 < t[0] < 1.9e15, t[0]
    np.savez(
        out,
        t=t * 1000,
        p=x[1].values.astype("f8"),
        q=x[2].values.astype("f4"),
        m=x[6].astype(str).str.lower().values == "true",
    )


for c in ("SOL", "ETH", "BTC"):
    for d in range(1, 32):
        one(c, 2026, 7, d, f"{DATA}/jul2026/spot/{c}_{d:02d}.npz")
        if c != "SOL":
            one(c, 2025, 12, d, f"{DATA}/dec2025/spot/{c}_{d:02d}.npz")
    print(c, "ok", flush=True)
print("DONE", flush=True)
