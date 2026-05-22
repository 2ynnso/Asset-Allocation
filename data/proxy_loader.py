"""Long-history proxy return loader for robust asset-allocation tests.

This module intentionally stays separate from data.loader.  The output columns
match the ETF universe, but several series are asset-class proxies rather than
tradable ETF histories.
"""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pandas_datareader.data as web
import yfinance as yf

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import CACHE_DIR, TICKERS


PROXY_START_DATE = "2003-01-01"
PROXY_CACHE_FILE = CACHE_DIR / "proxy_prices_monthly.parquet"
PROXY_META_FILE = CACHE_DIR / "proxy_metadata.csv"

YAHOO_PROXY_TICKERS = {
    "069500.KS": "^KS200",  # KOSPI200 price index, not total return.
    "SPY": "SPY",          # Adjusted ETF price, dividends included.
    "QQQ": "QQQ",          # Adjusted ETF price, dividends included.
    "IEF": "IEF",          # Adjusted ETF price, dividends included.
    "GLD": "GC=F",         # Gold futures continuous price proxy.
}

FRED_SERIES = [
    "DEXKOUS",           # KRW per USD.
    "DTB3",              # 3M U.S. T-Bill discount rate.
    "IR3TCD01KRM156N",   # Korea 3M CD rate.
    "IRLTLT01KRM156N",   # Korea 10Y government bond yield.
]

PROXY_METADATA = [
    {
        "asset": "069500.KS",
        "proxy": "^KS200",
        "source": "Yahoo Finance",
        "method": "KOSPI200 price index in KRW",
        "limitation": "Price index proxy; dividends are not reinvested.",
    },
    {
        "asset": "SPY",
        "proxy": "SPY adjusted close",
        "source": "Yahoo Finance",
        "method": "Adjusted ETF return converted to KRW with FRED DEXKOUS",
        "limitation": "ETF proxy rather than official S&P 500 total return index.",
    },
    {
        "asset": "QQQ",
        "proxy": "QQQ adjusted close",
        "source": "Yahoo Finance",
        "method": "Adjusted ETF return converted to KRW with FRED DEXKOUS",
        "limitation": "ETF proxy rather than official Nasdaq-100 total return index.",
    },
    {
        "asset": "IEF",
        "proxy": "IEF adjusted close",
        "source": "Yahoo Finance",
        "method": "Adjusted ETF return converted to KRW with FRED DEXKOUS",
        "limitation": "Starts in 2002; usable for 2003+, but still ETF based.",
    },
    {
        "asset": "BIL",
        "proxy": "DTB3",
        "source": "FRED",
        "method": "Monthly carry return from prior 3M T-Bill rate, converted to KRW",
        "limitation": "Synthetic cash return; ignores exact bill roll mechanics.",
    },
    {
        "asset": "114260.KS",
        "proxy": "IR3TCD01KRM156N",
        "source": "FRED/OECD",
        "method": "Monthly carry return from prior Korea 3M CD rate",
        "limitation": "Synthetic Korean short-rate return, not a bond ETF total return.",
    },
    {
        "asset": "148070.KS",
        "proxy": "IRLTLT01KRM156N",
        "source": "FRED/OECD",
        "method": "Synthetic 10Y KTB return: carry minus duration times yield change",
        "limitation": "Approximate duration model; ignores convexity and roll-down detail.",
    },
    {
        "asset": "GLD",
        "proxy": "GC=F",
        "source": "Yahoo Finance",
        "method": "Gold futures price converted to KRW with FRED DEXKOUS",
        "limitation": "Futures proxy, not London spot or GLD adjusted close.",
    },
]


def _monthly_yahoo_prices(start: str, end: str) -> pd.DataFrame:
    raw = yf.download(
        list(YAHOO_PROXY_TICKERS.values()),
        start=start,
        end=end,
        auto_adjust=True,
        progress=False,
    )
    prices = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]
    prices = prices.rename(columns={v: k for k, v in YAHOO_PROXY_TICKERS.items()})
    return prices.resample("ME").last()


