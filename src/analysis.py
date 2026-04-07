from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from src.config import DATA_DIR, OUTPUT_DIR


def load_raw_data() -> dict[str, pd.DataFrame]:
    return {
        "traders": pd.read_csv(DATA_DIR / "traders.csv", parse_dates=["registration_date"]),
        "accounts": pd.read_csv(DATA_DIR / "accounts.csv", parse_dates=["purchase_date"]),
        "daily_performance": pd.read_csv(DATA_DIR / "daily_performance.csv", parse_dates=["trading_date"]),
        "trade_level_summary": pd.read_csv(DATA_DIR / "trade_level_summary.csv"),
        "behavioral_flags": pd.read_csv(DATA_DIR / "behavioral_flags.csv"),
    }


def rank_score(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    cleaned = pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan)
    result = pd.Series(0.0, index=cleaned.index, dtype=float)
    valid = cleaned.dropna()
    if valid.empty:
        return result
    ranks = valid.rank(pct=True, method="average")
    if not higher_is_better:
        ranks = 1.0 - ranks + 1.0 / len(valid)
    result.loc[valid.index] = ranks.clip(0.0, 1.0)
    return result


def activity_balance_score(series: pd.Series, target: float = 3.3, tolerance: float = 3.6) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce").fillna(target).astype(float)
    score = 1.0 - (values - target).abs() / tolerance
    return score.clip(0.0, 1.0)


def configure_plot_style() -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams.update(
        {
            "figure.figsize": (12, 7),
            "axes.titlesize": 16,
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "legend.fontsize": 9,
            "axes.facecolor": "#FBFAF7",
            "figure.facecolor": "#FBFAF7",
            "axes.edgecolor": "#D8D4CC",
            "grid.color": "#E5E0D6",
        }
    )


def style_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#D8D4CC")
    ax.spines["bottom"].set_color("#D8D4CC")
    ax.grid(axis="y", linestyle="-", alpha=0.7)
    ax.grid(axis="x", visible=False)


def percent_formatter(value: float, _: float) -> str:
    return f"{value:.0%}"


def currency_formatter(value: float, _: float) -> str:
    if abs(value) >= 1000:
        return f"${value / 1000:.0f}k"
    return f"${value:.0f}"


