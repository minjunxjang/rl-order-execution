"""펀딩비, 선물 캔들, 현물 캔들, 국채 금리를 받는다"""

from paths import DATA, RESULTS, SRC
import requests
import time
import json
import io
import zipfile
import csv
import os

D = f"{DATA}/dec2025/raw/"


def post(b):
    for i in range(6):
        r = requests.post("https://api.hyperliquid.xyz/info", json=b, timeout=30)
        if r.status_code == 200:
            return r.json()
        time.sleep(2 * (i + 1))
    r.raise_for_status()


for c in ("BTC", "ETH", "SOL"):
    out = []
    s = 1672531200000
    while True:
        r = post({"type": "fundingHistory", "coin": c, "startTime": s})
        if not r:
            break
        out += r
        s = r[-1]["time"] + 1
        time.sleep(0.35)
    json.dump(out, open(D + f"funding_{c}.json", "w"))
    print(c, "funding", len(out), out[0]["time"], out[-1]["time"], flush=True)
    for iv in ("8h", "1h"):
        k = []
        s = 1672531200000
        now = int(time.time() * 1000)
        r = post({"type": "candleSnapshot", "req": {"coin": c, "interval": iv, "startTime": s, "endTime": now}})
        k = r
        json.dump(k, open(D + f"candle_{iv}_{c}.json", "w"))
        print("  candle", iv, len(k), k[0]["t"], k[-1]["t"], flush=True)
        time.sleep(0.5)
    n = 0
    for y in range(2023, 2027):
        for m in range(1, 13):
            if (y, m) > (2026, 11):
                continue
            f = f"{c}USDT-1h-{y}-{m:02d}"
            p = D + f + ".csv"
            if os.path.exists(p):
                n += 1
                continue
            r = requests.get(f"https://data.binance.vision/data/spot/monthly/klines/{c}USDT/1h/{f}.zip", timeout=60)
            if r.status_code != 200:
                print("miss", f, r.status_code)
                continue
            open(p, "wb").write(zipfile.ZipFile(io.BytesIO(r.content)).read(f + ".csv"))
            n += 1
    print("  binance months", n, flush=True)
r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTB3", timeout=60)
open(D + "DTB3.csv", "wb").write(r.content)
print("dtb3", len(r.content))
