"""069500.KS 원화 → 달러 환산."""

import pandas as pd
import yfinance as yf

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import FX_TICKER


def fetch_usdkrw(start: str, end: str) -> pd.Series:
    """USD/KRW 월말 환율 시리즈 반환 (1 USD = N KRW)."""
    raw = yf.download(FX_TICKER, start=start, end=end, auto_adjust=True, progress=False)
    if isinstance(raw.columns, pd.MultiIndex):
        series = raw['Close'][FX_TICKER]
    else:
        series = raw['Close']
    return series.resample('ME').last().ffill()


def to_usd(price_krw: pd.Series, fx: pd.Series) -> pd.Series:
    """KRW 가격 시리즈를 USD로 변환."""
    aligned_fx = fx.reindex(price_krw.index, method='ffill')
    return price_krw / aligned_fx
