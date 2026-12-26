"""새 코인의 호가 단위와 물량 상수"""

from paths import DATA, RESULTS, SRC

# settings of the five new coins: price tick on the exchange, spot tick, size scale (price relative to SOL on 1 July)
import sys
import json
import os
import numpy as np
from environment import *

NEWT = dict(XRP=10000, NEAR=10000, WLD=100000, ZEC=100, PUMP=1000000)
SPOTTICK = dict(XRP=1e-4, NEAR=1e-3, WLD=1e-4, ZEC=0.01, PUMP=1e-6)


def scale():
    f = f"{DATA}/newcoins/scale.json"
    if not os.path.exists(f):
        s = float(np.median(np.load(f"{DATA}/jul2026/spot/SOL_01.npz")["p"]))
        json.dump(
            {c: float(np.median(np.load(f"{DATA}/newcoins/spot/{c}_01.npz")["p"])) / s for c in NEWT}, open(f, "w")
        )
    return json.load(open(f))


def use_x(coin):
    BASE[:] = [2026, 7]
    FEAT[0] = f"{DATA}/newcoins/feat/"
    TICKS[coin] = NEWT[coin]
    QN[coin] = scale()[coin]
