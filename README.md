# Asset Allocation

Institutional-style Strategic Asset Allocation (SAA) research for a KRW-based
investor. The project focuses on long-term asset allocation, risk-controlled
portfolio construction, and robustness checks around an existing SAA anchor.

The core research question is not "which single portfolio has the highest
Sharpe ratio?" Instead, it asks:

> Within realistic constraints, which allocation region remains robust across
> different samples and market regimes?

## Research Philosophy

This repository uses an anchor-centered restricted grid search. The goal is to
preserve the original SAA structure while testing whether moderate allocation
tilts improve long-term robustness.

The framework intentionally avoids:

- Unconstrained optimizer outputs
- Excessive U.S. equity concentration
- Extreme duration bets
- Overfitting to one historical sample

The preferred interpretation is regional. A single best Sharpe portfolio is
treated as a reference point, not as the final answer.

## Current SAA Anchor

| Asset | Weight |
|---|---:|
| Korea equity | 10.00% |
| U.S. S&P 500 | 13.33% |
| U.S. Nasdaq 100 | 6.67% |
| U.S. intermediate Treasury | 9.75% |
| U.S. T-Bill / cash proxy | 22.75% |
| Korea short/intermediate bond | 22.75% |
| Korea 10Y government bond | 9.75% |
| Gold | 5.00% |

Defined in [`saa/anchor.py`](saa/anchor.py).

## Restricted Grid Search

The scenario generator is defined in [`saa/scenarios.py`](saa/scenarios.py).

| Parameter | Range |
|---|---:|
| Total equity | 30%, 35%, 40%, 45%, 50%, 55% |
| Domestic equity ratio within equity | 30%, 40%, 50%, 60% |
| Short bond ratio within bonds | 40%, 50%, 60%, 70% |
| Cash | 5%, 10%, 15% |
| Gold | Fixed at 5% |

Key constraints:

- Bond allocation must be at least 35%.
- U.S. equity must not exceed 50% of the total portfolio.
- Domestic bond exposure is maintained by fixing the domestic bond ratio at
  50% within bonds.
- Cash is implemented through `BIL` because the current universe has no
  separate cash ticker.

The current restricted grid produces 240 valid portfolios.

## Asset Universe

| Asset class | Ticker |
|---|---|
| Korea equity KOSPI200 | `069500.KS` |
| U.S. equity S&P 500 | `SPY` |
| U.S. equity Nasdaq 100 | `QQQ` |
| U.S. intermediate Treasury | `IEF` |
| U.S. T-Bill / cash proxy | `BIL` |
| Korea short/intermediate bond | `114260.KS` |
| Korea 10Y government bond | `148070.KS` |
| Gold | `GLD` |

All USD-denominated assets are converted to KRW for a Korean investor.

## Validation Structure

The research is organized in four layers:

1. Restricted grid search within realistic SAA constraints
2. Train/test validation
3. Walk-forward validation
4. Robust region analysis using heatmaps and repeated sample consistency

Core metrics:

- CAGR
- Sharpe ratio
- Maximum drawdown (MDD)
- Volatility
- Worst-period behavior through train/test and walk-forward results

## Main Scripts

| Script | Purpose |
|---|---|
| [`fixed_weight_backtest.py`](fixed_weight_backtest.py) | Fixed SAA anchor backtest with monthly vs quarterly rebalancing |
| [`grid_search_backtest.py`](grid_search_backtest.py) | ETF-history restricted grid search from ETF inception period |
| [`grid_search_proxy_backtest.py`](grid_search_proxy_backtest.py) | Longer-history proxy test from 2003 onward |

## Results

Important generated outputs are committed under [`result/`](result/):

| File | Description |
|---|---|
| [`result/grid_search_backtest.png`](result/grid_search_backtest.png) | Restricted grid summary and robust region heatmaps |
| [`result/train_test_validation.csv`](result/train_test_validation.csv) | ETF-period train/test validation |
| [`result/walk_forward_validation.csv`](result/walk_forward_validation.csv) | ETF-period walk-forward validation |
| [`result/proxy_grid_search_full_results.csv`](result/proxy_grid_search_full_results.csv) | Full proxy-period grid results |
| [`result/proxy_train_test_validation.csv`](result/proxy_train_test_validation.csv) | Proxy train/test validation |
| [`result/proxy_walk_forward_validation.csv`](result/proxy_walk_forward_validation.csv) | Proxy walk-forward validation |

Recent reference results:

- ETF-period best Sharpe reference: `eq55_dom30_dur70_cash5`
- Proxy-period best Sharpe reference: `eq55_dom30_dur40_cash5`
- Proxy train-selected portfolio: `eq50_dom50_dur40_cash5`

These are reference points for interpretation. The project emphasis is on
whether nearby regions remain stable across periods, not on adopting the single
highest Sharpe portfolio.

## Setup

```bash
python3 -m pip install -r requirements.txt
```

Run the main analyses:

```bash
python3 fixed_weight_backtest.py
python3 grid_search_backtest.py
python3 grid_search_proxy_backtest.py
```

Downloaded monthly price data are cached in `data/cache/`, which is excluded
from git. The committed result files can be regenerated from the scripts.

## Backtesting Rules

See [`backtesting.md`](backtesting.md) for the project rules on monthly
rebalancing, transaction costs, KRW conversion, and look-ahead bias prevention.

Core assumptions:

- Monthly prices are sampled at month-end.
- Quarterly rebalancing uses March, June, September, and December.
- Transaction cost is 0.1% per one-way turnover.
- Sharpe ratio uses a 3.5% annual risk-free rate.

## Repository Structure

```text
backtest/   Backtesting engine and plotting utilities
data/       ETF and proxy data loaders
saa/        SAA anchor and restricted grid scenario definitions
taa/        Tactical allocation helper modules
result/     Generated charts and CSV validation outputs
reference/  Reference materials and project notes
ppt/        Presentation material
```

## Interpretation Note

This project should be read as SAA robustness research, not as an optimizer that
directly prescribes final weights. The strongest evidence comes from allocation
regions that repeatedly show acceptable Sharpe, controlled MDD, and stable
out-of-sample behavior.
