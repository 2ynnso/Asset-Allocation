"""
Restricted Grid Search 백테스팅 (KRW 기준)

출력:
  - CAGR / Sharpe / MDD 상위 10개 랭킹 테이블 (콘솔 + 차트)
  - MDD ≥ -25% 조건 + Sharpe 최대 조합 자동 추천
  - Robust region 히트맵: x=domestic, y=duration, 색=median metric
  - Train/Test 및 연도별 walk-forward 검증 CSV
"""

import warnings
warnings.filterwarnings('ignore')

from backtest.plot_style import setup_korean_font
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from datetime import datetime

from config import BT_START, START_DATE, RESULT_DIR
from data.loader import fetch
from saa.anchor import ANCHOR_WEIGHTS
from saa.scenarios import (
    ALL_SCENARIOS, REFERENCE_PORTFOLIOS,
    EQUITY_LEVELS, DOMESTIC_LEVELS, DURATION_LEVELS, CASH_LEVELS,
    SCENARIO_META,
)
from backtest.engine import run, calc_metrics


KOREAN_FONT = setup_korean_font()

END_DATE    = datetime.today().strftime('%Y-%m-%d')
REBAL       = {3, 6, 9, 12}   # 분기 리밸런싱
MDD_CUTOFF  = -25.0            # 자동 추천 MDD 필터 (%)
TRAIN_END   = '2019-12-31'
TEST_START  = '2020-01-31'
EQ_COLORS   = {30: '#1a5276', 35: '#2471a3', 40: '#229954',
               45: '#d4ac0d', 50: '#e67e22', 55: '#c0392b'}


# ── 백테스팅 ─────────────────────────────────────────────────────────────────

def run_all(rets: pd.DataFrame) -> dict:
    results = {}
    for key, w in ALL_SCENARIOS.items():
        nav, n = run(rets, w, REBAL)
        results[key] = calc_metrics(nav, n)
    nav, n = run(rets, ANCHOR_WEIGHTS, REBAL)
    results['anchor'] = calc_metrics(nav, n)
    for key, w in REFERENCE_PORTFOLIOS.items():
        nav, n = run(rets, w, REBAL)
        results[key] = calc_metrics(nav, n)
    return results


def build_df(results: dict) -> pd.DataFrame:
    rows = []
    for key, m in results.items():
        row = {'key': key, **m}
        if key in SCENARIO_META:
            meta = SCENARIO_META[key]
            row['equity'] = int(round(meta.equity * 100))
            row['domestic'] = int(round(meta.domestic * 100))
            row['duration'] = int(round(meta.duration * 100))
            row['cash'] = int(round(meta.cash * 100))
            row['bond'] = int(round(meta.bond * 100))
            row['domestic_stock'] = round(meta.domestic_stock * 100, 2)
            row['us_stock'] = round(meta.us_stock * 100, 2)
        else:
            row['equity'] = row['domestic'] = row['duration'] = row['cash'] = None
            row['bond'] = row['domestic_stock'] = row['us_stock'] = None
        rows.append(row)
    return pd.DataFrame(rows).set_index('key')


def _metrics_for(rets: pd.DataFrame, weights: dict[str, float]) -> dict:
    nav, n = run(rets, weights, REBAL)
    return calc_metrics(nav, n)


def _grid_results_df(rets: pd.DataFrame) -> pd.DataFrame:
    return build_df({key: _metrics_for(rets, w) for key, w in ALL_SCENARIOS.items()})


# ── 콘솔 출력 ─────────────────────────────────────────────────────────────────

def _row(key, r):
    return (f"  {key:<26s}  CAGR {r['CAGR (%)']:>6.2f}%  "
            f"Sharpe {r['Sharpe']:>6.3f}  MDD {r['MDD (%)']:>7.2f}%  "
            f"Vol {r['Volatility (%)']:>5.2f}%")

