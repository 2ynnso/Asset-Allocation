"""
feature/taa-rebalance
TAA 거래비용 적용 — SAA 대비 추가 turnover 비용 계산

설계 원칙:
    - 레짐 전환 시에만 거래비용 부과 (비중 변경이 없으면 cost=0)
    - 편도 turnover 기준 0.1% (config.TRANSACTION_COST)
"""

from __future__ import annotations

import pandas as pd

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import TRANSACTION_COST


def turnover(prev_w: pd.Series, target_w: pd.Series) -> float:
    """
    편도 turnover 계산.
    turnover = Σ|target - prev| / 2
    """
    # TODO: implement
    raise NotImplementedError


def apply_cost(
    nav_prev: float,
    ret: float,
    prev_w: pd.Series,
    target_w: pd.Series,
    cost: float = TRANSACTION_COST,
) -> float:
    """
    거래비용 적용 후 당월 NAV 반환.

    비중 변경이 없으면 cost=0.
    비중 변경이 있을 때만 turnover * cost 차감.
    """
    # TODO: implement
    raise NotImplementedError
