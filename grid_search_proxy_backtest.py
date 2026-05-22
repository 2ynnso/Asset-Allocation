"""
Proxy 기반 장기 Restricted Grid Search 강건성 테스트.

기존 ETF-only 백테스트와 분리해 2003년 이후 asset-class proxy return으로
anchor-centered restricted grid의 전체기간, train/test, walk-forward 성과를 확인한다.
"""

import warnings
warnings.filterwarnings("ignore")

from datetime import datetime

from backtest.plot_style import setup_korean_font
import matplotlib.pyplot as plt
import pandas as pd

from config import RESULT_DIR
from data.proxy_loader import PROXY_START_DATE, fetch_proxy_prices
from saa.anchor import ANCHOR_WEIGHTS
from saa.scenarios import ALL_SCENARIOS, SCENARIO_META
from backtest.engine import run, calc_metrics


KOREAN_FONT = setup_korean_font()

END_DATE = datetime.today().strftime("%Y-%m-%d")
REBAL = {3, 6, 9, 12}
TRAIN_END = "2014-12-31"
TEST_START = "2015-01-31"


def _metrics_for(rets: pd.DataFrame, weights: dict[str, float]) -> dict:
    nav, n = run(rets, weights, REBAL)
    return calc_metrics(nav, n)


def _grid_results_df(rets: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for key, weights in ALL_SCENARIOS.items():
        meta = SCENARIO_META[key]
        row = {
            "portfolio": key,
            "equity": int(round(meta.equity * 100)),
            "domestic": int(round(meta.domestic * 100)),
            "duration": int(round(meta.duration * 100)),
            "cash": int(round(meta.cash * 100)),
            "bond": int(round(meta.bond * 100)),
            "domestic_stock": round(meta.domestic_stock * 100, 2),
            "us_stock": round(meta.us_stock * 100, 2),
            **_metrics_for(rets, weights),
        }
        rows.append(row)
    return pd.DataFrame(rows).set_index("portfolio")


def _save_validation_plot(summary: pd.DataFrame, train_key: str, full_key: str):
    labels = {
        "train_selected_test": f"Train 선택\n{train_key}",
        "full_best_test": f"전체기간 최고\n{full_key}",
        "anchor_test": "현재 앵커",
    }
    metrics = ["CAGR (%)", "Sharpe", "MDD (%)", "Volatility (%)"]
    plot_df = summary.loc[list(labels), metrics].astype(float)

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(
        f"Proxy Train/Test 검증 | Train ~ {TRAIN_END} | Test {TEST_START} ~",
        fontsize=14,
        fontweight="bold",
    )
    colors = ["#1a5276", "#c0392b", "#7f8c8d"]
    for ax, metric in zip(axes.ravel(), metrics):
        vals = plot_df[metric]
        ax.bar(range(len(vals)), vals, color=colors, edgecolor="white", linewidth=0.6)
        ax.set_xticks(range(len(vals)))
        ax.set_xticklabels([labels[i] for i in plot_df.index], fontsize=9)
        ax.set_title(metric, fontsize=11)
        ax.grid(True, axis="y", alpha=0.3)
        fmt = "{:.3f}" if metric == "Sharpe" else "{:.2f}%"
        offset = max(abs(vals).max() * 0.025, 0.02)
        for i, val in enumerate(vals):
            va = "bottom" if val >= 0 else "top"
            ax.text(i, val + (offset if val >= 0 else -offset),
                    fmt.format(val), ha="center", va=va, fontsize=9)

    out = RESULT_DIR / "proxy_train_test_validation.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Proxy Train/Test 차트 저장: {out}")


