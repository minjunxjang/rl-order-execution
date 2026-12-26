# 강화학습을 이용한 펀딩 차익거래의 체결 비용 최소화

주문 하나하나가 기록된 **레벨3 호가 데이터**로 강화학습을 학습시켜 암호화폐 선물의 체결 비용을 줄이고, 그 절감이 펀딩 차익거래의 수익을 얼마나 바꾸는지 잰 연구입니다. 학회 FIND-A의 Final 프로젝트입니다.

## 핵심 결과

2026년 7월 자료 가운데 학습에 쓰지 않은 19일, 주문 160,770건의 결과입니다. 왕복 비용이며 수수료가 들어 있습니다. 1bp는 0.01%입니다.

| 지연 | 시장가 | 지정가 | 단순 규칙 | **강화학습** | 단순 규칙 대비 이득 |
| --- | --- | --- | --- | --- | --- |
| 200ms | 29.74 | 25.00 | 24.67 | **24.47** | 0.20bp (t값 13.0) |
| **500ms** | 29.75 | 25.15 | 24.97 | **24.77** | 0.19bp (t값 13.8) |
| **900ms** | 29.75 | 25.24 | 25.13 | **24.95** | 0.18bp (t값 14.7) |
| 1,200ms | 29.75 | 25.30 | 25.22 | **25.05** | 0.17bp (t값 14.7) |
| 1,500ms | 29.75 | 25.36 | 25.28 | **25.12** | 0.17bp (t값 10.7) |

굵은 지연(500, 900ms)이 시험 전에 정한 판정용이고, 나머지는 민감도 분석입니다.

| 가설 | 결과 | 판정 |
| --- | --- | --- |
| H1. 더 싸게 체결하는가 | 500ms와 900ms에서 시장가, 지정가, 단순 규칙보다 모두 쌌다 | 확인 (작은 주문) |
| H2. 수익을 늘리는가 | 단순 규칙 대비 연 0.004%p | 양수지만 경제적 의미는 거의 없음 |
| H3. 순수익이 양수인가 | 연 0.65% (자기자본 기준, 국채 이자를 뺀 값, t값 2.9) | 확인 |

- 처음 여는 다섯 코인(XRP, NEAR, WLD, ZEC, PUMP)의 평균에서도 단순 규칙보다 0.27~0.35bp 쌌습니다.
- 지연을 200ms에서 1,500ms까지 바꿔도 이득이 남습니다.
- **수익은 강화학습이 아니라 펀딩비에서 나옵니다.** 시장가로 체결해도 순수익은 양수입니다. 21개월에 왕복 거래가 18번뿐이라 아낀 비용이 큰돈이 되지 않습니다.
- **큰 주문에는 통하지 않습니다.** 주문 한 건이 1만 달러쯤이면 단순 규칙 대비 이득이 사라지고, 5만 달러부터는 더 비쌉니다.

![평균 체결 비용](results/figures/figure_01_average_execution_cost.png)

| 지연에 따른 이득 | 주문 크기에 따른 이득 |
| --- | --- |
| ![지연](results/figures/figure_14_latency.png) | ![주문 크기](results/figures/figure_13_order_size.png) |

자세한 내용은 [연구 보고서](docs/research_report.md)에 있습니다.

## 강화학습이 하는 일

투자 규칙이 "거래하자"고 정한 순간부터 선물이 체결될 때까지, 1초마다 네 가지 행동 가운데 하나를 고릅니다.

```mermaid
flowchart LR
    S["상태 23개<br>호가창, 거래, 베이시스<br>내 주문의 순번"] --> A{"행동 선택"}
    A --> P["제출"]
    A --> H["유지"]
    A --> C["취소"]
    A --> X["시장가 전환"]
    P & H & C --> Q{"체결됐나?"}
    Q -->|"아니오, 1초 뒤"| S
    Q -->|"예"| F["현물을 거래해 마무리"]
    X --> F
```

- 마감은 240초이고, 그때까지 체결되지 않으면 시장가로 끝냅니다.
- 마감에서 시작해 거꾸로, 각 행동의 최종 비용을 선형 회귀로 배웁니다(배치 강화학습).
- 비교 대상은 시장가, 맨 앞 가격을 따라가는 지정가, 정보 하나와 기준값 하나만 쓰는 단순 규칙입니다.
- 실제 주문 약 450만 건을 가상 주문으로 바꿔 대조했을 때 어긋난 체결은 0건입니다.

## 바로 확인하기

원자료 없이 핵심 표를 다시 계산합니다. 몇 초면 끝납니다.

```bash
pip install -r requirements.txt
python3 check_results.py
```

`results/daily_costs.csv`(하루 평균 비용)와 `results/08_daily_portfolio_returns.csv`(하루 수익률)만 씁니다.

## 폴더

| 폴더 | 내용 |
| --- | --- |
| `src/` | 자료 받기, 호가창 복원, 모의실험기(C), 강화학습, 시험, 분석 |
| `policies/` | 학습된 정책의 계수와 고정한 투자 문턱 |
| `results/` | 결과 표(CSV, 엑셀)와 그래프 16개 |
| `docs/` | 연구 보고서, 시험 전에 쓴 계획, 지연 민감도, 레벨3의 역할, 앞선 시험 |
| `original_scripts/` | 실험할 때 실제로 돌린 스크립트. 시험 전에 고정한 해시(`frozen.sha256`)가 함께 있다 |

