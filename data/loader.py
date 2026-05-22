"""yfinance로 티커 수집. 한국 투자자 KRW 기준: 미국 ETF를 KRW로 환산."""

from __future__ import annotations

import pandas as pd
import yfinance as yf

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import TICKERS, FX_TICKER, CACHE_DIR, KRW_TICKERS

CACHE_FILE = CACHE_DIR / 'prices_monthly.parquet'


def fetch(start: str, end: str, use_cache: bool = True) -> pd.DataFrame:
    """
    ETF 월말 KRW 종가 반환 (한국 투자자 기준).

    - KRW ETF(KRW_TICKERS): 원화 가격 그대로 유지
    - USD ETF: KRW=X 환율 곱해 KRW로 변환 → FX 손익 포함
    - use_cache=True: 캐시 파일이 있으면 재사용, 없으면 다운로드 후 저장
    - 반환값: 결측 없는 월말 가격 DataFrame (단위: KRW, index=DatetimeIndex, freq='ME')
    """
    CACHE_DIR.mkdir(exist_ok=True)

    if use_cache and CACHE_FILE.exists():
        cached = pd.read_parquet(CACHE_FILE)
        cache_end = cached.index[-1].strftime('%Y-%m')
        target_end = pd.Timestamp(end).strftime('%Y-%m')
        if cache_end >= target_end:
            print(f"캐시 사용: {cached.index[0].date()} ~ {cached.index[-1].date()}")
            return cached

    all_tickers = TICKERS + [FX_TICKER]
    raw = yf.download(all_tickers, start=start, end=end, auto_adjust=True, progress=False)

    prices: pd.DataFrame = (
        raw['Close'] if isinstance(raw.columns, pd.MultiIndex) else raw.copy()
    )
    prices = prices.resample('ME').last()

    # USD 표시 ETF → KRW 변환 (한국 투자자 기준, KRW ETF는 변환 불필요)
    if FX_TICKER in prices.columns:
        fx = prices[FX_TICKER].ffill()
        usd_tickers = [t for t in TICKERS if t not in KRW_TICKERS]
        for tkr in usd_tickers:
            if tkr in prices.columns:
                prices[tkr] = prices[tkr] * fx  # USD × (KRW/USD) = KRW

    prices = prices[TICKERS].dropna()

    prices.to_parquet(CACHE_FILE)
    print(f"다운로드 완료: {prices.index[0].date()} ~ {prices.index[-1].date()} ({len(prices)}개월)")
    return prices
