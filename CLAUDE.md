# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# ETF-only Grid Search (2012~현재, 64개 조합 + train/test + walk-forward)
python3 grid_search_backtest.py

# Proxy 장기 강건성 테스트 (2003~현재, 64개 조합 + train/test + walk-forward)
python3 grid_search_proxy_backtest.py

# SAA 앵커 심층 분석 (월간 vs 분기 리밸런싱, 앵커 확정 후 사용)
python3 fixed_weight_backtest.py
```

**모든 백테스팅 결과 이미지는 반드시 `result/` 디렉토리에 저장한다.** 스크립트 루트에 직접 저장하지 않는다.

## macOS 한글 폰트 설정

```bash
# Homebrew로 나눔 폰트 설치 (권장)
brew install font-nanum-gothic

# macOS 기본 내장 — 별도 설치 불필요: AppleGothic, Apple SD Gothic Neo
```

설치 후 matplotlib 폰트 캐시 초기화:
```python
import matplotlib.font_manager as fm
fm._load_fontmanager(try_read_cache=False)
```

각 스크립트의 `setup_korean_font()`가 후보 폰트를 자동 탐색하므로 설치만 완료하면 된다.

**한글 차트 텍스트 안전 규칙**
- Matplotlib 스크립트는 `backtest.plot_style.setup_korean_font()`를 사용한다.
- 한글이 들어간 제목, 범례, 텍스트 박스에 `family='monospace'`를 직접 지정하지 않는다.
- 정렬용 텍스트 박스가 필요하면 반환된 `FontProperties`를 `fontproperties=`로 전달한다.

## Architecture

SAA 앵커 비중과 64개 Grid Search 조합을 중심으로, ETF-only 검증과 proxy 장기 강건성 검증을 분리한 구조다. TAA 모듈은 향후 오버레이 확장을 위한 별도 계층이다.

```
자산배분전략/
├── config.py                # 전역 상수 (티커, 기간, 거래비용, 경로)
├── data/
│   ├── loader.py            # ETF-only yfinance 수집 + 로컬 캐시 (KRW 기준)
│   ├── proxy_loader.py      # 2003년 이후 proxy 가격지수 생성 + 로컬 캐시
│   ├── fx.py                # USD/KRW 환율 유틸리티
│   └── cache/               # parquet 캐시 (gitignore)
├── saa/
│   ├── anchor.py            # ANCHOR_WEIGHTS — main 확정 비중
│   └── scenarios.py         # 3축 시나리오 생성 (make_weights + ALL_SCENARIOS)
├── backtest/
│   ├── engine.py            # run() / calc_metrics() / drawdown()
│   └── plot_style.py        # Matplotlib 한글 폰트 공통 설정
├── taa/                     # TAA 오버레이 후보 모듈 (cost/rebalance/regime/signal)
├── grid_search_backtest.py  # ETF-only 64개 조합 + OOS 검증
├── grid_search_proxy_backtest.py # proxy 장기 강건성 검증
├── fixed_weight_backtest.py # SAA 앵커 심층 분석 (앵커 확정 후 사용)
└── result/                  # 결과 이미지 저장 (gitignore)
```

### config.py

모든 전역 상수의 단일 출처. 티커·기간·거래비용 변경은 여기서만 한다.

```python
TICKERS          = ['069500.KS', 'SPY', 'QQQ', 'IEF', 'BIL', '114260.KS', '148070.KS', 'GLD']
KRW_TICKERS      = ['069500.KS', '114260.KS', '148070.KS']  # 원화 표시 ETF (변환 불필요)
START_DATE       = '2012-01-01'   # 114260.KS / 148070.KS 상장 기준
TRANSACTION_COST = 0.001          # 0.1% 편도 turnover
RISK_FREE_RATE   = 0.035          # Sharpe 계산 기준 (KRW 무위험수익률)
```

**티커 변경 이력 (TLT→IEF, SHY→114260.KS, 148070.KS 신규)**
- TLT 제거: 장기채 10년 이하 제한 적용
- SHY 제거: 한국채 ETF로 대체
- 114260.KS (KODEX TBOND): 한국 국채 중단기
- 148070.KS (KOSEF 10yr KTB): 한국 10년 국채

### data/loader.py — `fetch(start, end, use_cache=True)`

**모든 가격은 KRW 기준** (한국 투자자 관점).

- 8개 ETF + `KRW=X` 다운로드
- `KRW_TICKERS`(069500.KS·114260.KS·148070.KS): 원화 가격 그대로 유지
- 나머지 USD ETF(SPY·QQQ·IEF·BIL·GLD): `price_usd × KRW=X` → KRW 환산 (FX 손익 포함)
- `data/cache/prices_monthly.parquet` 저장. 캐시가 종료일을 커버하면 재사용.

> **환율 처리 원칙**: 한국 투자자가 미국 ETF를 보유하면 USD/KRW 변동 손익이 발생한다.  
> 미국 ETF는 USD 가격에 월말 환율을 곱해 KRW 수익률로 환산한다.  
> 한국 ETF는 원화 자산이므로 환율 변환 없이 그대로 사용한다.  
> 캐시를 KRW 기준으로 재생성할 때는 `data/cache/prices_monthly.parquet`를 삭제 후 재실행.

### data/fx.py

- `fetch_usdkrw(start, end)` → USD/KRW 월말 환율 Series (1 USD = N KRW)
- `to_usd(price_krw, fx)` → KRW 가격을 USD로 변환 (현재 loader에서 미사용)

### data/proxy_loader.py — `fetch_proxy_prices(start, end, use_cache=True)`

ETF 상장 전 구간까지 강건성을 확인하기 위한 proxy 가격지수를 만든다. 출력 컬럼은 `TICKERS`와 동일하지만, 일부는 실제 ETF가 아니라 asset-class proxy다.

- 시작 기준: `PROXY_START_DATE = '2003-01-01'`
- 결과 유효 구간: 첫 수익률 계산 이후 월말부터 사용
- 미국 자산은 FRED `DEXKOUS`로 KRW 환산
- 한국 단기채/10년 국채는 금리 기반 synthetic return
- 캐시 파일:
  - `data/cache/proxy_prices_monthly.parquet`
  - `data/cache/proxy_metadata.csv`

| 자산 | Proxy | 한계 |
|---|---|---|
| 069500.KS | Yahoo `^KS200` | KOSPI200 가격지수라 배당 재투자 미포함 |
| SPY | Yahoo adjusted SPY | 공식 S&P500 TR 지수는 아니지만 배당조정 ETF proxy |
| QQQ | Yahoo adjusted QQQ | 공식 Nasdaq100 TR 지수는 아니지만 배당조정 ETF proxy |
| IEF | Yahoo adjusted IEF | 2003년 이후 사용 가능하나 ETF proxy |
| BIL | FRED `DTB3` | 3M T-Bill carry 합성, 정확한 bill roll 아님 |
| 114260.KS | FRED/OECD `IR3TCD01KRM156N` | 한국 단기금리 carry 합성 |
| 148070.KS | FRED/OECD `IRLTLT01KRM156N` | 10년 국채 duration 합성, convexity/roll-down 단순화 |
| GLD | Yahoo `GC=F` | 금 futures proxy, GLD/spot과 차이 가능 |

### saa/anchor.py — `ANCHOR_WEIGHTS`

main에서 확정된 SAA 앵커 비중. **변경 시 PR 필요.**

| 자산군 | ETF | 앵커 비중 | 설계 근거 |
|---|---|---|---|
| 국내주식 KOSPI200 | 069500.KS (KODEX 200) | 10% | KOSPI200 대응, 최소 10% 유지 |
| 미국주식 S&P500 | SPY | 13.3% | 해외주식 코어 |
| 미국주식 NASDAQ100 | QQQ | 6.7% | 해외주식 성장 보완 |
| 미국 중장기채 | IEF (~7-10년) | 9.75% | 금리 완충 |
| 미국 T-bill | BIL | 22.75% | 단기채 (MDD 방어) |
| 한국 단기채 | 114260.KS (KODEX TBOND) | 22.75% | 국내 단기채 (MDD 방어) |
| 한국 10년 국채 | 148070.KS (KOSEF 10yr KTB) | 9.75% | 국내 장기채 |
| Gold | GLD | 5% | All Weather 참고 |

> **주식 30% / 채권+현금 65% / Gold 5%**
> 단기채(BIL+114260.KS) 45.5% : 장기채(IEF+148070.KS) 19.5% ≈ 70:30
> `make_weights(equity=0.30, domestic_stock=0.10, short_bond=0.70)` 기준
>
> **KRW 기준 백테스팅 성과 (2012~2026, 분기 리밸런싱)**
> CAGR 7.60% / Sharpe 0.768 / MDD -6.96% / Vol 5.32%

### saa/scenarios.py — 3축 시나리오

| 축 | 파라미터 | 변화 범위 |
|---|---|---|
| 축 1 주식 비중 | `equity_pct` | 20 / 30 / 40 / 55 % |
| 축 2 국내주식 비중 | `domestic_stock_pct` | 5 / 10 / 15 / 20 % (포트폴리오 전체 대비) |
| 축 3 듀레이션 | `short_bond_ratio` | 40:60 / 50:50 / 60:40 / 70:30 |

**레퍼런스 포트폴리오 (`REFERENCE_PORTFOLIOS`)**
- `global_60_40`: SPY 60% + IEF 40%
- `all_weather`: SPY 30% + IEF 40% + 148070.KS 15% + GLD 7.5% + BIL 7.5%
- `spy_100`: SPY 100%

```python
from saa.scenarios import make_weights, ALL_SCENARIOS, REFERENCE_PORTFOLIOS
```

### grid_search_backtest.py

ETF-only 64개 조합 전수 비교 및 out-of-sample 검증.

- 전체기간 랭킹: CAGR / Sharpe / MDD 상위 10
- Train/Test split:
  - Train: 2012-02-29 ~ 2019-12-31
  - Test: 2020-01-31 ~ 현재
- Expanding walk-forward 검증
- 결과:
  - `result/grid_search_backtest.png`
  - `result/train_test_validation.csv`
  - `result/train_test_validation.png`
  - `result/walk_forward_validation.csv`

### grid_search_proxy_backtest.py

2003년 이후 proxy 가격지수로 동일한 64개 조합의 강건성을 확인한다. ETF-only 결과와 섞지 않는다.

- Train/Test split:
  - Train: 2003-03-31 ~ 2014-12-31
  - Test: 2015-01-31 ~ 현재
- Expanding walk-forward 검증
- 결과:
  - `result/proxy_grid_search_full_results.csv`
  - `result/proxy_train_test_validation.csv`
  - `result/proxy_train_test_validation.png`
  - `result/proxy_walk_forward_validation.csv`

### fixed_weight_backtest.py

확정된 `ANCHOR_WEIGHTS` 기준 월간·분기 리밸런싱 비교 및 롤링 분석.
`result/fixed_weight_backtest.png`, `result/fixed_weight_rolling.png` 저장.
앵커 비중 확정 후 최종 검증용.

### backtest/engine.py

- `run(rets, weights, rebal_months, cost)` → `(nav, n_rebal)`
  - 월간: `rebal_months=set(range(1, 13))`
  - 분기: `rebal_months={3, 6, 9, 12}`
- `calc_metrics(nav, n_rebal)` → CAGR / 변동성 / Sharpe / MDD / 연간 리밸런싱
- `drawdown(nav)` → 낙폭 Series
- **`rets`는 look-ahead bias 없이 정렬된 상태로 전달해야 한다.** 레짐·시그널 기반 비중은 호출 전 `shift(1)` 필수.

### backtest/plot_style.py

- `setup_korean_font()` → 한글 글리프가 있는 Matplotlib 폰트를 선택
- 모든 차트 스크립트는 이 helper를 사용한다.
- 한글 텍스트 박스에 `family='monospace'`를 직접 지정하지 않는다.

## Backtesting Rules

- 기본 백테스팅은 **ETF-only**로 수행한다.
- 2003년 이후 장기 강건성 테스트는 `grid_search_proxy_backtest.py`에서만 proxy series를 사용한다.
- **Portfolio Universe는 고정** — 임의로 종목을 추가하거나 변경하지 않는다.
- **수익률 기준: KRW** — 한국 투자자 관점. 미국 ETF는 USD × KRW=X 환율로 환산해 FX 손익 포함.
- Proxy mode도 KRW 기준으로 맞추되, 일부 한국 채권은 금리 기반 합성 수익률이므로 ETF 복제 성과로 해석하지 않는다.
- 거래비용: **0.1%** (편도 turnover 기준)
- 무위험수익률: **3.5%** (KRW 기준 Sharpe 계산)
- Look-ahead bias 금지 규칙 전문은 `backtesting.md` 참고.
