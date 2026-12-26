"""결과 CSV와 엑셀"""

from paths import DATA, RESULTS, SRC

# collect the raw tables into the numbered result files and the workbook
from stats_tools import *
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L_

O = f"{DATA}/analysis/"
RAW = O
OUT = f"{RESULTS}/"
os.makedirs(OUT, exist_ok=True)
T1 = pd.read_csv(RAW + "t1_raw.csv")
T2 = pd.read_csv(RAW + "t2_raw.csv")
T3 = pd.read_csv(RAW + "t3_raw.csv")
SE = pd.read_csv(RAW + "st_exec.csv")
SF = pd.read_csv(RAW + "st_fund.csv")
RB = pd.read_csv(RAW + "rob_raw.csv")
OP = pd.read_csv(RAW + "opp_raw.csv")
B = json.load(open(RAW + "b_raw.json"))
NEW = os.path.exists(RAW + "st_new.csv")
INV = [
    (
        "레벨3 주문 기록 2025년 12월",
        "Zenodo 18184441 → data/dec2025/feat/*.npz (복원본)",
        "하이퍼리퀴드 BTC·ETH·SOL 선물의 주문·취소·체결. 1초마다의 호가와 순번, 모든 체결",
        "사용",
        "설계, 지연과 레벨3 비교",
    ),
    (
        "레벨3 주문 기록 2026년 7월",
        "Zenodo 24563234 → data/jul2026/feat/*.npz (복원본)",
        "같은 형식, 31일. 11~27일과 29·30일이 시험 구간",
        "사용",
        "주문 집행 시험(H1)",
    ),
    (
        "레벨3 주문 기록 2026년 7월, 새 코인",
        "Zenodo 24563234 → data/newcoins (복원 후 계산하고 삭제)",
        "XRP, NEAR, WLD, ZEC, PUMP",
        "사용",
        "추가 시험(처음 여는 자료)",
    ),
    (
        "바이낸스 현물 체결",
        "data.binance.vision → data/dec2025/spot, data/jul2026/spot, data/newcoins/spot",
        "같은 달의 현물 체결 내역",
        "사용",
        "현물 쪽 체결 가격",
    ),
    (
        "펀딩비 이력",
        "data/dec2025/raw/funding_{BTC,ETH,SOL}.json",
        "하이퍼리퀴드 1시간 간격 펀딩비, 2023-05 ~ 2026-11",
        "사용",
        "펀딩 손익, 진입 신호",
    ),
    ("선물 8시간 캔들", "data/dec2025/raw/candle_8h_*.json", "하이퍼리퀴드 선물 가격", "사용", "베이시스 손익, 증거금"),
    (
        "현물 1시간 캔들",
        "data/dec2025/raw/{BTC,ETH,SOL}USDT-1h-*.csv",
        "바이낸스 현물 가격, 2023-01 ~ 2026-11",
        "사용",
        "베이시스 손익, 펀딩 정산 가격",
    ),
    ("미국 국채 3개월 금리", "data/dec2025/raw/DTB3.csv", "하루 단위 금리", "사용", "묶인 자본의 비용"),
    (
        "강화학습 정책(시험)",
        "data/jul2026/pol/test_*.npy",
        "코인 3 × 구간 4 × 지연 2 × 학습 2회 = 48개",
        "그대로 재사용",
        "주문 집행, 강건성",
    ),
    ("강화학습 정책(지연)", "data/jul2026/lat/pol*.npy", "200, 1,200, 1,500ms 정책", "그대로 재사용", "지연 민감도"),
    ("시험 결과", "data/jul2026/out/test_*.npz", "시작 시각마다의 왕복 비용(A, B, C, R)", "대조에 사용", "재현성 검증"),
    ("지연별 결과", "data/jul2026/lat/*.npz", "2025년 12월과 2026년 7월, 다섯 지연", "그대로 재사용", "지연 민감도"),
    (
        "투자 규칙",
        "data/jul2026/fund_rule.json",
        "2023~2024년으로 정한 문턱과 증거금 비율",
        "그대로 재사용",
        "펀딩 차익거래",
    ),
    ("모의실험기", "src/simulator.c", "가격·시간 우선 체결, 지연, 네 가지 행동", "사용", "주문 집행"),
    ("시험 계획", "docs/test_plan_2026-07.md", "시험 전에 고정한 설정과 가설", "사용", "설계 확인"),
    ("기존 결과 문서", "docs/research_report.md", "기존 수치", "대조에 사용", "재현성 검증"),
    ("주문 크기 기록", "없음", "실제 주문 이력이 없어 크기는 가정으로 바꿔 계산", "없음", "주문 크기 민감도"),
    ("현물 호가창", "없음 (무료 자료 없음)", "현물 대량 주문의 충격을 계산할 수 없음", "없음", "미반영 비용"),
    (
        "자산 이동·스테이블코인 교환 비용",
        "없음",
        "필요한 자료: 출금 수수료, USDT/USDC 교환 비율",
        "없음",
        "미반영 비용",
    ),
]
pd.DataFrame(INV, columns=["자료명", "파일 경로", "주요 내용", "활용 가능 여부", "관련 분석"]).to_csv(
    OUT + "01_data_inventory.csv", index=False, encoding="utf-8-sig"
)
g = lambda T, **k: T.loc[np.logical_and.reduce([T[a] == b for a, b in k.items()])].iloc[0]
rows = [
    ("Number of Orders", "orders", 1),
    ("Average Execution Cost, round trip (bp)", "avg_cost_roundtrip_bp", 1),
    ("  95% CI low", "ci_lo", 1),
    ("  95% CI high", "ci_hi", 1),
    ("Average Execution Cost, one order (bp)", "avg_cost_per_order_bp", 1),
    ("Notional-Weighted Execution Cost, one order (bp)", "notional_weighted_per_order_bp", 1),
    ("Strategy-trade-weighted cost, round trip (bp)", "strategy_weighted_roundtrip_bp", 1),
    ("Median Execution Cost, one order (bp)", "median_per_order_bp", 1),
    ("Std. of Execution Cost, one order (bp)", "std_per_order_bp", 1),
    ("Trading Fee, round trip (bp)", "fee_roundtrip_bp", 1),
    ("Execution Slippage, round trip (bp)", "slippage_roundtrip_bp", 1),
    ("  of which perpetual price vs. mid at fill (bp)", "perp_spread_rt", 1),
    ("  of which spot price vs. mid at fill (bp)", "spot_spread_rt", 1),
    ("  of which basis drift while waiting (bp)", "delay_and_drift_rt", 1),
    ("Maker Fill Ratio (%)", "maker_ratio_pct", 1),
    ("Taker Fill Ratio (%)", "taker_ratio_pct", 1),
    ("Fill Rate (%)", "fill_rate_pct", 1),
    ("Forced Execution Ratio (%)", "forced_pct", 1),
    ("Taker by choice before the deadline (%)", "early_taker_pct", 1),
    ("Average Execution Time (ms)", "avg_time_ms", 1),
    ("95th Percentile Cost, one order (bp)", "p95_cost_per_order_bp", 1),
    ("Expected Shortfall 95%, one order (bp)", "es95_per_order_bp", 1),
    ("Price move against maker fills after 5 s (bp)", "mark5_maker_bp", 1),
    ("Price move against maker fills after 60 s (bp)", "mark60_maker_bp", 1),
]
E_ = [
    dict(latency_ms=d, Metrics=n, **{p: g(T1, latency_ms=d, policy=p)[c] for p in ("Market", "Limit", "Rule", "RL")})
    for d in (500, 900)
    for n, c, _ in rows
]
E_ = pd.DataFrame(E_)
E_.to_csv(OUT + "02_execution_performance.csv", index=False)
fr = [
    ("Number of Trading Opportunities (8-hour decisions x 3 coins)", "signals_checked"),
    ("Number of Completed Trades", "completed_trades"),
    ("Number of Funding Settlements", "funding_settlements"),
    ("Funding Return (%)", "funding_ret"),
    ("Basis P&L (%)", "basis_ret"),
    ("Gross Return (%)", "gross_ret"),
    ("Trading Fee (%)", "trading_fee"),
    ("Execution Slippage (%)", "slippage"),
    ("Total Trading Cost (%)", "trading_cost"),
    ("Other Cost: T-bill on tied capital (%)", "other_cost"),
    ("Net Return (%)", "net_ret"),
    ("Annualized Net Return, simple (%)", "ann_simple"),
    ("Annualized Net Return, compound (%)", "ann_compound"),
    ("Annualized Turnover, both legs (x)", "turnover"),
    ("Annualized Turnover, perpetual leg (x)", "turnover_perp"),
    ("Annualized Volatility (%)", "vol"),
    ("Sharpe Ratio (excess over T-bill)", "sharpe"),
    ("Maximum Drawdown (%)", "mdd"),
    ("Worst Daily Return (%)", "worst_day"),
    ("Expected Shortfall 95% (%)", "es95"),
    ("Maximum Margin Utilization (%)", "max_margin_util"),
    ("Cost-to-Funding Ratio (%)", "cfr"),
    ("Funding Capture Ratio (%)", "fcr"),
    ("Break-even Funding Rate, trading cost only (bp/8h)", "be_trade"),
    ("Break-even Funding Rate, + capital cost (bp/8h)", "be_other"),
    ("Break-even Funding Rate, + capital cost - realised basis (bp/8h)", "be_post"),
    ("Average funding rate received while holding (bp/8h)", "mean_funding"),
    ("Net Return t-statistic (Newey-West)", "t"),
    ("Net Return p-value (one-sided)", "p"),
]
F_ = [
    dict(
        return_basis=b,
        latency_ms=d,
        Metrics=n,
        **{p: g(T2, latency_ms=d, policy=p, basis_of_return=b)[c] for p in ("Market", "Limit", "Rule", "RL")},
    )
    for b in ("equity", "notional")
    for d in (500, 900)
    for n, c in fr
]
for d in (500, 900):
    for n, k in (
        ("Full simulation: excess return over T-bill, compound (%/yr)", "excess"),
        ("Full simulation: final value of 1 dollar", "final"),
    ):
        F_.append(
            dict(
                return_basis="equity, full simulation",
                latency_ms=d,
                Metrics=n,
                **dict(zip(("Market", "Limit", "Rule", "RL"), B[f"B_mean_{d}"][k])),
            )
        )
