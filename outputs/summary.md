# Executive Summary

- This case treats trader quality as a **multidimensional concept** rather than a single profitability metric.
- The synthetic dataset covers **12,000 traders**, with an overall **funded rate of 28.4%** and **payout rate of 18.2%** at the trader level.
- Total modeled payout exposure is **$4,295,479**. That is useful for risk framing, but payout exposure is not equivalent to platform profitability.
- The strongest differentiating observable metric between funded and non-funded traders is **Expectancy (R)** with a standardized effect of **1.09**.
- **Win rate is directionally helpful but not dominant**. Its funded vs non-funded effect size is **0.15**, below expectancy (**1.09**) and drawdown control (**0.99** in absolute terms).
- Discipline also matters materially. The discipline-score signal is **1.05**, which is stronger than many surface-level activity metrics.
- Funded traders perform best in **trending** conditions, while non-funded traders struggle most in **event-driven** conditions.
- The highest-quality observable archetype is **disciplined_low_frequency**, with funded rate **62.6%** and payout rate **46.5%**.
- The weakest observable archetype is **aggressive_overtrader**, where average drawdown is **5.04%** and funded rate is only **6.6%**.
- Only **21.4%** of traders land in the `elite` quality tier, which is consistent with a platform where a minority of traders combine expectancy, discipline, and drawdown control at a high level.

## Practical Takeaways

- High activity can be harmful. Overtrading and unstable sizing degrade outcomes even when raw win rate looks acceptable.
- Lower win-rate traders can still be higher quality if they maintain better RR, tighter drawdown control, and better consistency across regimes.
- Regime resilience matters for evaluation. Traders who only work in one favorable environment are less reliable than traders who hold up across trend, range, and volatile conditions.
- A useful trader quality framework should combine expectancy, drawdown control, discipline, consistency, and violation behavior rather than rewarding raw PnL or win rate alone.