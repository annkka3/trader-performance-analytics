WITH account_rollup AS (
    SELECT
        trader_id,
        COUNT(*) AS account_count,
        MAX(funded) AS funded_any,
        MAX(payout_requested) AS payout_any,
        SUM(payout_amount_usd) AS total_payout_usd
    FROM accounts
    GROUP BY 1
),
joined AS (
    SELECT
        b.revenge_trading_proxy,
        b.overtrading_flag,
        b.inconsistent_sizing_flag,
        b.inactivity_flag,
        b.discipline_score,
        COALESCE(a.account_count, 0) AS account_count,
        COALESCE(a.funded_any, 0) AS funded_any,
        COALESCE(a.payout_any, 0) AS payout_any,
        COALESCE(a.total_payout_usd, 0) AS total_payout_usd
    FROM behavioral_flags AS b
    LEFT JOIN account_rollup AS a
        ON b.trader_id = a.trader_id
)
SELECT
    revenge_trading_proxy,
    overtrading_flag,
    inconsistent_sizing_flag,
    inactivity_flag,
    COUNT(*) AS traders,
    ROUND(AVG(discipline_score), 2) AS avg_discipline_score,
    ROUND(AVG(account_count), 2) AS avg_account_count,
    ROUND(AVG(funded_any), 4) AS funded_rate,
    ROUND(AVG(payout_any), 4) AS payout_rate,
    ROUND(AVG(total_payout_usd), 2) AS avg_total_payout_usd
FROM joined
GROUP BY 1, 2, 3, 4
ORDER BY funded_rate DESC, payout_rate DESC, traders DESC;