def print_rankings(df: pd.DataFrame):
    gs = df[df['equity'].notna()]

    for metric, label, asc in [
        ('CAGR (%)',  'CAGR   상위 10', False),
        ('Sharpe',    'Sharpe 상위 10', False),
        ('MDD (%)',   'MDD    상위 10  (방어력 기준)', False),
    ]:
        top = gs.nsmallest(10, metric) if asc else gs.nlargest(10, metric)
        print(f'\n{"="*72}\n  {label}\n{"="*72}')
        for k, r in top.iterrows():
            print(_row(k, r))

    # 자동 추천
    filtered = gs[gs['MDD (%)'] >= MDD_CUTOFF]
    best_key = filtered['Sharpe'].idxmax()
    best     = filtered.loc[best_key]
    anchor   = df.loc['anchor']
    print(f'\n{"="*72}')
    print(f'  자동 추천: MDD ≥ {MDD_CUTOFF:.0f}%  +  Sharpe 최대')
    print(f'{"="*72}')
    print(_row(best_key, best))
    print(f'\n  [ 현재 앵커 비교 ]')
    print(_row('anchor', anchor))
    return best_key, best, anchor


# ── 시각화 ────────────────────────────────────────────────────────────────────

def _heatmap(ax, mat, title, vmin, vmax, x_labels, y_labels, value_fmt):
    im = ax.imshow(mat, cmap='RdYlGn', vmin=vmin, vmax=vmax, aspect='auto')
    ax.set_xticks(range(len(x_labels)))
    ax.set_xticklabels(x_labels, fontsize=8.5)
    ax.set_yticks(range(len(y_labels)))
    ax.set_yticklabels(y_labels, fontsize=8.5)
    ax.set_xlabel('주식 내 국내주식 비중', fontsize=8.5)
    ax.set_ylabel('채권 내 단기채 비중', fontsize=8.5)
    ax.set_title(title, fontsize=10)
    plt.colorbar(im, ax=ax, shrink=0.82, pad=0.03)
    span = vmax - vmin if vmax > vmin else 1.0
    for i in range(len(y_labels)):
        for j in range(len(x_labels)):
            if not np.isnan(mat[i, j]):
                norm = (mat[i, j] - vmin) / span
                color = 'white' if norm < 0.25 or norm > 0.75 else 'black'
                ax.text(j, i, value_fmt.format(mat[i, j]), ha='center', va='center',
                        fontsize=8.5, fontweight='bold', color=color)


def _ranking_bar(ax, top10, col, title, fmt, anchor_val, anchor_label):
    top10 = top10.iloc[::-1]
    colors = [EQ_COLORS.get(int(top10.loc[k, 'equity']), '#95a5a6')
              if pd.notna(top10.loc[k, 'equity']) else '#95a5a6'
              for k in top10.index]
    vals = top10[col].values
    y    = np.arange(len(top10))
    ax.barh(y, vals, 0.65, color=colors, edgecolor='white', linewidth=0.4)
    ax.set_yticks(y)
    ax.set_yticklabels(top10.index, fontsize=7.5)
    ax.set_title(title, fontsize=10)
    ax.grid(True, alpha=0.3, axis='x')
    ax.axvline(0, color='black', linewidth=0.7)
    # 앵커 점선
    ax.axvline(anchor_val, color='#c0392b', linewidth=1.5, linestyle='--',
               label=f'앵커 ({fmt.format(anchor_val)})')
    ax.legend(fontsize=8, loc='lower right')
    # 값 라벨
    span = max(abs(v) for v in vals) if len(vals) else 1
    for i, val in enumerate(vals):
        offset = span * 0.025
        ha = 'left' if val >= 0 else 'right'
        ax.text(val + (offset if val >= 0 else -offset),
                i, fmt.format(val), va='center', ha=ha, fontsize=7)


