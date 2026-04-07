# trader-performance-analytics

→ [Русская версия / Russian version](README_RU.md)

Quant and trading analytics case study for a challenge-based prop trading platform. The repository generates realistic synthetic trader, account, and daily performance data, then analyzes which behaviors actually separate stronger traders from weaker ones.

## Business Context

For a prop trading company, trader quality matters for more than one reason:

- stronger traders are more likely to pass evaluations and reach funded accounts,
- weaker traders create more rule-breach risk and operational noise,
- payout exposure rises when strong traders perform well,
- platform economics are not identical to trader profitability.

That last point matters. A trader who requests payouts may be a strong trader, but that does not automatically mean the segment is best for the company. The business needs a more complete quality framework than raw profitability, win rate, or challenge-pass counts alone.

## Why Trader Quality Matters

The platform should not evaluate traders on a single surface metric.

- **Win rate is not enough**. A trader can win often but still have poor expectancy if average reward is too small versus losses.
- **Higher activity can be harmful**. More trades can mean more fees, more mistakes, more drawdown, and more rule breaches.
- **Consistency and drawdown control matter**. Traders who survive different market regimes and avoid large intraday damage are usually more valuable than traders with noisy, unstable performance.
- **Trader quality is multidimensional**. A practical framework needs behavior, risk control, expectancy, and regime resilience.

## Dataset

The project generates five synthetic tables in `data/`.

| Table | Rows | Description |
| --- | ---: | --- |
| `traders.csv` | 12,000 | Trader registration metadata and acquisition source |
| `accounts.csv` | 15,390 | Challenge purchases, phase outcomes, funded status, and payout requests |
| `daily_performance.csv` | 621,847 | Trader-day performance with regime, session, drawdown, and rule violations |
| `trade_level_summary.csv` | 35,674 | Trader-symbol level execution style summary |
| `behavioral_flags.csv` | 12,000 | Revenge trading, overtrading, sizing instability, inactivity, and discipline |

### Public Schema

- `traders.csv`
  - `trader_id`, `registration_date`, `country`, `prior_trading_experience`, `acquisition_channel`
- `accounts.csv`
  - `trader_id`, `account_id`, `challenge_type`, `account_size`, `purchase_date`, `phase_1_passed`, `phase_2_passed`, `funded`, `payout_requested`, `payout_amount_usd`
- `daily_performance.csv`
  - `trader_id`, `trading_date`, `number_of_trades`, `gross_pnl_usd`, `net_pnl_usd`, `daily_win_rate`, `avg_rr`, `avg_risk_per_trade_pct`, `max_intraday_drawdown_pct`, `rule_violation_flag`, `traded_session`, `market_regime`
- `trade_level_summary.csv`
  - `trader_id`, `symbol`, `avg_holding_minutes`, `avg_position_size`, `long_short_bias`, `concentration_score`
- `behavioral_flags.csv`
  - `trader_id`, `revenge_trading_proxy`, `overtrading_flag`, `inconsistent_sizing_flag`, `inactivity_flag`, `discipline_score`

## Metric Definitions

- **Win rate**: average share of trades or trading days that finish positive. Useful, but incomplete on its own.
- **Average RR (`avg_rr`)**: average reward-to-risk ratio. This helps distinguish high-win / low-expectancy traders from lower-win / better-expectancy traders.
- **Drawdown**: intraday downside experienced while trading. In this case the key measure is `max_intraday_drawdown_pct`.
- **Consistency**: a combination of positive-day share, lower return volatility, and lower regime fragility.
- **Payout rate**: share of funded traders who request a payout, or trader-level share of accounts that reach payout request.

## Methodology

### 1. Synthetic Data Design

The generator creates realistic heterogeneity using latent trader styles such as:

- disciplined swing traders,
- patient expectancy traders,
- high-win / low-RR traders,
- balanced systematic traders,
- aggressive overtraders,
- event-driven specialists.

The synthetic logic intentionally creates non-trivial relationships:

