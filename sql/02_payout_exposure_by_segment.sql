WITH account_rollup AS (
    SELECT
        trader_id,
        COUNT(*) AS account_count,
        SUM(funded) AS funded_accounts,
        SUM(payout_requested) AS payout_accounts,
        SUM(payout_amount_usd) AS total_payout_usd
    FROM accounts
    GROUP BY 1
),
joined AS (
    SELECT
        t.trader_id,
        t.country,
        t.prior_trading_experience,
        t.acquisition_channel,
        COALESCE(a.account_count, 0) AS account_count,
        COALESCE(a.funded_accounts, 0) AS funded_accounts,
        COALESCE(a.payout_accounts, 0) AS payout_accounts,
        COALESCE(a.total_payout_usd, 0) AS total_payout_usd
    FROM traders AS t
    LEFT JOIN account_rollup AS a
        ON t.trader_id = a.trader_id
)
SELECT
    acquisition_channel,
    prior_trading_experience,
    COUNT(*) AS traders,
    SUM(account_count) AS accounts,
    SUM(funded_accounts) AS funded_accounts,
    SUM(payout_accounts) AS payout_accounts,
    ROUND(SUM(total_payout_usd), 2) AS total_payout_usd,
    ROUND(AVG(total_payout_usd), 2) AS avg_payout_usd_per_trader,
    ROUND(SUM(payout_accounts) * 1.0 / NULLIF(SUM(funded_accounts), 0), 4) AS payout_rate_given_funded
FROM joined
GROUP BY 1, 2
HAVING COUNT(*) >= 150
ORDER BY total_payout_usd DESC, payout_rate_given_funded DESC;