def plot(df: pd.DataFrame, best_key: str, best, anchor):
    RESULT_DIR.mkdir(exist_ok=True)

    gs_df    = df[df['equity'].notna()].copy()
    dom_lbl  = [f"{int(d*100)}%" for d in DOMESTIC_LEVELS]
    dur_lbl  = [f"{int(d*100)}%" for d in DURATION_LEVELS]

    fig = plt.figure(figsize=(22, 20))
    fig.suptitle(
        'Restricted Grid Search  |  Anchor-centered Robust Region 분석  |  KRW 기준',
        fontsize=14, fontweight='bold', y=0.999,
    )
    gspec = GridSpec(2, 4, figure=fig, hspace=0.52, wspace=0.42,
                     height_ratios=[2.8, 2.8])

    # ── 상단: domestic-duration robust region 히트맵 ─────────────────────────
    heatmap_cfg = [
        ('Sharpe', 'Sharpe median', '{:.3f}'),
        ('CAGR (%)', 'CAGR median (%)', '{:.2f}'),
        ('MDD (%)', 'MDD median (%)', '{:.1f}'),
    ]
    for col_i, (metric, title, value_fmt) in enumerate(heatmap_cfg):
        mat = np.full((len(DURATION_LEVELS), len(DOMESTIC_LEVELS)), np.nan)
        grouped = gs_df.groupby(['duration', 'domestic'])[metric].median()
        for ri, dur in enumerate(DURATION_LEVELS):
            for ci, dom in enumerate(DOMESTIC_LEVELS):
                key = (int(round(dur * 100)), int(round(dom * 100)))
                if key in grouped.index:
                    mat[ri, ci] = grouped.loc[key]
        ax = fig.add_subplot(gspec[0, col_i])
        _heatmap(ax, mat, title, np.nanmin(mat), np.nanmax(mat),
                 dom_lbl, dur_lbl, value_fmt)

    ax_scope = fig.add_subplot(gspec[0, 3])
    ax_scope.axis('off')
    scope_lines = [
        '[ 연구 범위 ]',
        f"Equity: {int(min(EQUITY_LEVELS)*100)}~{int(max(EQUITY_LEVELS)*100)}%",
        f"Domestic in equity: {int(min(DOMESTIC_LEVELS)*100)}~{int(max(DOMESTIC_LEVELS)*100)}%",
        f"Short bond in bonds: {int(min(DURATION_LEVELS)*100)}~{int(max(DURATION_LEVELS)*100)}%",
        f"Cash: {int(min(CASH_LEVELS)*100)}~{int(max(CASH_LEVELS)*100)}%",
        'Gold: 5% fixed',
        'Bond: minimum 35%',
        '',
        '[ 해석 원칙 ]',
        '단일 최고 Sharpe는 참고값이며,',
        '여러 equity/cash 조건에서 반복적으로',
        '높은 성과가 나타나는 영역을 우선 해석한다.',
    ]
    ax_scope.text(0.05, 0.97, '\n'.join(scope_lines),
                  transform=ax_scope.transAxes, fontsize=10,
                  verticalalignment='top',
                  bbox=dict(boxstyle='round,pad=0.7', facecolor='#f8f9fa',
                            edgecolor='#bbbbbb', linewidth=1.2),
                  fontproperties=KOREAN_FONT)

    # ── 하단 좌 3개: CAGR / Sharpe / MDD 상위 10 ──────────────────────────────
    ranking_cfg = [
        ('CAGR (%)',  'CAGR (%)   ▶ 높을수록',  False, '{:.2f}%'),
        ('Sharpe',    'Sharpe     ▶ 높을수록',   False, '{:.3f}'),
        ('MDD (%)',   'MDD (%)    ▶ 0에 가까울수록', False, '{:.1f}%'),
    ]
    for col_i, (col, title, asc, fmt) in enumerate(ranking_cfg):
        top10 = (gs_df.nsmallest(10, col) if asc else gs_df.nlargest(10, col))
        ax = fig.add_subplot(gspec[1, col_i])
        _ranking_bar(ax, top10, col, title, fmt,
                     float(df.loc['anchor', col]), fmt)

    # ── 하단 우: 추천 + 범례 텍스트 박스 ─────────────────────────────────────
    ax_rec = fig.add_subplot(gspec[1, 3])
    ax_rec.axis('off')

    rec_lines = [
        '[ 자동 추천 ]',
        f'조건: MDD ≥ {MDD_CUTOFF:.0f}%',
        '기준: Sharpe 최대 (참고용)',
        '',
        f'▶  {best_key}',
        '',
        f"  CAGR   {best['CAGR (%)']:.2f}%",
        f"  Sharpe {best['Sharpe']:.3f}",
        f"  MDD    {best['MDD (%)']:.2f}%",
        f"  Vol    {best['Volatility (%)']:.2f}%",
        '',
        '[ 현재 앵커 ]',
        f"  CAGR   {anchor['CAGR (%)']:.2f}%",
        f"  Sharpe {anchor['Sharpe']:.3f}",
        f"  MDD    {anchor['MDD (%)']:.2f}%",
        '',
        '[ 색상 범례: 주식비중 ]',
        '  30 / 35 / 40 / 45 / 50 / 55%',
    ]
    ax_rec.text(0.05, 0.97, '\n'.join(rec_lines),
                transform=ax_rec.transAxes, fontsize=9.5,
                verticalalignment='top',
                bbox=dict(boxstyle='round,pad=0.7', facecolor='#eaf2ff',
                          edgecolor='#2980b9', linewidth=1.5),
                fontproperties=KOREAN_FONT)

    # 색상 범례 패치
    from matplotlib.patches import Patch
    legend_handles = [Patch(color=c, label=f'{l}%')
                      for l, c in EQ_COLORS.items()]
    ax_rec.legend(handles=legend_handles, loc='lower left',
                  fontsize=8.5, title='주식비중', title_fontsize=8.5,
                  framealpha=0.9, prop=KOREAN_FONT)

    out = RESULT_DIR / 'grid_search_backtest.png'
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'차트 저장: {out}')


