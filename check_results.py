"""results/ 의 하루 단위 자료만으로 핵심 결과를 다시 계산한다. 원자료나 컴파일이 필요 없다.

사용법: python3 check_results.py
"""

import json
import math
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
COSTS = pd.read_csv(os.path.join(HERE, "results", "daily_costs.csv"))
RETURNS = pd.read_csv(os.path.join(HERE, "results", "08_daily_portfolio_returns.csv"))
THRESHOLDS = json.load(open(os.path.join(HERE, "policies", "funding_thresholds.json")))
MAIN = ["BTC", "ETH", "SOL"]
NEW = ["XRP", "NEAR", "WLD", "ZEC", "PUMP"]
YEARS = 1910 / 1095  # 시험 기간의 8시간 구간 수 / 1년의 8시간 구간 수
ROUND_TRIPS = {"BTC": 4, "ETH": 5, "SOL": 9}  # 시험 기간의 왕복 거래 수


def newey_west(x):
    """평균, 표준오차, t값. 시차는 floor(4 (n/100)^(2/9))."""
    x = np.asarray(x, float)
    n = len(x)
    lags = math.floor(4 * (n / 100) ** (2 / 9))
    e = x - x.mean()
    var = (e @ e) / n
    for j in range(1, lags + 1):
        var += 2 * (1 - j / (lags + 1)) * (e[j:] @ e[:-j]) / n
    se = math.sqrt(var / n)
    return x.mean(), se, x.mean() / se


def daily(month, coins, latency):
    """코인을 같은 비중으로 평균한 하루 비용. 7월 28일은 시험 전에 정한 기준으로 뺀다."""
    d = COSTS[(COSTS.month == month) & COSTS.coin.isin(coins) & (COSTS.latency_ms == latency)]
    if month == "2026-07":
        d = d[d.day != 28]
    return d.groupby(["day", "policy"]).roundtrip_cost_bp.mean().unstack()


def compare(title, month, coins, latencies):
    print(f"\n{title}")
    print("  지연    시장가  지정가  규칙    RL     | RL의 이득 (bp, t값): 시장가 대비 / 지정가 대비 / 규칙 대비")
    pvalues = []
    for latency in latencies:
        d = daily(month, coins, latency)
        cells = []
        for policy in ("Market", "Limit", "Rule"):
            gain, _, t = newey_west(d[policy] - d["RL"])
            cells.append(f"{gain:.2f} (t {t:.1f})")
            pvalues.append(norm.sf(t))
        mean = d.mean()
        print(
            f"  {latency:>5}ms {mean.Market:6.2f} {mean.Limit:6.2f} {mean.Rule:6.2f} {mean.RL:6.2f}  | "
            + " / ".join(cells)
            + f"   [{len(d)}일]"
        )
    order = np.sort(pvalues)
    holm = max(min(1, p * (len(order) - i)) for i, p in enumerate(order))
    print(f"  Holm 보정 뒤 가장 큰 p값: {holm:.1e}")


compare("H1. 체결 비용, 2026년 7월 시험 (BTC, ETH, SOL)", "2026-07", MAIN, (500, 900))
compare("지연 민감도, 2026년 7월", "2026-07", MAIN, (200, 500, 900, 1200, 1500))
compare("지연 민감도, 2025년 12월 (설계에 쓴 달)", "2025-12", MAIN, (200, 500, 900, 1200, 1500))
compare("처음 여는 다섯 코인, 2026년 7월", "2026-07", NEW, (500, 900))

weight = 1 / sum(1 + THRESHOLDS[c]["mu"] for c in MAIN)
print(f"\nH2. 강화학습이 더한 수익 = 비용 절감 x 왕복 횟수 x 포지션 비율 ({weight:.3f})")
for latency in (500, 900):
    out = []
    for policy in ("Market", "Limit", "Rule"):
        saved = 0
        for coin in MAIN:
            d = daily("2026-07", [coin], latency)
            saved += ROUND_TRIPS[coin] * (d[policy] - d["RL"]).mean()
        out.append(f"{policy} 대비 {saved * weight / YEARS / 100:.4f}%p")
    print(f"  {latency}ms, 연, 자기자본 기준: " + " / ".join(out))

print("\nH3. 펀딩 차익거래의 순수익 (국채 이자를 뺀 값, 637일)")
for latency in (500, 900):
    for policy in ("Market", "Limit", "Rule", "RL"):
        d = RETURNS[(RETURNS.latency_ms == latency) & (RETURNS.policy == policy)]
        equity = d.net_excess_return_on_equity.values
        notional = d.net_excess_return_on_notional.values
        t = newey_west(equity)[2]
        print(
            f"  {latency}ms {policy:<6} 자기자본 {equity.sum() / YEARS * 100:.3f}%  "
            f"포지션 금액 {notional.sum() / YEARS * 100:.3f}%  t값 {t:.2f}"
        )
