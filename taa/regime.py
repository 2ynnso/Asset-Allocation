"""
feature/taa-regime
CFNAI + CPI YoY MA3 + VIX → 레짐 1~4 분류

레짐 정의:
    1 — Goldilocks    (성장↑, 물가 안정)
    2 — Overheating   (성장↑, 물가↑)
    3 — Recession     (성장↓, or VIX > 25)
    4 — Stagflation   (성장↓, 물가↑)
"""

from __future__ import annotations

import pandas as pd


REGIME_LABELS: dict[int, str] = {
    1: 'Goldilocks',
    2: 'Overheating',
    3: 'Recession',
    4: 'Stagflation',
}

VIX_THRESHOLD = 25.0


def classify(macro: pd.DataFrame, pmi_threshold: float = 0.0) -> pd.Series:
    """
    월별 원시 레짐 분류.

    Parameters
    ----------
    macro          : 컬럼 ['PMI', 'CPI_YoY_MA3', 'VIX'] 포함 월말 DataFrame
    pmi_threshold  : 성장 판별 기준값 (CFNAI=0.0, ISM PMI=50.0)

    Returns
    -------
    pd.Series[int] : 월별 레짐 번호 (1~4)

    Notes
    -----
    look-ahead bias: 이 함수는 t월 말 데이터 기준 레짐을 반환한다.
    실제 비중 적용은 반드시 shift(1) 후 t+1월에 사용해야 한다.
    """
    # TODO: implement
    raise NotImplementedError


def raw_to_monthly(macro: pd.DataFrame, pmi_threshold: float = 0.0) -> pd.Series:
    """classify() 결과를 월말 인덱스로 정렬하여 반환."""
    # TODO: implement
    raise NotImplementedError