def plot_train_test_validation(summary: pd.DataFrame, train_key: str, full_key: str):
    metrics = ['CAGR (%)', 'Sharpe', 'MDD (%)', 'Volatility (%)']
    labels = {
        'train_selected_test': f'Train 선택\n{train_key}',
        'full_best_test': f'전체기간 최고\n{full_key}',
        'anchor_test': '현재 앵커',
    }
    plot_df = summary.loc[list(labels), metrics].copy()

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(
        f'Train/Test 검증  |  Train ~ {TRAIN_END}  |  Test {TEST_START} ~',
        fontsize=14, fontweight='bold',
    )
    colors = ['#1a5276', '#c0392b', '#7f8c8d']

    for ax, metric in zip(axes.ravel(), metrics):
        vals = plot_df[metric].astype(float)
        ax.bar(range(len(vals)), vals, color=colors, edgecolor='white', linewidth=0.6)
        ax.set_xticks(range(len(vals)))
        ax.set_xticklabels([labels[i] for i in plot_df.index], fontsize=9)
        ax.set_title(metric, fontsize=11)
        ax.grid(True, axis='y', alpha=0.3)
        if metric in ['CAGR (%)', 'MDD (%)', 'Volatility (%)']:
            fmt = '{:.2f}%'
        else:
            fmt = '{:.3f}'
        for i, val in enumerate(vals):
            offset = max(abs(vals).max() * 0.025, 0.02)
            va = 'bottom' if val >= 0 else 'top'
            ax.text(i, val + (offset if val >= 0 else -offset),
                    fmt.format(val), ha='center', va=va, fontsize=9)

    out = RESULT_DIR / 'train_test_validation.png'
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'Train/Test 검증 차트 저장: {out}')


