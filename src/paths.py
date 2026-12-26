"""자료와 결과의 위치. 자료를 다른 곳에 두려면 환경 변수 RL_DATA를 쓴다."""

import os

SRC = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(SRC)
DATA = os.environ.get("RL_DATA", os.path.join(REPO, "data"))
RESULTS = os.environ.get("RL_RESULTS", os.path.join(REPO, "results"))
SIMULATOR = os.path.join(SRC, "simulator.so")

for _folder in (
    "dec2025/z dec2025/tr dec2025/feat dec2025/spot dec2025/raw dec2025/sol dec2025/eth dec2025/btc "
    "jul2026/z jul2026/tr jul2026/feat jul2026/spot jul2026/pol jul2026/out jul2026/lat jul2026/l2 "
    "newcoins/z newcoins/tr newcoins/feat newcoins/spot newcoins/pol newcoins/out orders orders_latency analysis/figures"
).split():
    os.makedirs(os.path.join(DATA, _folder), exist_ok=True)
os.makedirs(RESULTS, exist_ok=True)