F_ = pd.DataFrame(F_)
F_.to_csv(OUT + "03_funding_arbitrage_performance.csv", index=False)
ir = [
    ("Execution Cost Saving, 3-coin mean (bp)", "cost_saving_equal_weight_bp"),
    ("Execution Cost Saving, weighted by actual trades (bp)", "cost_saving_trade_weighted_bp"),
    ("Total Cost Reduction (%)", "total_cost_reduction_pct"),
    ("Incremental Period Return (%p of equity)", "period_ret_pp"),
    ("Incremental Annualized Return (%p of equity)", "ann_ret_pp"),
    ("Incremental Annualized Return (%p of notional)", "ann_ret_notional_pp"),
    ("Incremental Net P&L (USD per 100,000 USD of equity, whole period)", "pnl_per_100k_usd_equity"),
    ("Change in Sharpe Ratio", "d_sharpe"),
    ("Reduction in MDD (%p)", "mdd_reduction_pp"),
    ("Reduction in CFR (%p)", "cfr_reduction_pp"),
    ("Reduction in Break-even Funding Rate (bp/8h)", "be_reduction_bp"),
    ("95% CI low, annualized return (%p of equity)", "ci_lo_ann_pp"),
    ("95% CI high, annualized return (%p of equity)", "ci_hi_ann_pp"),
    ("Paired t-statistic (19 days of measured cost)", "t_cost_sample"),
    ("Adjusted p-value (Holm, 6 comparisons)", "p_holm"),
    ("t-statistic on 637 daily return differences", "t_daily_returns"),
]
I_ = [
    dict(
        latency_ms=d,
        Metrics=n,
        **{f"RL vs {p}": g(T3, latency_ms=d, comparison=f"RL vs {p}")[c] for p in ("Market", "Limit", "Rule")},
    )
    for d in (500, 900)
    for n, c in ir
]
for d in (500, 900):
    I_ += [
        dict(
            latency_ms=d,
            Metrics=f"Sampled fills, 18 trades: {n}",
            **{f"RL vs {p}": B[f"B_sampled_{d}"][p][k] for p in ("Market", "Limit", "Rule")},
        )
        for n, k in (
            ("mean (%p/yr)", "mean"),
            ("2.5% of paths", "lo"),
            ("97.5% of paths", "hi"),
            ("share of paths above zero", "share_pos"),
        )
    ]
