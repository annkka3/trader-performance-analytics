-- Quality tier economics: funded rate, payout rate, and payout exposure by tier.
-- Used to frame the business trade-off between trader quality and payout liability.
-- Elite traders generate the most payout exposure but also represent the strongest
-- product signal. Weak traders generate almost no payout activity.

WITH trader_accounts AS (
    SELECT
        t.trader_id,
        t.prior_trading_experience,
        t.acquisition_channel,
        COUNT(a.account_id)                                          AS account_count,
        SUM(a.funded)                                                AS funded_count,
        SUM(a.payout_requested)                                      AS payout_count,
        COALESCE(SUM(a.payout_amount_usd), 0)                        AS total_payout_usd,
        MAX(CASE WHEN a.funded = 1 THEN 1 ELSE 0 END)                AS funded_any,
        MAX(CASE WHEN a.payout_requested = 1 THEN 1 ELSE 0 END)      AS payout_any
    FROM traders AS t
    LEFT JOIN accounts AS a ON t.trader_id = a.trader_id
    GROUP BY 1, 2, 3
),
daily_stats AS (
    SELECT
        trader_id,
        AVG(avg_rr)                        AS avg_rr,
        AVG(daily_win_rate)                AS avg_win_rate,
        AVG(max_intraday_drawdown_pct)     AS avg_drawdown_pct,
        AVG(rule_violation_flag)           AS rule_violation_rate,
        AVG(CASE WHEN net_pnl_usd > 0 THEN 1.0 ELSE 0.0 END) AS positive_day_share
    FROM daily_performance
    GROUP BY 1
),
with_expectancy AS (
    SELECT
        ta.*,
        ds.avg_rr,
        ds.avg_win_rate,
        ds.avg_drawdown_pct,
        ds.rule_violation_rate,
        ds.positive_day_share,
        -- Simplified quality tier proxy based on expectancy and drawdown
        CASE
            WHEN ds.avg_win_rate * ds.avg_rr - (1.0 - ds.avg_win_rate) >= 0.5
                 AND ds.avg_drawdown_pct <= 2.5
                 AND ds.rule_violation_rate <= 0.05
            THEN 'elite'
            WHEN ds.avg_win_rate * ds.avg_rr - (1.0 - ds.avg_win_rate) >= 0.15
                 AND ds.avg_drawdown_pct <= 3.5
            THEN 'strong'
            WHEN ds.avg_win_rate * ds.avg_rr - (1.0 - ds.avg_win_rate) >= -0.1
            THEN 'mixed'
            ELSE 'weak'
        END AS quality_tier_sql
    FROM trader_accounts AS ta
    LEFT JOIN daily_stats AS ds ON ta.trader_id = ds.trader_id
)
SELECT
    quality_tier_sql                                              AS quality_tier,
    COUNT(*)                                                      AS trader_count,
    ROUND(AVG(funded_any), 4)                                     AS funded_rate,
    ROUND(AVG(payout_any), 4)                                     AS payout_rate,
    ROUND(AVG(CASE WHEN payout_any = 1 THEN total_payout_usd END), 2) AS avg_payout_usd,
    ROUND(SUM(total_payout_usd), 2)                               AS total_payout_exposure_usd,
    ROUND(AVG(avg_rr), 3)                                         AS avg_rr,
    ROUND(AVG(avg_win_rate), 3)                                   AS avg_win_rate,
    ROUND(AVG(avg_drawdown_pct), 3)                               AS avg_drawdown_pct,
    ROUND(AVG(rule_violation_rate), 4)                            AS avg_violation_rate
FROM with_expectancy
GROUP BY 1
ORDER BY
    CASE quality_tier_sql
        WHEN 'elite'  THEN 1
        WHEN 'strong' THEN 2
        WHEN 'mixed'  THEN 3
        WHEN 'weak'   THEN 4
    END;
