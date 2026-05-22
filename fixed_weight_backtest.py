"""
고정 비중 자산배분 백테스팅
- 레짐 없음, SAA 앵커 비중 고정
- 월간(Monthly) / 분기(Quarterly) 리밸런싱 비교
"""

import warnings
warnings.filterwarnings('ignore')

from backtest.plot_style import setup_korean_font
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from datetime import datetime

from config import BT_START, START_DATE, RESULT_DIR
from data.loader import fetch
from saa.anchor import ANCHOR_WEIGHTS, ASSET_LABELS
from backtest.engine import run, calc_metrics, drawdown


# ── 폰트 ──────────────────────────────────────────────────────────────────────

KOREAN_FONT = setup_korean_font(verbose=True)

END_DATE = datetime.today().strftime('%Y-%m-%d')

STRATEGY_COLORS = {
    '월간 리밸런싱': '#e74c3c',
    '분기 리밸런싱': '#3498db',
    'SPY B&H':      '#7f8c8d',
}


# ── 시각화 ────────────────────────────────────────────────────────────────────

def plot(nav_dict: dict, spy_nav: pd.Series, rets: pd.DataFrame, metrics: pd.DataFrame):
    RESULT_DIR.mkdir(exist_ok=True)
    all_navs = {**nav_dict, 'SPY B&H': spy_nav}
    C  = STRATEGY_COLORS
    LW = {'월간 리밸런싱': 2.5, '분기 리밸런싱': 2.5, 'SPY B&H': 1.5}
    LS = {'월간 리밸런싱': '-',  '분기 리밸런싱': '-',  'SPY B&H': '--'}

    fig = plt.figure(figsize=(18, 22))
    fig.suptitle('고정 비중 자산배분 백테스팅  |  월간 vs 분기 리밸런싱  |  KRW 기준',
                 fontsize=16, fontweight='bold', y=0.998)
    gs = GridSpec(4, 2, figure=fig, hspace=0.50, wspace=0.35,
                  height_ratios=[3, 2, 2, 1.8])

    # ① 누적 수익률
    ax1 = fig.add_subplot(gs[0, :])
    for name, nav in all_navs.items():
        (nav * 100 - 100).plot(ax=ax1, label=name,
                               color=C[name], linewidth=LW[name], linestyle=LS[name])
    ax1.set_title('① 누적 수익률 (시작 = 0%)', fontsize=13)
    ax1.set_ylabel('수익률 (%)')
    ax1.legend(fontsize=11)
    ax1.grid(True, alpha=0.3)
    ax1.axhline(0, color='black', linewidth=0.7, linestyle='--')
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:.0f}%'))

    w_str = '\n'.join(f"  {ASSET_LABELS[k]:<22s} {v*100:.0f}%" for k, v in ANCHOR_WEIGHTS.items())
    ax1.text(0.015, 0.97, f'[ SAA 앵커 비중 ]\n{w_str}',
             transform=ax1.transAxes, fontsize=8.5, verticalalignment='top',
             bbox=dict(boxstyle='round,pad=0.6', facecolor='#f8f9fa', alpha=0.92,
                       edgecolor='#bbbbbb'), fontproperties=KOREAN_FONT)

    # ② MDD
    ax2 = fig.add_subplot(gs[1, :])
    for name, nav in all_navs.items():
        dd = drawdown(nav) * 100
        dd.plot(ax=ax2, label=name, color=C[name], linewidth=LW[name], linestyle=LS[name])
        if name != 'SPY B&H':
            ax2.fill_between(dd.index, dd, 0, alpha=0.13, color=C[name])
    ax2.set_title('② 최대낙폭 (MDD)', fontsize=13)
    ax2.set_ylabel('낙폭 (%)')
    ax2.legend(fontsize=11)
    ax2.grid(True, alpha=0.3)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:.0f}%'))

    # ③ 연도별 수익률
    ax3 = fig.add_subplot(gs[2, :])
    yearly = pd.DataFrame({k: v.resample('YE').last().pct_change().dropna() * 100
                           for k, v in all_navs.items()})
    x = np.arange(len(yearly))
    for j, name in enumerate(all_navs):
        ax3.bar(x + (j - 1) * 0.25, yearly[name], 0.25,
                label=name, color=C[name], alpha=0.85, edgecolor='white', linewidth=0.5)
    ax3.set_xticks(x)
    ax3.set_xticklabels([str(d.year) for d in yearly.index], rotation=45, fontsize=8)
    ax3.set_title('③ 연도별 수익률', fontsize=13)
    ax3.set_ylabel('수익률 (%)')
    ax3.axhline(0, color='black', linewidth=0.8)
    ax3.legend(fontsize=10)
    ax3.grid(True, alpha=0.3, axis='y')
    ax3.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:.0f}%'))

    # ④ 비중 파이
    ax4 = fig.add_subplot(gs[3, 0])
    pie_colors = ['#27ae60', '#2980b9', '#8e44ad', '#c0392b', '#e67e22', '#16a085', '#f39c12']
    ax4.pie(list(ANCHOR_WEIGHTS.values()),
            labels=[f"{k}\n{v*100:.0f}%" for k, v in ANCHOR_WEIGHTS.items()],
            colors=pie_colors, startangle=90,
            textprops={'fontsize': 8},
            wedgeprops={'edgecolor': 'white', 'linewidth': 1.5})
    ax4.set_title('④ SAA 앵커 비중', fontsize=13)

    # ⑤ 성과 테이블
    ax5 = fig.add_subplot(gs[3, 1])
    ax5.axis('off')
    tbl = metrics[['CAGR (%)', 'Sharpe', 'MDD (%)', '연간 리밸런싱']].reset_index()
    t = ax5.table(cellText=[[str(v) for v in row] for _, row in tbl.iterrows()],
                  colLabels=list(tbl.columns), cellLoc='center', loc='center')
    t.auto_set_font_size(False)
    t.set_fontsize(9)
    t.scale(1, 1.9)
    for j in range(len(tbl.columns)):
        t[0, j].set_facecolor('#2c3e50')
        t[0, j].set_text_props(color='white', fontweight='bold')
    for i in range(1, len(tbl) + 1):
        for j in range(len(tbl.columns)):
            t[i, j].set_facecolor('#f5f5f5' if i % 2 == 0 else 'white')
    ax5.set_title('⑤ 성과 요약', fontsize=13)

    out = RESULT_DIR / 'fixed_weight_backtest.png'
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"차트 저장: {out}")

    # 롤링 비교
    fig2, axes = plt.subplots(2, 1, figsize=(16, 10))
    fig2.suptitle('월간 vs 분기 리밸런싱  |  롤링 1년 수익률·변동성  |  KRW 기준',
                  fontsize=14, fontweight='bold')
    for ax, title, fn in [
        (axes[0], '롤링 1년 수익률 (%)', lambda n: n.pct_change(12) * 100),
        (axes[1], '롤링 1년 변동성 (%)',
         lambda n: n.pct_change().rolling(12).std() * np.sqrt(12) * 100),
    ]:
        for name, nav in nav_dict.items():
            fn(nav).plot(ax=ax, label=name, color=C[name], linewidth=2.0)
        ax.set_title(title, fontsize=12)
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.3)
        ax.axhline(0, color='black', linewidth=0.7, linestyle='--')
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:.1f}%'))

    out2 = RESULT_DIR / 'fixed_weight_rolling.png'
    plt.savefig(out2, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"롤링 차트 저장: {out2}")