I_ = pd.DataFrame(I_)
I_.to_csv(OUT + "04_incremental_economic_value.csv", index=False)
S_ = pd.concat([SE, SF] + ([pd.read_csv(RAW + "st_new.csv")] if NEW else []), ignore_index=True).rename(
    columns=dict(
        mean="mean_difference",
        se="std_error",
        lo="ci95_low",
        hi="ci95_high",
        t="t_newey_west",
        p="p_value",
        p_holm="adjusted_p_holm",
        p_tdist="p_value_t_dist",
        t_paired="t_paired_iid",
        p_paired="p_paired_iid",
        boot_lo="bootstrap_low",
        boot_hi="bootstrap_high",
        p_boot="p_bootstrap",
        share_pos="share_positive",
        hour_t="t_hourly_nw24",
        hour_lo="hourly_boot_low",
        hour_hi="hourly_boot_high",
    )
)
S_ = S_[
    [
        "family",
        "latency_ms",
        "comparison",
        "unit",
        "sample",
        "N",
        "mean_difference",
        "std_error",
        "ci95_low",
        "ci95_high",
        "t_newey_west",
        "p_value",
        "adjusted_p_holm",
        "p_value_t_dist",
        "t_paired_iid",
        "p_paired_iid",
        "bootstrap_low",
        "bootstrap_high",
        "p_bootstrap",
        "p_wilcoxon",
        "share_positive",
        "t_hourly_nw24",
        "hourly_boot_low",
        "hourly_boot_high",
    ]
]
S_.to_csv(OUT + "05_statistical_tests.csv", index=False)
rb = RB[
    ["group", "case", "latency_ms", "n_orders", "days"]
    + [c for c in RB.columns if c.startswith(("cost_", "Market_", "Limit_", "Rule_", "net_equity_"))]
].copy()
if NEW:
    N_ = pd.read_csv(RAW + "new_coin.csv")
    z = N_.pivot(index=["latency_ms", "coin"], columns="comparison")
    k = pd.DataFrame(dict(group="new coin", case=[c for _, c in z.index], latency_ms=[d for d, _ in z.index], days=19))
    for p in ("Market", "Limit", "Rule"):
        for a, b in (("minus_RL", "mean"), ("lo", "lo"), ("hi", "hi"), ("t", "t"), ("share_days", "share_pos")):
            k[f"{p}_{a}"] = z[(b, f"{p} - RL")].values
    rb = pd.concat([rb, k], ignore_index=True)