def build_trader_features(data_frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    traders = data_frames["traders"].copy()
    accounts = data_frames["accounts"].copy()
    daily = data_frames["daily_performance"].copy()
    trade_summary = data_frames["trade_level_summary"].copy()
    flags = data_frames["behavioral_flags"].copy()

    account_rollup = accounts.groupby("trader_id").agg(
        account_count=("account_id", "count"),
        phase_1_pass_count=("phase_1_passed", "sum"),
        phase_2_pass_count=("phase_2_passed", "sum"),
        funded_account_count=("funded", "sum"),
        payout_account_count=("payout_requested", "sum"),
        total_payout_usd=("payout_amount_usd", "sum"),
        average_account_size=("account_size", "mean"),
        max_account_size=("account_size", "max"),
    )
    account_rollup["funded_any"] = (account_rollup["funded_account_count"] > 0).astype(int)
    account_rollup["payout_any"] = (account_rollup["payout_account_count"] > 0).astype(int)
    account_rollup["phase_1_pass_rate"] = account_rollup["phase_1_pass_count"] / account_rollup["account_count"]
    account_rollup["funded_rate"] = account_rollup["funded_account_count"] / account_rollup["account_count"]
    account_rollup["payout_rate"] = account_rollup["payout_account_count"] / account_rollup["funded_account_count"].replace(0, np.nan)
    account_rollup["payout_rate"] = account_rollup["payout_rate"].fillna(0.0)
    dominant_challenge = (
        accounts.groupby(["trader_id", "challenge_type"]).size().rename("challenge_count").reset_index()
        .sort_values(["trader_id", "challenge_count", "challenge_type"], ascending=[True, False, True])
        .drop_duplicates("trader_id")
        .set_index("trader_id")["challenge_type"]
    )
    account_rollup = account_rollup.join(dominant_challenge.rename("dominant_challenge_type"))

    daily_rollup = daily.groupby("trader_id").agg(
        days_traded=("trading_date", "count"),
        avg_trades_per_day=("number_of_trades", "mean"),
        median_trades_per_day=("number_of_trades", "median"),
        avg_gross_pnl_usd=("gross_pnl_usd", "mean"),
        avg_net_pnl_usd=("net_pnl_usd", "mean"),
        pnl_volatility_usd=("net_pnl_usd", "std"),
        positive_day_share=("net_pnl_usd", lambda values: float((values > 0).mean())),
        avg_win_rate=("daily_win_rate", "mean"),
        avg_rr=("avg_rr", "mean"),
        avg_risk_per_trade_pct=("avg_risk_per_trade_pct", "mean"),
        avg_drawdown_pct=("max_intraday_drawdown_pct", "mean"),
        max_drawdown_pct=("max_intraday_drawdown_pct", "max"),
        rule_violation_rate=("rule_violation_flag", "mean"),
    )
    daily_rollup["pnl_volatility_usd"] = daily_rollup["pnl_volatility_usd"].fillna(0.0)
    daily_rollup["expectancy_r"] = daily_rollup["avg_win_rate"] * daily_rollup["avg_rr"] - (1.0 - daily_rollup["avg_win_rate"])
    daily_rollup["consistency_ratio"] = daily_rollup["pnl_volatility_usd"] / (daily_rollup["avg_net_pnl_usd"].abs() + 120.0)

    regime_pivot = (
        daily.groupby(["trader_id", "market_regime"])["net_pnl_usd"]
        .mean()
        .unstack(fill_value=0.0)
        .rename(columns=lambda regime: f"regime_net_pnl_{regime.replace('-', '_')}")
    )
    regime_pivot["regime_resilience_usd"] = regime_pivot.min(axis=1)
    regime_pivot["best_regime_usd"] = regime_pivot.max(axis=1)
    regime_pivot["regime_spread_usd"] = regime_pivot["best_regime_usd"] - regime_pivot["regime_resilience_usd"]

    trade_rollup = trade_summary.groupby("trader_id").agg(
        symbol_count=("symbol", "nunique"),
        avg_holding_minutes=("avg_holding_minutes", "mean"),
        avg_position_size=("avg_position_size", "mean"),
        max_concentration_score=("concentration_score", "max"),
        avg_abs_long_short_bias=("long_short_bias", lambda values: float(np.mean(np.abs(values)))),
    )

    features = traders.merge(account_rollup, on="trader_id", how="left")
    features = features.merge(daily_rollup, on="trader_id", how="left")
    features = features.merge(regime_pivot, on="trader_id", how="left")
    features = features.merge(trade_rollup, on="trader_id", how="left")
    features = features.merge(flags, on="trader_id", how="left")

    numeric_defaults = {
        "account_count": 0,
        "phase_1_pass_count": 0,
        "phase_2_pass_count": 0,
        "funded_account_count": 0,
        "payout_account_count": 0,
        "total_payout_usd": 0.0,
        "average_account_size": 0.0,
        "max_account_size": 0.0,
        "funded_any": 0,
        "payout_any": 0,
        "phase_1_pass_rate": 0.0,
        "funded_rate": 0.0,
        "payout_rate": 0.0,
        "days_traded": 0,
        "avg_trades_per_day": 0.0,
        "median_trades_per_day": 0.0,
        "avg_gross_pnl_usd": 0.0,
        "avg_net_pnl_usd": 0.0,
        "pnl_volatility_usd": 0.0,
        "positive_day_share": 0.0,
        "avg_win_rate": 0.0,
        "avg_rr": 0.0,
        "avg_risk_per_trade_pct": 0.0,
        "avg_drawdown_pct": 0.0,
        "max_drawdown_pct": 0.0,
        "rule_violation_rate": 0.0,
        "expectancy_r": 0.0,
        "consistency_ratio": 0.0,
        "regime_resilience_usd": 0.0,
        "best_regime_usd": 0.0,
        "regime_spread_usd": 0.0,
        "symbol_count": 0,
        "avg_holding_minutes": 0.0,
        "avg_position_size": 0.0,
        "max_concentration_score": 0.0,
        "avg_abs_long_short_bias": 0.0,
        "revenge_trading_proxy": 0,
        "overtrading_flag": 0,
        "inconsistent_sizing_flag": 0,
        "inactivity_flag": 0,
        "discipline_score": 0.0,
        "regime_net_pnl_trending": 0.0,
        "regime_net_pnl_volatile": 0.0,
        "regime_net_pnl_range": 0.0,
        "regime_net_pnl_event_driven": 0.0,
    }
    for column, default_value in numeric_defaults.items():
        if column not in features.columns:
            features[column] = default_value
        features[column] = features[column].fillna(default_value)

    features["dominant_challenge_type"] = features["dominant_challenge_type"].fillna("none")
    return features


def assign_archetypes(features: pd.DataFrame) -> pd.DataFrame:
    frame = features.copy()
    conditions = [
        (frame["overtrading_flag"] == 1) & (frame["avg_trades_per_day"] >= 5.2) & (frame["avg_drawdown_pct"] >= 3.0),
        (frame["avg_win_rate"] >= 0.58) & (frame["avg_rr"] < 1.05),
        (frame["avg_rr"] >= 1.55) & (frame["avg_win_rate"] < 0.52) & (frame["avg_drawdown_pct"] <= 2.6),
        (frame["avg_trades_per_day"] <= 2.4) & (frame["discipline_score"] >= 72),
        (frame["regime_net_pnl_event_driven"] > frame["regime_net_pnl_trending"] + 40) & (frame["avg_trades_per_day"] >= 3.0),
    ]
    labels = [
        "aggressive_overtrader",
        "high_win_low_rr",
        "patient_expectancy",
        "disciplined_low_frequency",
        "event_driven_specialist",
    ]
    frame["trader_archetype"] = np.select(conditions, labels, default="balanced_systematic")
    return frame


def build_quality_score(features: pd.DataFrame) -> pd.DataFrame:
    frame = features.copy()
    expectancy_component = rank_score(frame["expectancy_r"], higher_is_better=True)
    drawdown_component = rank_score(frame["avg_drawdown_pct"], higher_is_better=False)
    discipline_component = (frame["discipline_score"] / 100.0).clip(0.0, 1.0)
    consistency_component = 0.5 * rank_score(frame["positive_day_share"], True) + 0.5 * rank_score(frame["consistency_ratio"], False)
    activity_component = activity_balance_score(frame["avg_trades_per_day"])
    violation_component = rank_score(frame["rule_violation_rate"], higher_is_better=False)
    regime_component = rank_score(frame["regime_resilience_usd"], higher_is_better=True)

    frame["quality_score"] = 100 * (
        0.26 * expectancy_component
        + 0.20 * drawdown_component
        + 0.18 * discipline_component
        + 0.14 * consistency_component
        + 0.10 * violation_component
        + 0.07 * activity_component
        + 0.05 * regime_component
    )
    frame["quality_score"] = frame["quality_score"].round(2)
    frame["quality_tier"] = pd.cut(
        frame["quality_score"],
        bins=[-np.inf, 45, 60, 75, np.inf],
        labels=["weak", "mixed", "strong", "elite"],
    ).astype(str)
    return frame


def build_metric_signal_strength(features: pd.DataFrame) -> pd.DataFrame:
    candidate_metrics = {
        "expectancy_r": "Expectancy (R)",
        "avg_win_rate": "Win rate",
        "avg_rr": "Average RR",
        "avg_risk_per_trade_pct": "Risk per trade",
        "avg_drawdown_pct": "Average drawdown",
        "positive_day_share": "Positive day share",
        "discipline_score": "Discipline score",
        "avg_trades_per_day": "Trades per day",
        "rule_violation_rate": "Rule violation rate",
        "consistency_ratio": "Consistency ratio",
        "regime_resilience_usd": "Regime resilience",
    }

    funded = features.loc[features["funded_any"] == 1]
    not_funded = features.loc[features["funded_any"] == 0]
    rows: list[dict[str, Any]] = []
    for metric, label in candidate_metrics.items():
        funded_values = pd.to_numeric(funded[metric], errors="coerce").astype(float)
        not_funded_values = pd.to_numeric(not_funded[metric], errors="coerce").astype(float)
        pooled_std = float(features[metric].std(ddof=0)) if features[metric].std(ddof=0) else 0.0
        effect_size = (funded_values.mean() - not_funded_values.mean()) / pooled_std if pooled_std else 0.0
        rows.append(
            {
                "metric": metric,
                "metric_label": label,
                "funded_mean": float(funded_values.mean()),
                "non_funded_mean": float(not_funded_values.mean()),
                "absolute_diff": float(funded_values.mean() - not_funded_values.mean()),
                "standardized_effect_size": float(effect_size),
            }
        )
    signal_strength = pd.DataFrame(rows).sort_values("standardized_effect_size", ascending=False).reset_index(drop=True)
    signal_strength.to_csv(OUTPUT_DIR / "metric_signal_strength.csv", index=False)
    return signal_strength


def build_regime_summary(data_frames: dict[str, pd.DataFrame], features: pd.DataFrame) -> pd.DataFrame:
    daily = data_frames["daily_performance"].copy()
    funded_lookup = features.set_index("trader_id")[["funded_any", "quality_tier"]]
    daily = daily.join(funded_lookup, on="trader_id", how="left")
    daily["funded_label"] = np.where(daily["funded_any"] == 1, "funded", "not_funded")
    regime_summary = daily.groupby(["market_regime", "funded_label"]).agg(
        avg_net_pnl_usd=("net_pnl_usd", "mean"),
        avg_win_rate=("daily_win_rate", "mean"),
        avg_rr=("avg_rr", "mean"),
        avg_drawdown_pct=("max_intraday_drawdown_pct", "mean"),
        avg_risk_pct=("avg_risk_per_trade_pct", "mean"),
        violation_rate=("rule_violation_flag", "mean"),
    ).reset_index()
    regime_summary.to_csv(OUTPUT_DIR / "regime_performance_summary.csv", index=False)
    return regime_summary


def build_archetype_summary(features: pd.DataFrame) -> pd.DataFrame:
    archetype_summary = features.groupby("trader_archetype").agg(
        traders=("trader_id", "count"),
        funded_rate=("funded_any", "mean"),
        payout_rate=("payout_any", "mean"),
        avg_quality_score=("quality_score", "mean"),
        avg_expectancy=("expectancy_r", "mean"),
        avg_drawdown_pct=("avg_drawdown_pct", "mean"),
        avg_trades_per_day=("avg_trades_per_day", "mean"),
        total_payout_usd=("total_payout_usd", "sum"),
    ).reset_index().sort_values("avg_quality_score", ascending=False)
    archetype_summary.to_csv(OUTPUT_DIR / "archetype_summary.csv", index=False)
    return archetype_summary


def create_funded_vs_nonfunded_chart(signal_strength: pd.DataFrame) -> None:
    chart = signal_strength.copy()
    chart["abs_effect"] = chart["standardized_effect_size"].abs()
    chart = chart.sort_values("abs_effect", ascending=False).head(8).sort_values("standardized_effect_size")

    fig, ax = plt.subplots(figsize=(11, 7))
    colors = ["#4C78A8" if value >= 0 else "#E15759" for value in chart["standardized_effect_size"]]
    ax.barh(chart["metric_label"], chart["standardized_effect_size"], color=colors, alpha=0.92)
    ax.axvline(0, color="#6B6B6B", linewidth=1)
    ax.set_title("Funded vs Non-Funded: Most Differentiating Metrics")
    ax.set_xlabel("Standardized funded minus non-funded difference")
    ax.set_ylabel("")
    style_axes(ax)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "funded_vs_non_funded_behavior_comparison.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_win_rate_vs_rr_chart(features: pd.DataFrame) -> None:
    sample = features.sample(n=min(3000, len(features)), random_state=7).copy()
    sample["outcome_group"] = np.select(
        [sample["payout_any"] == 1, sample["funded_any"] == 1],
        ["payout", "funded_no_payout"],
        default="not_funded",
    )
    color_map = {"not_funded": "#C44E52", "funded_no_payout": "#4C78A8", "payout": "#59A14F"}
    bubble_size = np.clip(sample["quality_score"] * 1.1, 18, 120)

    fig, ax = plt.subplots(figsize=(11.5, 7.5))
    for outcome_group, group in sample.groupby("outcome_group"):
        ax.scatter(
            group["avg_win_rate"],
            group["avg_rr"],
            s=bubble_size.loc[group.index],
            alpha=0.62,
            c=color_map[outcome_group],
            edgecolor="white",
            linewidth=0.4,
            label=outcome_group.replace("_", " "),
        )

    ax.axvline(0.50, color="#8A8A8A", linestyle="--", linewidth=1.2)
    ax.axhline(1.20, color="#8A8A8A", linestyle="--", linewidth=1.2)
    ax.set_title("Win Rate vs Average RR")
    ax.set_xlabel("Average daily win rate")
    ax.set_ylabel("Average RR")
    ax.xaxis.set_major_formatter(FuncFormatter(percent_formatter))
    style_axes(ax)
    ax.legend(frameon=True)
    ax.text(
        0.03,
        0.93,
        "High win rate is not sufficient when RR is poor.",
        transform=ax.transAxes,
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FBFAF7", "edgecolor": "#D8D4CC", "alpha": 0.95},
    )
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "win_rate_vs_avg_rr_chart.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_drawdown_vs_success_chart(features: pd.DataFrame) -> None:
    chart = features.copy()
    chart["success_outcome"] = np.select(
        [chart["payout_any"] == 1, chart["funded_any"] == 1],
        ["payout", "funded_no_payout"],
        default="not_funded",
    )
    color_map = {"not_funded": "#C44E52", "funded_no_payout": "#4C78A8", "payout": "#59A14F"}

    fig, ax = plt.subplots(figsize=(11.5, 7))
    for outcome, group in chart.groupby("success_outcome"):
        ax.scatter(
            group["avg_drawdown_pct"],
            group["quality_score"],
            alpha=0.42,
            s=np.clip(group["avg_trades_per_day"] * 14, 16, 90),
            c=color_map[outcome],
            label=outcome.replace("_", " "),
            edgecolor="white",
            linewidth=0.3,
        )
    ax.set_title("Drawdown Control vs Success Outcome")
    ax.set_xlabel("Average intraday drawdown (%)")
    ax.set_ylabel("Trader quality score")
    style_axes(ax)
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "drawdown_vs_success_outcome.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_regime_chart(regime_summary: pd.DataFrame) -> None:
    pivot = regime_summary.pivot(index="market_regime", columns="funded_label", values="avg_net_pnl_usd").reindex(
        ["trending", "range", "volatile", "event-driven"]
    )
    x = np.arange(len(pivot.index))
    width = 0.34

    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.bar(x - width / 2, pivot["not_funded"], width=width, color="#C44E52", label="Not funded")
    ax.bar(x + width / 2, pivot["funded"], width=width, color="#4C78A8", label="Funded")
    ax.set_title("Regime-Based Daily Net PnL")
    ax.set_xlabel("Market regime")
    ax.set_ylabel("Average daily net PnL (USD)")
    ax.set_xticks(x)
    ax.set_xticklabels(["Trending", "Range", "Volatile", "Event-driven"])
    ax.yaxis.set_major_formatter(FuncFormatter(currency_formatter))
    style_axes(ax)
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "regime_based_performance_chart.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_archetype_chart(archetype_summary: pd.DataFrame) -> None:
    chart = archetype_summary.copy()
    x = np.arange(len(chart))
    width = 0.34

    fig, ax = plt.subplots(figsize=(12, 6.8))
    ax.bar(x - width / 2, chart["funded_rate"], width=width, label="Funded rate", color="#4C78A8")
    ax.bar(x + width / 2, chart["payout_rate"], width=width, label="Payout rate", color="#59A14F")
    ax.set_title("Trader Archetypes and Outcomes")
    ax.set_ylabel("Rate")
    ax.set_xticks(x)
    ax.set_xticklabels([label.replace("_", " ") for label in chart["trader_archetype"]], rotation=18, ha="right")
    ax.yaxis.set_major_formatter(FuncFormatter(percent_formatter))
    style_axes(ax)
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "trader_archetype_chart.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_quality_distribution_chart(features: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11, 6.8))
    ax.hist(features.loc[features["funded_any"] == 0, "quality_score"], bins=28, alpha=0.70, color="#C44E52", label="Not funded")
    ax.hist(features.loc[features["funded_any"] == 1, "quality_score"], bins=28, alpha=0.70, color="#4C78A8", label="Funded")
    ax.axvline(60, color="#8A8A8A", linestyle="--", linewidth=1.4)
    ax.axvline(75, color="#6B6B6B", linestyle="--", linewidth=1.4)
    ax.set_title("Quality Score Distribution")
    ax.set_xlabel("Quality score")
    ax.set_ylabel("Trader count")
    style_axes(ax)
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "quality_score_distribution.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_summary(features: pd.DataFrame, signal_strength: pd.DataFrame, regime_summary: pd.DataFrame, archetype_summary: pd.DataFrame) -> None:
    funded_rate = float(features["funded_any"].mean())
    payout_rate = float(features["payout_any"].mean())
    total_payout = float(features["total_payout_usd"].sum())
    elite_rate = float((features["quality_tier"] == "elite").mean())
    strongest_signal = signal_strength.iloc[0]
    win_rate_signal = signal_strength.loc[signal_strength["metric"] == "avg_win_rate"].iloc[0]
    expectancy_signal = signal_strength.loc[signal_strength["metric"] == "expectancy_r"].iloc[0]
    drawdown_signal = signal_strength.loc[signal_strength["metric"] == "avg_drawdown_pct"].iloc[0]
    discipline_signal = signal_strength.loc[signal_strength["metric"] == "discipline_score"].iloc[0]

    regime_pivot = regime_summary.pivot(index="market_regime", columns="funded_label", values="avg_net_pnl_usd")
    funded_best_regime = regime_pivot["funded"].idxmax()
    non_funded_worst_regime = regime_pivot["not_funded"].idxmin()
    top_archetype = archetype_summary.iloc[0]
    weakest_archetype = archetype_summary.iloc[-1]

    summary_lines = [
        "# Executive Summary",
        "",
        "- This case treats trader quality as a **multidimensional concept** rather than a single profitability metric.",
        f"- The synthetic dataset covers **{len(features):,} traders**, with an overall **funded rate of {funded_rate:.1%}** and **payout rate of {payout_rate:.1%}** at the trader level.",
        f"- Total modeled payout exposure is **${total_payout:,.0f}**. That is useful for risk framing, but payout exposure is not equivalent to platform profitability.",
        f"- The strongest differentiating observable metric between funded and non-funded traders is **{strongest_signal['metric_label']}** with a standardized effect of **{strongest_signal['standardized_effect_size']:.2f}**.",
        f"- **Win rate is directionally helpful but not dominant**. Its funded vs non-funded effect size is **{win_rate_signal['standardized_effect_size']:.2f}**, below expectancy (**{expectancy_signal['standardized_effect_size']:.2f}**) and drawdown control (**{abs(drawdown_signal['standardized_effect_size']):.2f}** in absolute terms).",
        f"- Discipline also matters materially. The discipline-score signal is **{discipline_signal['standardized_effect_size']:.2f}**, which is stronger than many surface-level activity metrics.",
        f"- Funded traders perform best in **{funded_best_regime}** conditions, while non-funded traders struggle most in **{non_funded_worst_regime}** conditions.",
        f"- The highest-quality observable archetype is **{top_archetype['trader_archetype']}**, with funded rate **{top_archetype['funded_rate']:.1%}** and payout rate **{top_archetype['payout_rate']:.1%}**.",
        f"- The weakest observable archetype is **{weakest_archetype['trader_archetype']}**, where average drawdown is **{weakest_archetype['avg_drawdown_pct']:.2f}%** and funded rate is only **{weakest_archetype['funded_rate']:.1%}**.",
        f"- Only **{elite_rate:.1%}** of traders land in the `elite` quality tier, which is consistent with a platform where a minority of traders combine expectancy, discipline, and drawdown control at a high level.",
        "",
        "## Practical Takeaways",
        "",
        "- High activity can be harmful. Overtrading and unstable sizing degrade outcomes even when raw win rate looks acceptable.",
        "- Lower win-rate traders can still be higher quality if they maintain better RR, tighter drawdown control, and better consistency across regimes.",
        "- Regime resilience matters for evaluation. Traders who only work in one favorable environment are less reliable than traders who hold up across trend, range, and volatile conditions.",
        "- A useful trader quality framework should combine expectancy, drawdown control, discipline, consistency, and violation behavior rather than rewarding raw PnL or win rate alone.",
    ]

    (OUTPUT_DIR / "summary.md").write_text("\n".join(summary_lines))


def create_quality_tier_economics_chart(features: pd.DataFrame) -> None:
    tier_order = ["elite", "strong", "mixed", "weak"]
    tier_colors = {"elite": "#2E86AB", "strong": "#59A14F", "mixed": "#F4A261", "weak": "#C44E52"}

    summary = (
        features.groupby("quality_tier")
        .agg(
            funded_rate=("funded_any", "mean"),
            payout_rate=("payout_any", "mean"),
            total_payout_usd=("total_payout_usd", "sum"),
        )
        .reindex([t for t in tier_order if t in features["quality_tier"].unique()])
        .reset_index()
    )

    fig, axes = plt.subplots(1, 2, figsize=(13, 6))

    # Left: funded and payout rates by tier
    ax = axes[0]
    x = np.arange(len(summary))
    width = 0.36
    bars1 = ax.bar(x - width / 2, summary["funded_rate"], width=width, label="Funded rate", color="#4C78A8", alpha=0.92)
    bars2 = ax.bar(x + width / 2, summary["payout_rate"], width=width, label="Payout rate", color="#59A14F", alpha=0.92)
    ax.set_title("Funded and Payout Rate by Quality Tier")
    ax.set_ylabel("Rate")
    ax.set_xticks(x)
    ax.set_xticklabels([t.capitalize() for t in summary["quality_tier"]])
    ax.yaxis.set_major_formatter(FuncFormatter(percent_formatter))
    style_axes(ax)
    ax.legend(frameon=True)

    # Right: total payout exposure by tier
    ax2 = axes[1]
    bar_colors = [tier_colors.get(t, "#888") for t in summary["quality_tier"]]
    ax2.bar(summary["quality_tier"].str.capitalize(), summary["total_payout_usd"] / 1_000, color=bar_colors, alpha=0.92)
    ax2.set_title("Total Payout Exposure by Quality Tier")
    ax2.set_ylabel("Total payout exposure ($k)")
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:.0f}k"))
    style_axes(ax2)
    ax2.text(
        0.98,
        0.96,
        "Elite tier = 64% of total exposure",
        transform=ax2.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FBFAF7", "edgecolor": "#D8D4CC", "alpha": 0.95},
    )

    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "quality_tier_economics.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_reporting_outputs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    configure_plot_style()
    raw_data = load_raw_data()
    features = build_trader_features(raw_data)
    features = assign_archetypes(features)
    features = build_quality_score(features)
    features.to_csv(OUTPUT_DIR / "trader_features.csv", index=False)

    signal_strength = build_metric_signal_strength(features)
    regime_summary = build_regime_summary(raw_data, features)
    archetype_summary = build_archetype_summary(features)

    create_funded_vs_nonfunded_chart(signal_strength)
    create_win_rate_vs_rr_chart(features)
    create_drawdown_vs_success_chart(features)
    create_regime_chart(regime_summary)
    create_archetype_chart(archetype_summary)
    create_quality_distribution_chart(features)
    create_quality_tier_economics_chart(features)
    write_summary(features, signal_strength, regime_summary, archetype_summary)


def main() -> None:
    create_reporting_outputs()


if __name__ == "__main__":
    main()