# ── 메인 ──────────────────────────────────────────────────────────────────────

def main():
    print('=' * 70)
    print('  고정 비중 자산배분 백테스팅  |  월간 vs 분기 리밸런싱')
    print('=' * 70)

    prices = fetch(START_DATE, END_DATE).loc[BT_START:].dropna()
    rets   = prices.pct_change().dropna()
    print(f"백테스팅: {rets.index[0].date()} ~ {rets.index[-1].date()} ({len(rets)}개월)")

    nav_m, n_m = run(rets, ANCHOR_WEIGHTS, rebal_months=set(range(1, 13)))
    nav_q, n_q = run(rets, ANCHOR_WEIGHTS, rebal_months={3, 6, 9, 12})
    spy_nav = (1 + rets['SPY']).cumprod()

    nav_dict    = {'월간 리밸런싱': nav_m, '분기 리밸런싱': nav_q}
    n_rebal_dict = {'월간 리밸런싱': n_m,  '분기 리밸런싱': n_q}
    n_yrs = len(rets) / 12
    print(f"  월간: {n_m}회 (연 {n_m/n_yrs:.1f}회)  /  분기: {n_q}회 (연 {n_q/n_yrs:.1f}회)")

    rows = {k: calc_metrics(v, n_rebal_dict[k]) for k, v in nav_dict.items()}
    rows['SPY B&H'] = calc_metrics(spy_nav, 0)
    metrics = pd.DataFrame(rows).T
    metrics.index.name = '전략'
    print('\n' + metrics.to_string())

    plot(nav_dict, spy_nav, rets, metrics)
    print('\n완료.')
    return nav_dict, metrics


if __name__ == '__main__':
    main()