rb.to_csv(OUT + "06_robustness_checks.csv", index=False)
gx = lambda d, p, c="mean": float(g(SE, family="Execution cost", latency_ms=d, comparison=f"{p} - RL")[c])
n5 = g(T2, latency_ms=500, policy="RL", basis_of_return="notional")
RP = [
    ("Market - RL, 500 ms (bp)", 4.97, gx(500, "Market"), "일치"),
    ("Market - RL, 900 ms (bp)", 4.80, gx(900, "Market"), "일치"),
    ("Limit - RL, 500 ms (bp)", 0.37, gx(500, "Limit"), "일치"),
    (
        "Limit - RL, 900 ms (bp)",
        0.30,
        gx(900, "Limit"),
        "값은 같음. 0.2947을 0.295로 줄인 뒤 다시 반올림해 0.30이 됐다. 바른 표기는 0.29",
    ),
    (
        "Rule - RL, 500 ms (bp)",
        0.20,
        gx(500, "Rule"),
        "값은 같음. 0.1947을 0.195로 줄인 뒤 다시 반올림해 0.20이 됐다. 바른 표기는 0.19",
    ),
    ("Rule - RL, 900 ms (bp)", 0.18, gx(900, "Rule"), "일치"),
    ("t, Limit, 500 ms", 8.1, gx(500, "Limit", "t"), "일치"),
    ("t, Rule, 500 ms", 13.8, gx(500, "Rule", "t"), "일치"),
    ("t, Limit, 900 ms", 8.3, gx(900, "Limit", "t"), "일치"),
    ("t, Rule, 900 ms", 14.7, gx(900, "Rule", "t"), "일치"),
    (
        "Annualized net return (%)",
        1.22,
        float(n5.ann_simple),
        "일치. 단순 연환산, 포지션 금액(명목) 기준, 국채 이자를 뺀 값. 2025-01~2026-11의 21개월이며 7월 수익이 아니다. 자기자본 기준은 0.65%",
    ),
    ("t, net return", 2.9, float(n5.t), "일치"),
]
P_ = pd.DataFrame(RP, columns=["Metric", "Existing Result", "Recalculated Result", "Explanation"])
P_.insert(3, "Difference", P_["Recalculated Result"] - P_["Existing Result"])
P_.to_csv(OUT + "07_reproduction_check.csv", index=False, encoding="utf-8-sig")
pd.read_csv(RAW + "daily_raw.csv").to_csv(OUT + "08_daily_portfolio_returns.csv", index=False)
os.system(f"cp {RAW}09_order_level_comparison.csv {OUT}")
os.system(f"mkdir -p {OUT}figures && cp {RAW}figures/* {OUT}figures/")
# workbook
W = Workbook()
W.remove(W.active)
HF = Font(name="Arial", bold=True, color="FFFFFF", size=10)
HP = PatternFill("solid", fgColor="1F4E79")
BF = Font(name="Arial", size=10)
RF = PatternFill("solid", fgColor="E6F0FB")
th = Side(style="thin", color="D9D9D9")


