WITH account_rollup AS (
    SELECT
        trader_id,
        MAX(funded) AS funded_any,
        MAX(payout_requested) AS payout_any,
        SUM(payout_amount_usd) AS total_payout_usd
    FROM accounts
    GROUP BY 1
),
daily_rollup AS (
    SELECT
        trader_id,
        AVG(number_of_trades) AS avg_trades_per_day,
        AVG(daily_win_rate) AS avg_win_rate,
        AVG(avg_rr) AS avg_rr,
        AVG(max_intraday_drawdown_pct) AS avg_drawdown_pct
    FROM daily_performance
    GROUP BY 1
),
base AS (
    SELECT
        d.trader_id,
        d.avg_trades_per_day,
        d.avg_win_rate,
        d.avg_rr,
        d.avg_drawdown_pct,
        b.overtrading_flag,
        b.discipline_score,
        COALESCE(a.funded_any, 0) AS funded_any,
        COALESCE(a.payout_any, 0) AS payout_any,
        COALESCE(a.total_payout_usd, 0) AS total_payout_usd
    FROM daily_rollup AS d
    LEFT JOIN behavioral_flags AS b
        ON d.trader_id = b.trader_id
    LEFT JOIN account_rollup AS a
        ON d.trader_id = a.trader_id
),
classified AS (
    SELECT
        *,
        CASE
            WHEN overtrading_flag = 1 AND avg_trades_per_day >= 5.2 AND avg_drawdown_pct >= 3.0 THEN 'aggressive_overtrader'
            WHEN avg_win_rate >= 0.58 AND avg_rr < 1.05 THEN 'high_win_low_rr'
            WHEN avg_rr >= 1.55 AND avg_win_rate < 0.52 AND avg_drawdown_pct <= 2.6 THEN 'patient_expectancy'
            WHEN avg_trades_per_day <= 2.4 AND discipline_score >= 72 THEN 'disciplined_low_frequency'
            ELSE 'balanced_systematic'
        END AS trader_archetype
    FROM base
)
SELECT
    trader_archetype,
    COUNT(*) AS traders,
    ROUND(AVG(avg_trades_per_day), 2) AS avg_trades_per_day,
    ROUND(AVG(avg_win_rate), 4) AS avg_win_rate,
    ROUND(AVG(avg_rr), 4) AS avg_rr,
    ROUND(AVG(avg_drawdown_pct), 4) AS avg_drawdown_pct,
    ROUND(AVG(discipline_score), 2) AS avg_discipline_score,
    ROUND(AVG(funded_any), 4) AS funded_rate,
    ROUND(AVG(payout_any), 4) AS payout_rate,
    ROUND(SUM(total_payout_usd), 2) AS total_payout_usd
FROM classified
GROUP BY 1
ORDER BY funded_rate DESC, payout_rate DESC, traders DESC;
