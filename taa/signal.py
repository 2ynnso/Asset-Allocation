"""
feature/taa-signal
레짐별 TAA 비중 룰 — SAA 앵커 ±10%p 오버레이 테이블

설계 원칙:
    - ANCHOR_WEIGHTS를 기준으로 레짐별로 ±10%p 이내에서 조정
    - 합계는 반드시 100%를 유지
    - 유니버스(티커 목록)는 고정 (config.TICKERS)
"""

from __future__ import annotations

import pandas as pd

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from saa.anchor import ANCHOR_WEIGHTS


# 레짐별 TAA 오버레이 비중 (SAA 앵커 ± 10%p)
# TODO: 레짐별 비중 확정 후 채워 넣기
TAA_WEIGHTS: dict[int, dict[str, float]] = {
    1: {},  # Goldilocks
    2: {},  # Overheating
    3: {},  # Recession
    4: {},  # Stagflation
}


def get_weights(regime: int) -> dict[str, float]:
    """
    레짐 번호를 받아 해당 TAA 비중 반환.
    미확정 레짐은 SAA 앵커 비중으로 폴백.

    Parameters
    ----------
    regime : 1~4 (taa.regime.classify() 결과)

    Returns
    -------
    dict[str, float] : 합계 1.0인 비중 dict
    """
    # TODO: implement
    raise NotImplementedError


def weights_series(regime_s: pd.Series, tickers: list[str]) -> pd.DataFrame:
    """
    레짐 시리즈 → 월별 비중 DataFrame.
    look-ahead bias 방지: 호출 전 regime_s에 shift(1) 적용 필수.

    Parameters
    ----------
    regime_s : shift(1) 적용된 월별 레짐 Series
    tickers  : config.TICKERS 순서

    Returns
    -------
    pd.DataFrame : index=날짜, columns=tickers, 행 합계=1.0
    """
    # TODO: implement
    raise NotImplementedError