def sheet(name, df, note, widths=None, fmt=None, formulas=None):
    w = W.create_sheet(name)
    w["A1"] = note
    w["A1"].font = Font(name="Arial", size=10, italic=True, color="555555")
    for j, c in enumerate(df.columns, 1):
        x = w.cell(3, j, c)
        x.font = HF
        x.fill = HP
        x.alignment = Alignment(wrap_text=True, vertical="center")
    for i, r in enumerate(df.itertuples(index=False), 4):
        for j, v in enumerate(r, 1):
            v = None if isinstance(v, float) and np.isnan(v) else (v.item() if hasattr(v, "item") else v)
            x = w.cell(i, j, v)
            x.font = BF
            x.border = Border(bottom=th)
            if isinstance(v, float):
                x.number_format = (fmt(df.columns[j - 1], r) if fmt else None) or (
                    "0.0E+00" if v != 0 and abs(v) < 1e-4 else "0.0000" if abs(v) < 1 else "#,##0.00"
                )
            if isinstance(v, str) and len(v) > 40:
                x.alignment = Alignment(wrap_text=True, vertical="top")
            if df.columns[j - 1] == "RL":
                x.fill = RF
    for j, c in enumerate(df.columns, 1):
        w.column_dimensions[L_(j)].width = (widths or {}).get(c, max(11, min(18, len(str(c)) + 2)))
    w.freeze_panes = w.cell(4, 2)
    if formulas:
        formulas(w, df)
    return w


