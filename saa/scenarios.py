"""
Restricted Grid Search 시나리오 정의.

목적은 최고 Sharpe 하나를 고르는 것이 아니라 기존 SAA 앵커 철학을
유지한 상태에서 강건한 allocation region을 찾는 것이다.

Grid 축
  - equity_pct                  : 0.30 / 0.35 / 0.40 / 0.45 / 0.50 / 0.55
  - domestic_equity_ratio       : 0.30 / 0.40 / 0.50 / 0.60  (주식 내부 국내 비중)
  - short_bond_ratio            : 0.40 / 0.50 / 0.60 / 0.70  (채권 내부 단기 비중)
  - cash_pct                    : 0.05 / 0.10 / 0.15

공통 제약
  - Gold 5% 고정
  - 채권 총비중 최소 35%
  - 미국주식 전체 포트폴리오 비중 50% 이하
  - 한국채권 비중 유지를 위해 채권 내부 국내채권 50% 고정

키 형식:
  eq{equity}_dom{domestic_equity_ratio}_dur{short_bond_ratio}_cash{cash}
  예) eq40_dom50_dur60_cash10

현금성 자산은 별도 티커가 없으므로 BIL에 배정한다. BIL 비중은
미국 단기채 몫과 cash_pct를 합산한 값이다.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product


# ── 축 레벨 ──────────────────────────────────────────────────────────────────
EQUITY_LEVELS = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55]
DOMESTIC_LEVELS = [0.30, 0.40, 0.50, 0.60]
DURATION_LEVELS = [0.40, 0.50, 0.60, 0.70]
CASH_LEVELS = [0.05, 0.10, 0.15]

GOLD_PCT = 0.05
DOMESTIC_BOND_RATIO = 0.50
MIN_BOND_PCT = 0.35
MAX_US_EQUITY_PCT = 0.50


@dataclass(frozen=True)
class ScenarioMeta:
    equity: float
    domestic: float
    duration: float
    cash: float
    bond: float
    domestic_stock: float
    us_stock: float


# ── 레퍼런스 포트폴리오 ──────────────────────────────────────────────────────
REFERENCE_PORTFOLIOS: dict[str, dict[str, float]] = {
    # 글로벌 60/40
    'global_60_40': {'SPY': 0.60, 'IEF': 0.40},
    # All Weather 변형 (TLT->IEF+148070.KS, 원자재->GLD)
    'all_weather': {
        'SPY': 0.30, 'IEF': 0.40, '148070.KS': 0.15, 'GLD': 0.075, 'BIL': 0.075,
    },
    # 벤치마크
    'spy_100': {'SPY': 1.00},
}


def scenario_key(
    equity_pct: float,
    domestic_equity_ratio: float,
    short_bond_ratio: float,
    cash_pct: float,
) -> str:
    return (
        f'eq{int(round(equity_pct * 100))}'
        f'_dom{int(round(domestic_equity_ratio * 100))}'
        f'_dur{int(round(short_bond_ratio * 100))}'
        f'_cash{int(round(cash_pct * 100))}'
    )


def make_weights(
    equity_pct: float,
    domestic_equity_ratio: float,
    short_bond_ratio: float,
    cash_pct: float,
    gold_pct: float = GOLD_PCT,
    domestic_bond_ratio: float = DOMESTIC_BOND_RATIO,
) -> dict[str, float]:
    """Restricted grid 파라미터로 포트폴리오 비중 딕셔너리를 생성한다."""
    assert 0.0 <= domestic_equity_ratio <= 1.0
    assert 0.0 <= short_bond_ratio <= 1.0
    assert 0.0 <= equity_pct + cash_pct + gold_pct <= 1.0

    bond_pct = 1.0 - equity_pct - cash_pct - gold_pct
    domestic_stock = equity_pct * domestic_equity_ratio
    foreign_equity = equity_pct - domestic_stock
    short_bond = bond_pct * short_bond_ratio
    long_bond = bond_pct * (1.0 - short_bond_ratio)

    assert bond_pct >= MIN_BOND_PCT, "채권 총비중이 최소 제약보다 낮음"
    assert foreign_equity <= MAX_US_EQUITY_PCT, "미국주식 비중이 최대 제약 초과"

    w = {
        '069500.KS': domestic_stock,
        'SPY': foreign_equity * (2 / 3),
        'QQQ': foreign_equity * (1 / 3),
        'IEF': long_bond * (1.0 - domestic_bond_ratio),
        'BIL': short_bond * (1.0 - domestic_bond_ratio) + cash_pct,
        '114260.KS': short_bond * domestic_bond_ratio,
        '148070.KS': long_bond * domestic_bond_ratio,
        'GLD': gold_pct,
    }
    assert abs(sum(w.values()) - 1.0) < 1e-9, f"비중 합계 오류: {sum(w.values()):.6f}"
    return w


def make_meta(
    equity_pct: float,
    domestic_equity_ratio: float,
    short_bond_ratio: float,
    cash_pct: float,
) -> ScenarioMeta:
    domestic_stock = equity_pct * domestic_equity_ratio
    us_stock = equity_pct - domestic_stock
    return ScenarioMeta(
        equity=equity_pct,
        domestic=domestic_equity_ratio,
        duration=short_bond_ratio,
        cash=cash_pct,
        bond=1.0 - equity_pct - cash_pct - GOLD_PCT,
        domestic_stock=domestic_stock,
        us_stock=us_stock,
    )


SCENARIO_META: dict[str, ScenarioMeta] = {}
ALL_SCENARIOS: dict[str, dict[str, float]] = {}

for e, d, s, c in product(EQUITY_LEVELS, DOMESTIC_LEVELS, DURATION_LEVELS, CASH_LEVELS):
    bond_pct = 1.0 - e - c - GOLD_PCT
    us_stock = e * (1.0 - d)
    if bond_pct < MIN_BOND_PCT or us_stock > MAX_US_EQUITY_PCT:
        continue

    key = scenario_key(e, d, s, c)
    SCENARIO_META[key] = make_meta(e, d, s, c)
    ALL_SCENARIOS[key] = make_weights(e, d, s, c)


assert ALL_SCENARIOS, "유효한 restricted grid 시나리오가 없습니다."
assert len(ALL_SCENARIOS) == len(SCENARIO_META), "시나리오/메타데이터 수 불일치"