`src/`는 `original_scripts/`의 이름, 경로, 형식을 읽기 좋게 정리한 것이며 계산은 같습니다.

## 처음부터 다시 돌리기

리눅스, gcc, Python 3.13에서 실행했습니다. 메모리 8GB와 CPU 2개로 돌아가며, 원자료와 복원본에 디스크가 수십 GB 필요합니다. 자료는 `data/`에 쌓이고, 다른 곳에 두려면 환경 변수 `RL_DATA`를 씁니다.

```bash
make            # 모의실험기 컴파일
cd src
```

| 단계 | 명령 |
| --- | --- |
| 1. 원자료 | `python3 download.py jul2026 sol_orders_202607.tar` (btc, eth도), `python3 download.py jul2026 trades_202607.tar` |
| 2. 현물, 펀딩비, 금리 | `python3 spot_jul2026.py`, `python3 market_data.py` |
| 3. 호가창 복원 | `python3 trades_jul2026.py`, `python3 rebuild_jul2026.py SOL` (BTC, ETH도) |
| 4. 체결 대조 | `python3 check_fills_jul2026.py SOL 15 400` |
| 5. 학습과 시험 | `python3 run_block.py SOL jul 1 10 11 15 500,900 1,2 test` (구간 네 개, 코인 세 개) |
| 6. 비용 가설 판정 | `python3 test_execution.py test ../data/final.json 11,16,21,26 11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,29,30` |
| 7. 투자 문턱과 순수익 | `python3 select_thresholds.py`, `python3 test_net_profit.py ../data/final.json` |
| 8. 지연 민감도 | `python3 latency_jul2026.py SOL 11 15`, `python3 latency_summary_jul2026.py` |
| 9. 주문별 분석 | `python3 order_detail.py SOL`, `python3 fill_assumptions.py BTC ETH SOL` |
| 10. 다섯 지연의 상세 분석 | `python3 order_detail_latency.py SOL` (BTC, ETH도), `python3 analyze_latency.py` |
| 11. 표와 그래프 | `analyze_execution.py`, `analyze_funding.py`, `analyze_sampling.py`, `analyze_robustness.py`, `analyze_thresholds.py`, `analyze_newcoins.py`, `figures.py`, `export_tables.py` |

학습된 정책은 `python3 unpack_policies.py`로 `data/`에 풀 수 있습니다. 9, 10단계는 정책 말고도 5, 8단계가 남기는 비용 파일이 있어야 합니다. 2025년 12월과 새 코인은 이름 끝이 `_dec2025`, `_newcoins`인 파일을 씁니다.

## 학습과 시험의 분리

| 쓰임 | 자료 |
| --- | --- |
| 설계 선택 | 2025년 12월 |
| 학습 → 시험 | 2026년 7월. 직전 10일로 배우고 다음 5일로 시험하기를 네 번 |
| 투자 문턱 | 2023년 5월 ~ 2024년 12월 |
| 투자 시험 | 2025년 1월 ~ 2026년 11월 (비용을 잰 두 달 제외) |

시험 계획은 비용을 계산하기 전에 적었습니다([7월 시험](docs/test_plan_2026-07.md), [새 코인](docs/test_plan_new_coins.md)). 이보다 먼저 한 [2025년 12월 시험](docs/first_test_2025-12.md)에서는 900ms의 절감과 순수익이 확인되지 않았습니다.

## 한계

- 비용을 잰 레벨3 자료는 두 달뿐입니다. 2026년 7월의 비용을 21개월의 거래에 똑같이 적용했습니다.
- 비용을 잰 시험 기간에는 펀딩비가 낮았습니다. 전략이 실제로 진입하는, 펀딩비가 높은 시점의 비용은 다를 수 있습니다.
- 투자 시험의 거래가 18번으로 적고 수익이 2025년에 몰려 있습니다.
- 투자 문턱을 고를 때 넣은 비용은 2025년 12월에 잰 값입니다.
- 자산 이동과 스테이블코인 교환 비용, 큰 주문이 시장을 움직이는 효과는 반영하지 못했습니다.

모의실험 연구이며 투자 권유가 아닙니다.

## 자료 출처

- 하이퍼리퀴드 주문 기록, 2025년 12월: Albers, Cucuringu, Howison & Shestopaloff, [Zenodo 18184441](https://zenodo.org/records/18184441) (CC BY 4.0)
- 하이퍼리퀴드 주문 기록, 2026년 7월: Zhai, [Zenodo 24563234](https://zenodo.org/records/24563234) (CC BY 4.0)
- 현물 체결과 캔들: [바이낸스 공개 데이터](https://github.com/binance/binance-public-data)
- 펀딩비와 선물 캔들: [하이퍼리퀴드 API](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint)
- 미국 국채 3개월 금리: [FRED DTB3](https://fred.stlouisfed.org/series/DTB3)

원자료는 크기가 커서 넣지 않았습니다. `policies/`와 `results/`는 위 자료로 계산한 값입니다.