def fe(w, df):
    for i, (d, m) in enumerate(zip(df.latency_ms, df.Metrics), 4):
        if m.startswith("Execution Slippage"):
            for j in range(3, 7):
                c = L_(j)
                w[f"{c}{i}"] = f"={c}{i-9}-{c}{i-1}"
        if m.startswith("Taker Fill"):
            for j in range(3, 7):
                c = L_(j)
                w[f"{c}{i}"] = f"=100-{c}{i-1}"


def ff(w, df):
    ix = {(b, d, m): i for i, (b, d, m) in enumerate(zip(df.return_basis, df.latency_ms, df.Metrics), 4)}
    for (b, d, m), i in ix.items():
        k = lambda s: next(v for (b2, d2, m2), v in ix.items() if b2 == b and d2 == d and m2.startswith(s))
        for j in range(4, 8):
            c = L_(j)
            if m.startswith("Gross Return"):
                w[f"{c}{i}"] = f"={c}{k('Funding Return')}+{c}{k('Basis P&L')}"
            if m.startswith("Total Trading Cost"):
                w[f"{c}{i}"] = f"={c}{k('Trading Fee')}+{c}{k('Execution Slippage')}"
            if m.startswith("Net Return (%)"):
                w[f"{c}{i}"] = f"={c}{k('Gross Return')}-{c}{k('Total Trading Cost')}-{c}{k('Other Cost')}"
            if m.startswith("Annualized Net Return, simple"):
                w[f"{c}{i}"] = f"={c}{k('Net Return (%)')}/(1910/1095)"
            if m.startswith("Cost-to-Funding"):
                w[f"{c}{i}"] = f"={c}{k('Total Trading Cost')}/{c}{k('Funding Return')}*100"


def fp(w, df):
    for i in range(4, 4 + len(df)):
        w[f"D{i}"] = f"=C{i}-B{i}"


