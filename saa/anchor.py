"""SAA 앵커 비중 — main 확정값. 변경 시 PR 필요."""

# 최종 SAA 앵커 비중
# 주식 30% / 채권+현금 65% / Gold 5%
# make_weights(equity=0.30, domestic_stock=0.10, short_bond=0.70) 기준
# 단기채(BIL+114260.KS) 45.5% : 장기채(IEF+148070.KS) 19.5% ≈ 70:30
# MDD 방어 우선 — 148070.KS(한국 10년채) 축소, 단기채 확대
ANCHOR_WEIGHTS: dict[str, float] = {
    '069500.KS': 0.10,    # 국내주식 KOSPI200  — KODEX 200 (최소 10%)
    'SPY':        0.1333,  # 미국주식 S&P500
    'QQQ':        0.0667,  # 미국주식 NASDAQ100
    'IEF':        0.0975,  # 미국 중장기채 (~7-10년)
    'BIL':        0.2275,  # 미국 T-bill (단기채)
    '114260.KS':  0.2275,  # 한국 단기채 (KODEX TBOND)
    '148070.KS':  0.0975,  # 한국 10년 국채 (KOSEF 10yr KTB)
    'GLD':        0.05,    # Gold
}

assert abs(sum(ANCHOR_WEIGHTS.values()) - 1.0) < 1e-9, "비중 합계 오류"

ASSET_LABELS: dict[str, str] = {
    '069500.KS': '국내주식 KOSPI200',
    'SPY':        '미국주식 S&P500',
    'QQQ':        '미국주식 NASDAQ100',
    'IEF':        '미국 중장기채',
    'BIL':        '미국 T-bill',
    '114260.KS':  '한국 국채(중단기)',
    '148070.KS':  '한국 10년 국채',
    'GLD':        'Gold',
}
