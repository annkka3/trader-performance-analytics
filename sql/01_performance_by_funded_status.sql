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
        COUNT(*) AS trading_days,
        AVG(number_of_trades) AS avg_trades_per_day,
        AVG(net_pnl_usd) AS avg_net_pnl_usd,
        AVG(daily_win_rate) AS avg_win_rate,
        AVG(avg_rr) AS avg_rr,
        AVG(avg_risk_per_trade_pct) AS avg_risk_per_trade_pct,
        AVG(max_intraday_drawdown_pct) AS avg_drawdown_pct,
        AVG(rule_violation_flag) AS rule_violation_rate,
        AVG(CASE WHEN net_pnl_usd > 0 THEN 1.0 ELSE 0.0 END) AS positive_day_share
    FROM daily_performance
    GROUP BY 1
),
joined AS (
    SELECT
        d.*,
        COALESCE(a.funded_any, 0) AS funded_any,
        COALESCE(a.payout_any, 0) AS payout_any,
        COALESCE(a.total_payout_usd, 0) AS total_payout_usd
    FROM daily_rollup AS d
    LEFT JOIN account_rollup AS a
        ON d.trader_id = a.trader_id
)
SELECT
    CASE WHEN funded_any = 1 THEN 'funded' ELSE 'not_funded' END AS funded_status,
    COUNT(*) AS traders,
    ROUND(AVG(trading_days), 2) AS avg_trading_days,
    ROUND(AVG(avg_trades_per_day), 2) AS avg_trades_per_day,
    ROUND(AVG(avg_net_pnl_usd), 2) AS avg_net_pnl_usd,
    ROUND(AVG(avg_win_rate), 4) AS avg_win_rate,
    ROUND(AVG(avg_rr), 4) AS avg_rr,
    ROUND(AVG(avg_risk_per_trade_pct), 4) AS avg_risk_per_trade_pct,
    ROUND(AVG(avg_drawdown_pct), 4) AS avg_drawdown_pct,
    ROUND(AVG(rule_violation_rate), 4) AS rule_violation_rate,
    ROUND(AVG(positive_day_share), 4) AS positive_day_share,
    ROUND(AVG(total_payout_usd), 2) AS avg_total_payout_usd
FROM joined
GROUP BY 1
ORDER BY funded_status;
