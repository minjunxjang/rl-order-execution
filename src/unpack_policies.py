"""policies/ 에 압축해 둔 정책과 문턱을 data/ 로 푼다"""

import glob
import os
import shutil

import numpy as np
from paths import DATA, REPO

os.makedirs(f"{DATA}/jul2026/pol", exist_ok=True)
os.makedirs(f"{DATA}/jul2026/lat", exist_ok=True)
os.makedirs(f"{DATA}/newcoins/pol", exist_ok=True)
for path in sorted(glob.glob(f"{REPO}/policies/*.npz")):
    kind, coin = os.path.basename(path)[:-4].split("_")
    saved = np.load(path)
    for key in saved.files:
        block, latency, seed = key.split("_")
        name = {
            "test": f"jul2026/pol/test_{coin}_{block}_{latency}_{seed}",
            "latency": f"jul2026/lat/polj_{coin}_{block}_{latency}",
            "new": f"newcoins/pol/{coin}_{block}_{latency}",
        }[kind]
        np.save(f"{DATA}/{name}.npy", saved[key])
    print(coin, len(saved.files))
shutil.copy(f"{REPO}/policies/funding_thresholds.json", f"{DATA}/jul2026/fund_rule.json")
