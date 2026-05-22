from pathlib import Path

ROOT = Path(__file__).parent

# ── ETF 유니버스 (고정) ───────────────────────────────────────────────────────
# TLT 제거(장기채 10년 이하 제한), SHY 제거, 한국채 2종 추가
# 114260.KS = KODEX TBOND (한국 국채 중단기)
# 148070.KS = KOSEF 10yr KTB (한국 10년 국채)
TICKERS = ['069500.KS', 'SPY', 'QQQ', 'IEF', 'BIL', '114260.KS', '148070.KS', 'GLD']
FX_TICKER = 'KRW=X'  # USD/KRW (1 USD = N KRW)

# KRW 표시 ETF — loader.py에서 USD 변환 적용
KRW_TICKERS = ['069500.KS', '114260.KS', '148070.KS']

# ── 기간 ─────────────────────────────────────────────────────────────────────
START_DATE = '2012-01-01'   # 114260.KS / 148070.KS 상장 기준
BT_START   = '2012-01-01'

# ── 백테스팅 파라미터 ─────────────────────────────────────────────────────────
TRANSACTION_COST = 0.001    # 0.1% 편도 turnover 기준
RISK_FREE_RATE   = 0.035    # 3.5% 연율 (Sharpe 계산 기준)

# ── 경로 ─────────────────────────────────────────────────────────────────────
CACHE_DIR  = ROOT / 'data' / 'cache'
RESULT_DIR = ROOT / 'result'