def run_train_test_validation(rets: pd.DataFrame, full_df: pd.DataFrame) -> pd.DataFrame:
    train_rets = rets.loc[:TRAIN_END]
    test_rets = rets.loc[TEST_START:]
    full_best_key = full_df["Sharpe"].idxmax()

    train_df = _grid_results_df(train_rets)
    train_best_key = train_df["Sharpe"].idxmax()

    rows = {
        "train_selected_train": {
            "selection": "train_best",
            "portfolio": train_best_key,
            "period": f"{train_rets.index[0].date()} ~ {train_rets.index[-1].date()}",
            **train_df.loc[train_best_key].to_dict(),
        },
        "train_selected_test": {
            "selection": "train_best",
            "portfolio": train_best_key,
            "period": f"{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}",
            **_metrics_for(test_rets, ALL_SCENARIOS[train_best_key]),
        },
        "full_best_full": {
            "selection": "full_sample_best",
            "portfolio": full_best_key,
            "period": f"{rets.index[0].date()} ~ {rets.index[-1].date()}",
            **full_df.loc[full_best_key].to_dict(),
        },
        "full_best_test": {
            "selection": "full_sample_best",
            "portfolio": full_best_key,
            "period": f"{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}",
            **_metrics_for(test_rets, ALL_SCENARIOS[full_best_key]),
        },
        "anchor_test": {
            "selection": "anchor",
            "portfolio": "anchor",
            "period": f"{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}",
            **_metrics_for(test_rets, ANCHOR_WEIGHTS),
        },
    }
    summary = pd.DataFrame(rows).T
    metric_cols = ["CAGR (%)", "Sharpe", "MDD (%)", "Volatility (%)", "연간 리밸런싱"]
    summary = summary[["selection", "portfolio", "period", *metric_cols]]
    out = RESULT_DIR / "proxy_train_test_validation.csv"
    summary.to_csv(out, encoding="utf-8-sig")
    _save_validation_plot(summary, train_best_key, full_best_key)
    print(f"Proxy Train/Test CSV 저장: {out}")
    print("\n" + summary[["portfolio", "period", *metric_cols]].to_string())
    return summary


def run_walk_forward_validation(rets: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for year in range(2008, rets.index[-1].year + 1):
        train_rets = rets.loc[:f"{year - 1}-12-31"]
        test_rets = rets.loc[f"{year}-01-01":f"{year}-12-31"]
        if len(train_rets) < 48 or len(test_rets) < 6:
            continue
        train_df = _grid_results_df(train_rets)
        selected_key = train_df["Sharpe"].idxmax()
        rows.append({
            "test_year": year,
            "train_period": f"{train_rets.index[0].date()} ~ {train_rets.index[-1].date()}",
            "test_period": f"{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}",
            "selected_portfolio": selected_key,
            "train_sharpe": train_df.loc[selected_key, "Sharpe"],
            **_metrics_for(test_rets, ALL_SCENARIOS[selected_key]),
        })
    wf = pd.DataFrame(rows)
    out = RESULT_DIR / "proxy_walk_forward_validation.csv"
    wf.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"Proxy Walk-forward CSV 저장: {out}")
    return wf


def main():
    RESULT_DIR.mkdir(exist_ok=True)
    print("=" * 72)
    print(f"  Proxy Restricted Grid Search 강건성 테스트 | {len(ALL_SCENARIOS)}개 조합 | KRW 기준")
    print("=" * 72)

    prices = fetch_proxy_prices(PROXY_START_DATE, END_DATE)
    rets = prices.pct_change().dropna()
    print(f"Proxy 백테스팅 기간: {rets.index[0].date()} ~ {rets.index[-1].date()} ({len(rets)}개월)")

    full_df = _grid_results_df(rets)
    full_out = RESULT_DIR / "proxy_grid_search_full_results.csv"
    full_df.to_csv(full_out, encoding="utf-8-sig")
    full_best_key = full_df["Sharpe"].idxmax()
    print(f"전체기간 최고 Sharpe: {full_best_key}")
    print(full_df.loc[[full_best_key]][["CAGR (%)", "Sharpe", "MDD (%)", "Volatility (%)"]].to_string())
    print(f"Proxy 전체기간 결과 CSV 저장: {full_out}")

    run_train_test_validation(rets, full_df)
    run_walk_forward_validation(rets)
    print("완료.")
    return full_df


if __name__ == "__main__":
    main()
