WITH funded_lookup AS (
    SELECT
        trader_id,
        MAX(funded) AS funded_any
    FROM accounts
    GROUP BY 1
),
joined AS (
    SELECT
        d.market_regime,
        CASE WHEN COALESCE(f.funded_any, 0) = 1 THEN 'funded' ELSE 'not_funded' END AS funded_status,
        d.net_pnl_usd,
        d.daily_win_rate,
        d.avg_rr,
        d.avg_risk_per_trade_pct,
        d.max_intraday_drawdown_pct,
        d.rule_violation_flag
    FROM daily_performance AS d
    LEFT JOIN funded_lookup AS f
        ON d.trader_id = f.trader_id
)
SELECT
    market_regime,
    funded_status,
    COUNT(*) AS trader_days,
    ROUND(AVG(net_pnl_usd), 2) AS avg_net_pnl_usd,
    ROUND(AVG(daily_win_rate), 4) AS avg_win_rate,
    ROUND(AVG(avg_rr), 4) AS avg_rr,
    ROUND(AVG(avg_risk_per_trade_pct), 4) AS avg_risk_per_trade_pct,
    ROUND(AVG(max_intraday_drawdown_pct), 4) AS avg_drawdown_pct,
    ROUND(AVG(rule_violation_flag), 4) AS rule_violation_rate
FROM joined
GROUP BY 1, 2
ORDER BY
    CASE market_regime
        WHEN 'trending' THEN 1
        WHEN 'range' THEN 2
        WHEN 'volatile' THEN 3
        ELSE 4
    END,
    funded_status;