def run_train_test_validation(rets: pd.DataFrame, full_df: pd.DataFrame) -> pd.DataFrame:
    train_rets = rets.loc[:TRAIN_END]
    test_rets = rets.loc[TEST_START:]
    if train_rets.empty or test_rets.empty:
        raise ValueError('Train/Test 구간 수익률 데이터가 비어 있습니다.')

    full_gs = full_df[full_df['equity'].notna()]
    full_best_key = full_gs['Sharpe'].idxmax()
    train_df = _grid_results_df(train_rets)
    train_best_key = train_df['Sharpe'].idxmax()

    rows = {
        'train_selected_train': {
            'selection': 'train_best',
            'portfolio': train_best_key,
            'period': f'{train_rets.index[0].date()} ~ {train_rets.index[-1].date()}',
            **train_df.loc[train_best_key].to_dict(),
        },
        'train_selected_test': {
            'selection': 'train_best',
            'portfolio': train_best_key,
            'period': f'{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}',
            **_metrics_for(test_rets, ALL_SCENARIOS[train_best_key]),
        },
        'full_best_full': {
            'selection': 'full_sample_best',
            'portfolio': full_best_key,
            'period': f'{rets.index[0].date()} ~ {rets.index[-1].date()}',
            **full_df.loc[full_best_key].to_dict(),
        },
        'full_best_test': {
            'selection': 'full_sample_best',
            'portfolio': full_best_key,
            'period': f'{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}',
            **_metrics_for(test_rets, ALL_SCENARIOS[full_best_key]),
        },
        'anchor_test': {
            'selection': 'anchor',
            'portfolio': 'anchor',
            'period': f'{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}',
            **_metrics_for(test_rets, ANCHOR_WEIGHTS),
        },
    }
    summary = pd.DataFrame(rows).T
    metric_cols = ['CAGR (%)', 'Sharpe', 'MDD (%)', 'Volatility (%)', '연간 리밸런싱']
    summary = summary[['selection', 'portfolio', 'period', *metric_cols]]

    out = RESULT_DIR / 'train_test_validation.csv'
    summary.to_csv(out, encoding='utf-8-sig')
    print(f'Train/Test 검증 CSV 저장: {out}')
    plot_train_test_validation(summary, train_best_key, full_best_key)

    print(f'\n{"="*72}')
    print('  Train/Test 검증')
    print(f'{"="*72}')
    print(f"Train: {train_rets.index[0].date()} ~ {train_rets.index[-1].date()}")
    print(f"Test : {test_rets.index[0].date()} ~ {test_rets.index[-1].date()}")
    print(f"Train 선택 최고 Sharpe: {train_best_key}")
    print(f"전체기간 최고 Sharpe  : {full_best_key}")
    print('\n' + summary[['portfolio', 'period', *metric_cols]].to_string())
    return summary


def run_walk_forward_validation(rets: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for year in range(2017, rets.index[-1].year + 1):
        train_rets = rets.loc[:f'{year - 1}-12-31']
        test_rets = rets.loc[f'{year}-01-01':f'{year}-12-31']
        if len(train_rets) < 36 or len(test_rets) < 6:
            continue

        train_df = _grid_results_df(train_rets)
        selected_key = train_df['Sharpe'].idxmax()
        test_metrics = _metrics_for(test_rets, ALL_SCENARIOS[selected_key])
        rows.append({
            'test_year': year,
            'train_period': f'{train_rets.index[0].date()} ~ {train_rets.index[-1].date()}',
            'test_period': f'{test_rets.index[0].date()} ~ {test_rets.index[-1].date()}',
            'selected_portfolio': selected_key,
            'train_sharpe': train_df.loc[selected_key, 'Sharpe'],
            **test_metrics,
        })

    wf = pd.DataFrame(rows)
    if wf.empty:
        print('Walk-forward 검증 생략: 충분한 연도별 test 구간이 없습니다.')
        return wf

    out = RESULT_DIR / 'walk_forward_validation.csv'
    wf.to_csv(out, index=False, encoding='utf-8-sig')
    print(f'Walk-forward 검증 CSV 저장: {out}')
    return wf


# ── 메인 ──────────────────────────────────────────────────────────────────────

def main():
    print('=' * 72)
    print(f'  Restricted Grid Search 백테스팅  |  {len(ALL_SCENARIOS)}개 조합  |  KRW 기준')
    print('=' * 72)

    prices = fetch(START_DATE, END_DATE).loc[BT_START:].dropna()
    rets   = prices.pct_change().dropna()
    print(f"백테스팅 기간: {rets.index[0].date()} ~ {rets.index[-1].date()} ({len(rets)}개월)")

    total = len(ALL_SCENARIOS) + 1 + len(REFERENCE_PORTFOLIOS)
    print(f"포트폴리오 백테스팅 중... ({total}개)", end=' ', flush=True)
    results = run_all(rets)
    print("완료")

    df = build_df(results)
    best_key, best, anchor = print_rankings(df)

    print('\n차트 생성 중...')
    plot(df, best_key, best, anchor)

    print('\nOut-of-sample 검증 중...')
    run_train_test_validation(rets, df)
    run_walk_forward_validation(rets)
    print('완료.')
    return df


if __name__ == '__main__':
    df = main()