- some traders win often but still perform poorly,
- some lower-win traders perform better because RR and drawdown control are stronger,
- market regime matters,
- passing/funding depends on behavior and risk control, not only on raw PnL.

### 2. Feature Engineering

The Python analysis aggregates trader-level features such as:

- average trades per day,
- average net PnL,
- positive-day share,
- expectancy,
- average RR,
- average risk per trade,
- average and maximum drawdown,
- rule-violation rate,
- concentration and holding style,
- regime resilience.

### 3. Practical Trader Quality Framework

The repo builds an interpretable quality score from:

- expectancy,
- drawdown control,
- discipline score,
- consistency,
- violation control,
- activity balance,
- regime resilience.

This is meant to mimic how a trading analytics or risk team would create a practical rubric, not a black-box model.

### 4. Archetype Analysis

Instead of using opaque clustering, the project assigns traders to observable archetypes with simple rule-based logic:

- `disciplined_low_frequency`
- `patient_expectancy`
- `balanced_systematic`
- `high_win_low_rr`
- `event_driven_specialist`
- `aggressive_overtrader`

This keeps the analysis explainable and business-friendly.

## SQL Layer

The repository includes SQL queries in `sql/`:

- `01_performance_by_funded_status.sql`
- `02_payout_exposure_by_segment.sql`
- `03_regime_performance_comparison.sql`
- `04_behavior_flags_and_outcomes.sql`
- `05_candidate_trader_archetype_summaries.sql`
- `06_quality_tier_economics.sql`

Queries are written with clean CTEs and window function rollups, usable independently of the Python pipeline.

## Key Findings

### 1. Expectancy, Drawdown, and Discipline Matter More Than Win Rate

The funded vs non-funded comparison is clear:

- Funded traders average **1.66 RR** vs **1.19 RR** for non-funded traders
- Funded traders average **1.75%** intraday drawdown vs **3.53%** for non-funded traders
- Funded traders average **3.06 trades/day** vs **4.39 trades/day** for non-funded traders
- Funded traders average **66.5 discipline score** vs **43.2** for non-funded traders

Signal strength ranking from the analysis:

- `Expectancy (R)`: **1.09**
- `Positive day share`: **1.05**
- `Discipline score`: **1.05**
- `Average RR`: **0.95**
- `Win rate`: **0.15**

This is the core answer to the business question: win rate helps, but it is much weaker than expectancy, drawdown control, and discipline.

### 2. High Win Rate Alone Is Often Misleading

The `high_win_low_rr` archetype averages:

- **63.7% win rate**
- **0.82 average RR**
- only **19.5% funded rate**

By contrast, the `patient_expectancy` archetype averages:

- **45.5% win rate**
- **2.05 average RR**
- **51.6% funded rate**

That is exactly the type of distinction a prop firm should care about.

### 3. Higher Activity Can Be Harmful

The `aggressive_overtrader` archetype averages:

- **6.12 trades/day**
- **5.04% average intraday drawdown**
- **25.3 discipline score**
- only **6.6% funded rate**

Overtrading is not a sign of quality here. It is often a sign of weak control.

### 4. Market Regime Effects Are Real

Funded traders stay positive across all four regimes:

- **Trending**: +$173/day
- **Range**: +$163/day
- **Volatile**: +$157/day
- **Event-driven**: +$147/day

Non-funded traders are negative in every regime and especially weak in:

- **Event-driven**: -$118/day
- **Volatile**: -$113/day

This suggests regime resilience is a useful evaluation dimension, especially for risk management.

### 5. Payout Exposure Concentrates in Stronger Segments

The largest payout exposure comes from intermediate and advanced cohorts in channels like:

- `organic`
- `community`
- `direct`

That is useful for unit-economics and risk framing, but it should not be interpreted as a simple “good” or “bad” signal. Strong traders can be desirable for brand and product fit while still increasing payout liability.

### 6. Quality Tier Economics: Elite Traders Drive Most Revenue Risk but Also Most Product Value

Quality tier economics show a wide spread across the four tiers:

- `elite` traders (21.4% of the base): **61.9% funded rate**, **46.6% payout rate**, average payout **$1,075**, total payout exposure **$2.76M**
- `strong` traders (19.5%): **44.6% funded rate**, **27.5% payout rate**, average payout **$468**, total **$1.09M**
- `mixed` traders (14.8%): **26.6% funded rate**, **13.4% payout rate**, average payout **$183**, total **$325k**
- `weak` traders (44.3%): **5.8% funded rate**, **2.1% payout rate**, average payout **$21**, total **$113k**

The elite tier generates 64% of total modeled payout exposure ($2.76M of $4.29M). This is the right framing: elite traders are both the platform's best product argument and its largest financial liability. Weak traders generate almost no payout exposure but also generate very little genuine product value.

## Practical Trader Quality Framework

The case uses a five-part practical rubric:

1. **Expectancy**
   - Prefer traders with a healthy balance of win rate and RR, not just a high win rate.
2. **Drawdown Control**
   - Lower intraday drawdown and fewer large downside excursions matter.
3. **Consistency**
   - Higher positive-day share and lower volatility in daily outcomes matter.
4. **Discipline**
   - Fewer violations, less revenge trading, and more stable sizing matter.
5. **Regime Resilience**
   - Strong traders should not collapse outside one favorable regime.

The resulting quality tiers in the seeded run:

- `elite`: **21.4%**
- `strong`: **19.5%**
- `mixed`: **14.8%**
- `weak`: **44.3%**

## Recommendations

### Risk

- Use expectancy, drawdown control, and discipline together when ranking trader quality.
- Flag overtrading and unstable sizing earlier; these are strong indicators of weak funded conversion.
- Treat event-driven performance separately in risk monitoring because weaker traders deteriorate sharply there.

### Product

- Avoid product messaging that rewards high trade frequency as if it were skill.
- Build trader education around RR, drawdown control, and process discipline rather than win rate alone.
- Consider more regime-aware analytics in the trader dashboard so users can understand where their edge is fragile.

### Trader Evaluation

- Review traders by a multidimensional score, not raw PnL or win rate.
- Distinguish `patient_expectancy` traders from `high_win_low_rr` traders even if the latter look better on headline win rate.
- Use quality score plus archetype together: score ranks the trader, archetype explains the failure mode or edge profile.

## Visual Outputs

Saved into `outputs/`:

- `funded_vs_non_funded_behavior_comparison.png`
- `win_rate_vs_avg_rr_chart.png`
- `drawdown_vs_success_outcome.png`
- `regime_based_performance_chart.png`
- `trader_archetype_chart.png`
- `quality_score_distribution.png`
- `quality_tier_economics.png`
- `summary.md`

![Funded vs non-funded behavior comparison](outputs/funded_vs_non_funded_behavior_comparison.png)

![Win rate vs average RR](outputs/win_rate_vs_avg_rr_chart.png)

![Trader archetypes and outcomes](outputs/trader_archetype_chart.png)

## Limitations

- The dataset is synthetic, even though the patterns are designed to feel realistic.
- The quality score is interpretable by design; it is not optimized as a predictive model.
- Payout exposure is only a partial proxy for business impact.
- Real production systems would also use richer trade-level telemetry, account rule engines, and longer-term trader survival data.

## How To Run

Use Python 3.11.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.pipeline
```

This will:

- generate the synthetic CSV tables in `data/`,
- build a DuckDB warehouse,
- run the SQL analysis scripts,
- compute trader features, quality scores, archetypes, and summaries,
- save charts and outputs into `outputs/`.

To inspect the notebook walkthrough:

```bash
jupyter notebook notebooks/trader_performance_walkthrough.ipynb
```

## Repository Structure

```text
trader-performance-analytics/
├── README.md
├── README_RU.md
├── requirements.txt
├── .gitignore
├── data/
├── notebooks/
├── outputs/
├── sql/
└── src/
    ├── config.py
    ├── data_generation.py
    ├── sql_runner.py
    ├── analysis.py
    └── pipeline.py
```