sheet(
    "Data Inventory",
    pd.DataFrame(INV, columns=["자료명", "파일 경로", "주요 내용", "활용 가능 여부", "관련 분석"]),
    "이번 분석에서 확인한 자료",
    {"자료명": 34, "파일 경로": 48, "주요 내용": 58, "활용 가능 여부": 16, "관련 분석": 26},
)
sheet(
    "Execution Performance",
    E_,
    "2026년 7월 시험 19일. 주문 160,770건, 네 정책이 같은 시각과 방향으로 주문. 비용에는 선물과 현물의 수수료가 들어 있다. bp = 0.01%",
    {"Metrics": 50},
    formulas=fe,
)
sheet(
    "Funding Performance",
    F_,
    "2025-01 ~ 2026-11 (2025-12, 2026-07 제외, 637일). equity = 자기자본 기준, notional = 포지션 금액 기준. 모든 순수익은 국채 이자를 뺀 값",
    {"Metrics": 62, "return_basis": 24},
    formulas=ff,
)
sheet(
    "Incremental Value",
    I_,
    "강화학습과 각 비교 대상의 차이. t값과 신뢰구간은 7월에 잰 비용의 하루 차이를 실제 거래 횟수로 환산한 값",
    {"Metrics": 62},
)
sheet(
    "Statistical Tests",
    S_,
    "Newey-West 시차 = floor(4(n/100)^(2/9)). 부트스트랩: 정상 블록 부트스트랩 10,000회, 시드 20261226, 평균 블록 3일(집행) 또는 10일(수익)",
    {"family": 22, "comparison": 24, "unit": 24, "sample": 32},
)
sheet(
    "Robustness",
    rb,
    "minus_RL이 양수면 강화학습이 더 싸다. 이 표는 민감도 분석이며 가설 판정에 쓰지 않는다",
    {"group": 24, "case": 46},
)
sheet(
    "Reproduction Check",
    P_,
    "기존 수치와 저장된 정책으로 다시 계산한 수치",
    {"Metric": 32, "Explanation": 80},
    formulas=fp,
)
DEF = [
    (
        "비용 (왕복, bp)",
        "(선물 체결의 불리함 + 현물 체결의 불리함) / 기준 현물 가격 + 수수료. 진입과 청산의 합",
        "기준가격은 결정 시각의 중간값",
    ),
    (
        "슬리피지",
        "비용 - 수수료",
        "스프레드, 역선택, 기다리는 동안의 베이시스 변화가 모두 들어 있어 따로 더 빼지 않는다",
    ),
    ("Fill Rate", "240초 안에 체결된 비율", "마감에 시장가로 끝내므로 모든 정책이 100%다"),
    ("Forced Execution Ratio", "마감에 시장가로 끝낸 비율", ""),
    ("Expected Shortfall 95%", "가장 비싼 5% 주문의 평균 비용", ""),
    ("자기자본 기준 수익률", "손익 / 자기자본", "세 포지션을 모두 열면 자기자본의 53.3%가 포지션 금액이 된다"),
    ("포지션 금액 기준 수익률", "손익 / 포지션 금액", "기존 1.22%의 기준"),
    ("순수익", "펀딩비 + 베이시스 손익 - 거래비용 - 묶인 자본의 국채 이자", ""),
    ("단순 연환산", "기간 수익률 / 1.744년", ""),
    ("CFR (연구용 지표)", "거래비용 / 받은 펀딩비 × 100", ""),
    (
        "FCR (연구용 지표)",
        "받은 펀딩비 / 목표 펀딩비 × 100",
        "체결은 길어야 241초, 정산은 1시간마다라 모든 정책이 100%다. 정책을 가르지 못한다",
    ),
    (
        "손익분기 펀딩비 (연구용 지표)",
        "(거래비용 + 기타 비용 - 베이시스 손익) / 보유한 8시간 구간 수",
        "세 가지로 나눠 제시",
    ),
    ("회전율", "선물과 현물의 진입·청산 거래대금 합 / 자기자본 / 연수", "강화학습이 다루는 선물은 그 절반"),
    ("Sharpe Ratio", "국채 이자를 뺀 하루 수익률의 평균 / 표준편차 × √365", ""),
    ("Maximum Margin Utilization", "유지증거금 / 남은 증거금의 최댓값", "8시간 캔들의 고가로 계산"),
]
sheet(
    "Metric Definitions",
    pd.DataFrame(DEF, columns=["지표", "계산식", "참고"]),
    "지표의 정의",
    {"지표": 34, "계산식": 66, "참고": 70},
)
if os.path.exists(OUT + "10_latency_performance.csv"):
    sheet(
        "Latency Performance",
        pd.read_csv(OUT + "10_latency_performance.csv"),
        "2026년 7월, 다섯 지연. role이 test인 500ms와 900ms가 판정용이고 sensitivity는 민감도 분석이다. 투자 성과는 자기자본 기준",
        {"section": 17, "Metrics": 50, "role": 12},
    )
    sheet(
        "Latency Comparison",
        pd.read_csv(OUT + "11_latency_comparison.csv"),
        "비교 대상의 비용 - 강화학습의 비용 (왕복 bp, 19일). extra_로 시작하는 열은 강화학습이 더한 수익",
        {"comparison": 14, "role": 12},
    )
W.save(OUT + "research_results.xlsx")
print("saved", os.listdir(OUT), "new coins", NEW)
