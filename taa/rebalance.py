"""
feature/taa-rebalance
레짐 컨펌 필터 + TAA 리밸런싱 변형

변형 정의:
    v1 — 컨펌 0개월 (즉시 전환, confirm_months=1)
    v2 — 컨펌 2개월 (3연속 발생 시 전환, confirm_months=3)
    v3 — 컨펌 1개월 (2연속 발생 시 전환, confirm_months=2)
"""

from __future__ import annotations

import pandas as pd

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from backtest.engine import run
from taa.cost import apply_cost


def confirm(regime_s: pd.Series, confirm_months: int) -> pd.Series:
    """
    N회 연속 동일 신호 발생 시에만 레짐 전환 확정.

    Parameters
    ----------
    regime_s       : 원시 레짐 Series (classify() 결과)
    confirm_months : 확정에 필요한 연속 발생 횟수
                     1 → 즉시 전환 (v1)
                     2 → 1개월 추가 대기 (v3)
                     3 → 2개월 추가 대기 (v2)

    Returns
    -------
    pd.Series[int] : 확정 레짐 Series (전환 전까지 이전 레짐 유지)

    Notes
    -----
    look-ahead bias: 반환값도 반드시 shift(1) 후 비중 적용에 사용.
    """
    # TODO: implement
    raise NotImplementedError


def run_taa(
    rets: pd.DataFrame,
    regime_s: pd.Series,
    confirm_months: int,
    rebal_months: set[int],
) -> tuple[pd.Series, int]:
    """
    TAA 전략 실행.
    내부에서 confirm() → shift(1) → signal.weights_series() → cost.apply_cost() 순으로 처리.

    Parameters
    ----------
    rets           : 월별 수익률 DataFrame
    regime_s       : 원시 레짐 Series (shift 전)
    confirm_months : 컨펌 개월 수 (1/2/3)
    rebal_months   : 리밸런싱 월 집합

    Returns
    -------
    nav     : 누적 NAV Series
    n_rebal : 리밸런싱 횟수
    """
    # TODO: implement
    raise NotImplementedError