def _monthly_fred(start: str, end: str) -> pd.DataFrame:
    fred = web.DataReader(FRED_SERIES, "fred", start, end)
    monthly = pd.DataFrame(index=pd.date_range(start, end, freq="ME"))

    daily_cols = ["DEXKOUS", "DTB3"]
    daily = fred[daily_cols].resample("ME").last()
    monthly[daily_cols] = daily.reindex(monthly.index).ffill()

    for col in ["IR3TCD01KRM156N", "IRLTLT01KRM156N"]:
        series = fred[col].dropna()
        series.index = series.index.to_period("M").to_timestamp("M")
        monthly[col] = series.reindex(monthly.index).ffill()

    return monthly.ffill()


def _cash_return(rate_pct: pd.Series) -> pd.Series:
    carry = rate_pct.shift(1).fillna(rate_pct) / 100 / 12
    return carry.clip(lower=-0.02, upper=0.03)


def _duration_return(yield_pct: pd.Series, duration: float) -> pd.Series:
    y_prev = yield_pct.shift(1).fillna(yield_pct)
    carry = y_prev / 100 / 12
    price_return = -duration * (yield_pct - y_prev) / 100
    return (carry + price_return).clip(lower=-0.20, upper=0.20)


def _price_from_returns(rets: pd.DataFrame, base: float = 100.0) -> pd.DataFrame:
    return base * (1 + rets).cumprod()


def fetch_proxy_prices(start: str = PROXY_START_DATE, end: str | None = None,
                       use_cache: bool = True) -> pd.DataFrame:
    """Return monthly KRW proxy price indices with the same columns as TICKERS."""
    CACHE_DIR.mkdir(exist_ok=True)
    end = end or pd.Timestamp.today().strftime("%Y-%m-%d")

    if use_cache and PROXY_CACHE_FILE.exists():
        cached = pd.read_parquet(PROXY_CACHE_FILE)
        start_ts = pd.Timestamp(start) + pd.DateOffset(months=2)
        end_ts = pd.Timestamp(end).to_period("M").to_timestamp("M")
        if cached.index[0] <= start_ts and cached.index[-1] >= end_ts:
            print(f"Proxy 캐시 사용: {cached.index[0].date()} ~ {cached.index[-1].date()}")
            return cached.loc[pd.Timestamp(start):]

    yahoo = _monthly_yahoo_prices(start, end)
    fred = _monthly_fred(start, end)
    fx = fred["DEXKOUS"]

    rets = pd.DataFrame(index=yahoo.index.union(fred.index).sort_values())
    rets["069500.KS"] = yahoo["069500.KS"].pct_change()

    for asset in ["SPY", "QQQ", "IEF", "GLD"]:
        krw_price = yahoo[asset].reindex(rets.index).ffill() * fx.reindex(rets.index).ffill()
        rets[asset] = krw_price.pct_change()

    usd_cash_usd = _cash_return(fred["DTB3"])
    fx_ret = fx.pct_change().fillna(0.0)
    rets["BIL"] = (1 + usd_cash_usd.reindex(rets.index).ffill()) * (1 + fx_ret.reindex(rets.index).fillna(0.0)) - 1
    rets["114260.KS"] = _cash_return(fred["IR3TCD01KRM156N"]).reindex(rets.index).ffill()
    rets["148070.KS"] = _duration_return(fred["IRLTLT01KRM156N"], duration=8.0).reindex(rets.index).ffill()

    rets = rets[TICKERS].replace([np.inf, -np.inf], np.nan).dropna()
    prices = _price_from_returns(rets)

    prices.to_parquet(PROXY_CACHE_FILE)
    pd.DataFrame(PROXY_METADATA).to_csv(PROXY_META_FILE, index=False, encoding="utf-8-sig")
    print(f"Proxy 다운로드 완료: {prices.index[0].date()} ~ {prices.index[-1].date()} ({len(prices)}개월)")
    return prices
