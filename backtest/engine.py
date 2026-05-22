"""
포트폴리오 수익률 계산 기준선.

Look-ahead bias 금지: rets는 반드시 비중 결정 시점 이후의 수익률만 포함해야 한다.
레짐·시그널 기반 비중을 사용할 경우 호출 전에 shift(1) 적용 필수.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import TRANSACTION_COST, RISK_FREE_RATE


def drawdown(nav: pd.Series) -> pd.Series:
    """누적 NAV로부터 낙폭 시리즈 계산."""
    return (nav - nav.cummax()) / nav.cummax()


def run(
    rets: pd.DataFrame,
    weights: dict[str, float],
    rebal_months: set[int],
    cost: float = TRANSACTION_COST,
) -> tuple[pd.Series, int]:
    """
    고정 비중 백테스팅 엔진.

    Parameters
    ----------
    rets         : 월별 수익률 DataFrame. look-ahead bias 없이 정렬된 상태로 전달.
    weights      : 목표 비중 dict. 합계 1.0이어야 함.
    rebal_months : 리밸런싱 실행 월 집합.
                   월간 → set(range(1, 13))
                   분기 → {3, 6, 9, 12}
    cost         : 편도 turnover 당 거래비용 (기본 0.1%)

    Returns
    -------
    nav     : 누적 NAV Series (시작=1.0)
    n_rebal : 실제 리밸런싱 발생 횟수
    """
    w = pd.Series(weights)
    port_w = w.copy()
    nav = [1.0]
    n_rebal = 0

    for date in rets.index:
        if date.month in rebal_months:
            turnover = float((w - port_w).abs().sum()) / 2
            c = turnover * cost
            if turnover > 1e-8:
                n_rebal += 1
            r = float((w * rets.loc[date]).sum())
            nav.append(nav[-1] * (1 + r - c))
            asset_vals = w * (1 + rets.loc[date])
            port_w = asset_vals / asset_vals.sum()
        else:
            r = float((port_w * rets.loc[date]).sum())
            nav.append(nav[-1] * (1 + r))
            asset_vals = port_w * (1 + rets.loc[date])
            port_w = asset_vals / asset_vals.sum()

    return pd.Series(nav[1:], index=rets.index), n_rebal


def calc_metrics(nav: pd.Series, n_rebal: int = 0) -> dict:
    """CAGR / 변동성 / Sharpe / MDD / 연간 리밸런싱 횟수."""
    n_yrs = len(nav) / 12
    rf = (1 + RISK_FREE_RATE) ** (1 / 12) - 1
    mr = nav.pct_change().dropna()

    return {
        'CAGR (%)':       round(((nav.iloc[-1] / nav.iloc[0]) ** (1 / n_yrs) - 1) * 100, 2),
        'Volatility (%)': round(float(mr.std()) * np.sqrt(12) * 100, 2),
        'Sharpe':         round((float(mr.mean()) - rf) / float(mr.std()) * np.sqrt(12), 3),
        'MDD (%)':        round(float(drawdown(nav).min()) * 100, 2),
        '연간 리밸런싱':  round(n_rebal / n_yrs, 1),
    }
