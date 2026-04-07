from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    ARCHETYPE_CONFIG,
    ARCHETYPE_WEIGHTS_BY_EXPERIENCE,
    CHANNEL_CONFIG,
    CHANNEL_WEIGHTS,
    CHALLENGE_EFFECTS,
    CHALLENGE_PRODUCTS,
    CHALLENGE_TYPES,
    COUNTRY_CONFIG,
    DATA_DIR,
    EXPERIENCE_CONFIG,
    EXPERIENCE_WEIGHTS,
    PERFORMANCE_END,
    RANDOM_SEED,
    REGISTRATION_END,
    REGISTRATION_START,
    SESSION_BY_REGION,
    SYMBOL_POOLS,
    TRADER_COUNT,
)


def sigmoid(value: float) -> float:
    return 1.0 / (1.0 + np.exp(-value))


def normalize_weights(weights: dict[str, float]) -> dict[str, float]:
    clipped = {key: max(float(value), 0.001) for key, value in weights.items()}
    total = sum(clipped.values())
    return {key: value / total for key, value in clipped.items()}


def choose_weighted(rng: np.random.Generator, weights: dict[str, float]) -> str:
    normalized = normalize_weights(weights)
    keys = list(normalized.keys())
    return str(rng.choice(keys, p=list(normalized.values())))


def sample_registration_dates(rng: np.random.Generator, n_traders: int) -> pd.Series:
    calendar = pd.date_range(REGISTRATION_START, REGISTRATION_END, freq="D")
    weekday_weights = {0: 1.08, 1: 1.06, 2: 1.03, 3: 1.00, 4: 0.98, 5: 0.93, 6: 0.92}
    month_weights = {1: 0.98, 2: 0.95, 3: 1.03, 4: 1.05, 5: 1.02, 6: 0.97, 7: 0.96, 8: 1.01, 9: 1.03}
    weights = np.array([weekday_weights[date.weekday()] * month_weights[date.month] for date in calendar], dtype=float)
    weights /= weights.sum()
    sampled = rng.choice(calendar, size=n_traders, replace=True, p=weights)
    return pd.Series(pd.to_datetime(sampled)).sort_values(ignore_index=True)


def sample_country(rng: np.random.Generator) -> str:
    weights = {country: values["weight"] for country, values in COUNTRY_CONFIG.items()}
    return choose_weighted(rng, weights)


def sample_experience(rng: np.random.Generator, channel: str) -> str:
    weights = EXPERIENCE_WEIGHTS.copy()
    if channel in {"direct", "community"}:
        weights["intermediate"] += 0.06
        weights["advanced"] += 0.06
        weights["none"] -= 0.06
    if channel in {"paid_social", "influencers"}:
        weights["none"] += 0.05
        weights["basic"] += 0.04
        weights["advanced"] -= 0.04
    return choose_weighted(rng, weights)


def sample_archetype(rng: np.random.Generator, experience: str, channel: str) -> str:
    weights = ARCHETYPE_WEIGHTS_BY_EXPERIENCE[experience].copy()
    if channel in {"direct", "community"}:
        weights["disciplined_swing"] += 0.05
        weights["systematic_consistent"] += 0.04
        weights["patient_expectancy"] += 0.03
        weights["inconsistent_gambler"] -= 0.03
        weights["aggressive_scalper"] -= 0.02
    if channel in {"paid_social", "influencers"}:
        weights["aggressive_scalper"] += 0.04
        weights["high_win_low_rr"] += 0.03
        weights["event_chaser"] += 0.03
        weights["disciplined_swing"] -= 0.03
        weights["systematic_consistent"] -= 0.02
    if channel == "affiliates":
        weights["high_win_low_rr"] += 0.02
        weights["systematic_consistent"] += 0.02
    return choose_weighted(rng, weights)


def sample_capital_base(rng: np.random.Generator, experience_score: float, archetype: str) -> int:
    weights = {25_000: 0.28, 50_000: 0.36, 100_000: 0.25, 150_000: 0.11}
    if experience_score > 0.30:
        weights[100_000] += 0.10
        weights[150_000] += 0.05
        weights[25_000] -= 0.08
    if experience_score > 0.75:
        weights[150_000] += 0.05
        weights[100_000] += 0.05
        weights[25_000] -= 0.06
    if archetype in {"disciplined_swing", "patient_expectancy"}:
        weights[100_000] += 0.05
        weights[150_000] += 0.03
    if archetype in {"inconsistent_gambler", "aggressive_scalper"}:
        weights[25_000] += 0.05
        weights[50_000] += 0.04
    normalized = normalize_weights({str(key): value for key, value in weights.items()})
    return int(choose_weighted(rng, normalized))


def build_traders(rng: np.random.Generator) -> pd.DataFrame:
    registration_dates = sample_registration_dates(rng, TRADER_COUNT)
    records: list[dict[str, Any]] = []
    for index in range(TRADER_COUNT):
        trader_id = f"TRD{index + 1:06d}"
        registration_date = pd.Timestamp(registration_dates.iloc[index])
        country = sample_country(rng)
        channel = choose_weighted(rng, CHANNEL_WEIGHTS)
        experience = sample_experience(rng, channel)
        archetype = sample_archetype(rng, experience, channel)

        experience_score = EXPERIENCE_CONFIG[experience]["score"]
        channel_config = CHANNEL_CONFIG[channel]
        archetype_config = ARCHETYPE_CONFIG[archetype]

        activity = float(
            np.clip(
                rng.normal(
                    archetype_config["activity"] + 0.15 * experience_score + channel_config["intent"] * 1.4,
                    0.55,
                ),
                1.0,
                8.5,
            )
        )
        win_rate_base = float(
            np.clip(
                rng.normal(
                    archetype_config["win_rate"] + 0.02 * experience_score + channel_config["quality"] * 0.10,
                    0.045,
                ),
                0.24,
                0.78,
            )
        )
        avg_rr_base = float(
            np.clip(
                rng.normal(
                    archetype_config["avg_rr"] + 0.10 * experience_score + channel_config["quality"] * 0.15,
                    0.18,
                ),
                0.55,
                2.80,
            )
        )
        risk_pct_base = float(
            np.clip(
                rng.normal(
                    archetype_config["risk_pct"] - 0.05 * experience_score - channel_config["discipline"] * 0.18,
                    0.12,
                ),
                0.18,
                1.95,
            )
        )
        discipline = float(
            np.clip(
                rng.normal(
                    archetype_config["discipline"] + 0.05 * experience_score + channel_config["discipline"],
                    0.08,
                ),
                0.12,
                0.96,
            )
        )
        consistency = float(
            np.clip(
                rng.normal(archetype_config["consistency"] + 0.05 * experience_score, 0.08),
                0.12,
                0.96,
            )
        )
        drawdown_base = float(
            np.clip(
                rng.normal(
                    archetype_config["drawdown"] - 0.18 * experience_score - channel_config["discipline"] * 0.80,
                    0.35,
                ),
                0.55,
                6.20,
            )
        )
        base_skill = float(
            np.clip(
                rng.normal(archetype_config["base_skill"] + 0.25 * experience_score + channel_config["quality"] * 0.5, 0.18),
                -0.35,
                1.20,
            )
        )
        capital_base = sample_capital_base(rng, experience_score, archetype)

        region = COUNTRY_CONFIG[country]["region"]
        session_weights = SESSION_BY_REGION[region].copy()
        if archetype == "event_chaser":
            session_weights["Overlap"] += 0.12
            session_weights["New_York"] += 0.06
        elif archetype == "disciplined_swing":
            session_weights["London"] += 0.08
        elif archetype == "aggressive_scalper":
            session_weights["New_York"] += 0.08
            session_weights["Overlap"] += 0.06

        regime_fit = {
            regime: float(np.clip(rng.normal(effect, 0.04), -0.18, 0.28))
            for regime, effect in archetype_config["regime_fit"].items()
        }

        records.append(
            {
                "trader_id": trader_id,
                "registration_date": registration_date,
                "country": country,
                "prior_trading_experience": experience,
                "acquisition_channel": channel,
                "_archetype": archetype,
                "_region": region,
                "_experience_score": experience_score,
                "_activity": activity,
                "_win_rate_base": win_rate_base,
                "_avg_rr_base": avg_rr_base,
                "_risk_pct_base": risk_pct_base,
                "_discipline": discipline,
                "_consistency": consistency,
                "_drawdown_base": drawdown_base,
                "_base_skill": base_skill,
                "_capital_base": capital_base,
                "_session_anchor": choose_weighted(rng, session_weights),
                "_fit_trending": regime_fit["trending"],
                "_fit_volatile": regime_fit["volatile"],
                "_fit_range": regime_fit["range"],
                "_fit_event-driven": regime_fit["event-driven"],
            }
        )
    return pd.DataFrame(records)


def challenge_type_weights(row: dict[str, Any]) -> dict[str, float]:
    weights = {"standard": 0.42, "aggressive": 0.19, "swing": 0.19, "rapid": 0.20}
    archetype = row["_archetype"]
    experience = row["prior_trading_experience"]

    if archetype in {"disciplined_swing", "patient_expectancy"}:
        weights["swing"] += 0.13
        weights["standard"] += 0.06
        weights["aggressive"] -= 0.06
        weights["rapid"] -= 0.05
    if archetype in {"aggressive_scalper", "inconsistent_gambler"}:
        weights["aggressive"] += 0.10
        weights["rapid"] += 0.07
        weights["swing"] -= 0.08
    if archetype == "high_win_low_rr":
        weights["rapid"] += 0.08
        weights["aggressive"] += 0.04
    if archetype == "systematic_consistent":
        weights["standard"] += 0.09
        weights["rapid"] -= 0.05
    if experience == "advanced":
        weights["swing"] += 0.05
        weights["standard"] += 0.04
        weights["rapid"] -= 0.04
    if experience == "none":
        weights["rapid"] += 0.08
        weights["aggressive"] += 0.03
    return weights


def account_count_for_trader(row: dict[str, Any], rng: np.random.Generator) -> int:
    count = 1
    second_prob = 0.20 + 0.07 * float(row["_activity"] > 4.2) + 0.05 * float(row["_discipline"] < 0.55) + 0.04 * float(row["_experience_score"] > 0.25)
    third_prob = 0.03 + 0.05 * float(row["_discipline"] < 0.50) + 0.04 * float(row["_activity"] > 5.5)
    if rng.random() < np.clip(second_prob, 0.08, 0.55):
        count += 1
    if count >= 2 and rng.random() < np.clip(third_prob, 0.01, 0.20):
        count += 1
    return count


def sample_account_size(rng: np.random.Generator, challenge_type: str, row: dict[str, Any]) -> int:
    products = CHALLENGE_PRODUCTS[challenge_type]
    weights = np.ones(len(products), dtype=float)
    if row["_experience_score"] > 0.30:
        weights += np.array([0.0, 0.4, 0.5][: len(products)])
    if row["_archetype"] in {"inconsistent_gambler", "aggressive_scalper"}:
        weights[0] += 0.6
    if challenge_type == "rapid":
        weights = np.array([0.55, 0.30, 0.15][: len(products)], dtype=float)
    weights /= weights.sum()
    return int(rng.choice(products, p=weights))


def build_account_shells(traders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    account_sequence = 1
    for row in traders.to_dict("records"):
        account_count = account_count_for_trader(row, rng)
        previous_purchase_date = pd.Timestamp(row["registration_date"]) + pd.Timedelta(days=int(rng.integers(2, 28)))
        for attempt_number in range(1, account_count + 1):
            challenge_type = choose_weighted(rng, challenge_type_weights(row))
            purchase_date = previous_purchase_date if attempt_number == 1 else previous_purchase_date + pd.Timedelta(days=int(rng.integers(18, 56)))
            account_size = sample_account_size(rng, challenge_type, row)
            records.append(
                {
                    "trader_id": row["trader_id"],
                    "account_id": f"ACC{account_sequence:07d}",
                    "challenge_type": challenge_type,
                    "account_size": account_size,
                    "purchase_date": purchase_date,
                    "_attempt_number": attempt_number,
                }
            )
            previous_purchase_date = purchase_date
            account_sequence += 1
    return pd.DataFrame(records).sort_values(["purchase_date", "account_id"]).reset_index(drop=True)


def build_regime_calendar() -> pd.DataFrame:
    business_days = pd.date_range(REGISTRATION_START, PERFORMANCE_END, freq="B")
    month_regimes = {
        (2025, 1): "trending",
        (2025, 2): "range",
        (2025, 3): "volatile",
        (2025, 4): "trending",
        (2025, 5): "event-driven",
        (2025, 6): "range",
        (2025, 7): "volatile",
        (2025, 8): "trending",
        (2025, 9): "range",
        (2025, 10): "event-driven",
        (2025, 11): "trending",
        (2025, 12): "volatile",
        (2026, 1): "range",
        (2026, 2): "trending",
        (2026, 3): "event-driven",
    }
    regime_frame = pd.DataFrame({"trading_date": business_days})
    regime_frame["market_regime"] = regime_frame["trading_date"].map(lambda date: month_regimes[(date.year, date.month)])
    return regime_frame


def choose_session(rng: np.random.Generator, region: str, archetype: str, anchor: str) -> str:
    weights = SESSION_BY_REGION[region].copy()
    weights[anchor] += 0.20
    if archetype == "event_chaser":
        weights["Overlap"] += 0.10
        weights["New_York"] += 0.05
    if archetype == "disciplined_swing":
        weights["London"] += 0.06
    if archetype in {"aggressive_scalper", "high_win_low_rr"}:
        weights["New_York"] += 0.04
    return choose_weighted(rng, weights)


def build_daily_performance(
    traders: pd.DataFrame,
    accounts: pd.DataFrame,
    regime_calendar: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    first_purchase = accounts.groupby("trader_id")["purchase_date"].min()
    account_counts = accounts.groupby("trader_id")["account_id"].count()
    regime_lookup = regime_calendar.set_index("trading_date")["market_regime"].to_dict()

    records: list[dict[str, Any]] = []
    for row in traders.to_dict("records"):
        trader_id = row["trader_id"]
        start_date = pd.Timestamp(first_purchase.loc[trader_id])
        end_date = min(start_date + pd.Timedelta(days=210), pd.Timestamp(PERFORMANCE_END))
        candidate_days = pd.date_range(start_date, end_date, freq="B")
        if len(candidate_days) == 0:
            continue

        active_days_target = int(
            np.clip(
                round(
                    18
                    + account_counts.loc[trader_id] * 8
                    + row["_activity"] * 5.7
                    + row["_consistency"] * 4
                    + rng.normal(0.0, 6.0)
                ),
                18,
                92,
            )
        )
        active_days_target = min(active_days_target, len(candidate_days))
        sampled_days = np.sort(rng.choice(candidate_days, size=active_days_target, replace=False))

        for trading_day in sampled_days:
            trading_date = pd.Timestamp(trading_day)
            market_regime = str(regime_lookup[trading_date])
            regime_fit = float(row[f"_fit_{market_regime}"])

            trades_mean = row["_activity"] * {"trending": 0.95, "volatile": 1.10, "range": 1.04, "event-driven": 1.12}[market_regime]
            if row["_archetype"] == "event_chaser" and market_regime == "event-driven":
                trades_mean += 1.1
            if row["_archetype"] == "aggressive_scalper" and market_regime == "volatile":
                trades_mean += 0.8
            if row["_archetype"] == "systematic_consistent" and market_regime == "range":
                trades_mean += 0.5
            if row["_archetype"] in {"disciplined_swing", "patient_expectancy"} and market_regime == "trending":
                trades_mean += 0.4
            number_of_trades = int(np.clip(round(rng.normal(trades_mean, max(0.7, trades_mean * 0.20))), 1, 18))

            daily_win_rate = float(
                np.clip(
                    row["_win_rate_base"]
                    + regime_fit * 0.18
                    - 0.008 * max(number_of_trades - 5, 0)
                    - 0.015 * max(row["_risk_pct_base"] - 0.9, 0)
                    + rng.normal(0.0, 0.06),
                    0.18,
                    0.86,
                )
            )
            avg_rr = float(
                np.clip(
                    row["_avg_rr_base"]
                    + regime_fit * 0.26
                    - 0.03 * max(number_of_trades - 6, 0)
                    - 0.09 * max(row["_risk_pct_base"] - 1.1, 0)
                    + rng.normal(0.0, 0.12),
                    0.45,
                    2.95,
                )
            )
            avg_risk = float(
                np.clip(
                    row["_risk_pct_base"]
                    + {"trending": 0.00, "volatile": 0.08, "range": -0.03, "event-driven": 0.11}[market_regime]
                    + 0.03 * max(number_of_trades - 5, 0)
                    - 0.12 * (row["_discipline"] - 0.5)
                    + rng.normal(0.0, 0.09),
                    0.15,
                    2.40,
                )
            )
            max_intraday_drawdown_pct = float(
                np.clip(
                    row["_drawdown_base"]
                    + 0.13 * number_of_trades
                    + 1.08 * avg_risk
                    + {"trending": -0.06, "volatile": 0.48, "range": -0.14, "event-driven": 0.62}[market_regime]
                    - 1.18 * row["_consistency"]
                    - 0.76 * row["_discipline"]
                    + rng.normal(0.0, 0.35),
                    0.30,
                    11.80,
                )
            )

            violation_probability = float(
                np.clip(
                    sigmoid(
                        -3.8
                        + 0.65 * avg_risk
                        + 0.18 * number_of_trades
                        + 0.50 * max_intraday_drawdown_pct
                        + 1.20 * (1.0 - row["_discipline"])
                        + 0.45 * int(market_regime in {"volatile", "event-driven"})
                    ),
                    0.01,
                    0.55,
                )
            )
            rule_violation_flag = int(rng.random() < violation_probability)

            expectancy_r = daily_win_rate * avg_rr - (1.0 - daily_win_rate)
            risk_dollars = row["_capital_base"] * avg_risk / 100.0
            gross_mean = risk_dollars * number_of_trades * expectancy_r * 0.38
            gross_vol = risk_dollars * np.sqrt(number_of_trades) * (
                0.35
                + 0.08 * int(market_regime == "volatile")
                + 0.12 * int(market_regime == "event-driven")
                + 0.14 * (1.0 - row["_consistency"])
            )
            gross_pnl_usd = float(np.clip(rng.normal(gross_mean, gross_vol), -3500, 4200))
            if rule_violation_flag:
                gross_pnl_usd -= abs(rng.normal(risk_dollars * 0.42, max(20, risk_dollars * 0.20)))
            gross_pnl_usd = float(np.clip(gross_pnl_usd, -4000, 4200))

            cost_per_trade = 2.15 + 0.25 * int(market_regime == "event-driven")
            net_pnl_usd = float(np.clip(gross_pnl_usd - number_of_trades * cost_per_trade, -4200, 4000))
            traded_session = choose_session(rng, row["_region"], row["_archetype"], row["_session_anchor"])

            records.append(
                {
                    "trader_id": trader_id,
                    "trading_date": trading_date,
                    "number_of_trades": number_of_trades,
                    "gross_pnl_usd": round(gross_pnl_usd, 2),
                    "net_pnl_usd": round(net_pnl_usd, 2),
                    "daily_win_rate": round(daily_win_rate, 4),
                    "avg_rr": round(avg_rr, 4),
                    "avg_risk_per_trade_pct": round(avg_risk, 4),
                    "max_intraday_drawdown_pct": round(max_intraday_drawdown_pct, 4),
                    "rule_violation_flag": rule_violation_flag,
                    "traded_session": traded_session,
                    "market_regime": market_regime,
                }
            )
    return pd.DataFrame(records).sort_values(["trader_id", "trading_date"]).reset_index(drop=True)


def build_trade_level_summary(traders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for row in traders.to_dict("records"):
        trader_id = row["trader_id"]
        symbol_pool = SYMBOL_POOLS[row["_archetype"]]
        symbol_count = int(rng.choice([2, 3, 3, 4], p=[0.18, 0.38, 0.30, 0.14]))
        selected_symbols = list(rng.choice(symbol_pool, size=symbol_count, replace=False))

        concentration_alpha = 2.4 if row["_archetype"] in {"disciplined_swing", "patient_expectancy"} else 1.7
        concentration_weights = rng.dirichlet(np.full(symbol_count, concentration_alpha))

        for symbol, concentration in zip(selected_symbols, concentration_weights):
            symbol_volatility_factor = 1.15 if symbol in {"BTCUSD", "ETHUSD", "XAUUSD"} else 1.0
            avg_holding_minutes = float(
                np.clip(
                    rng.normal(ARCHETYPE_CONFIG[row["_archetype"]]["holding_minutes"] / symbol_volatility_factor, 24),
                    5,
                    540,
                )
            )
            avg_position_size = float(
                np.clip(
                    rng.normal(row["_capital_base"] * row["_risk_pct_base"] / 3_000 * (1.0 + concentration), 0.35),
                    0.05,
                    7.50,
                )
            )
            long_short_bias = float(np.clip(rng.normal(0.05 if symbol in {"NAS100", "US30", "GER40"} else 0.0, 0.35), -1.0, 1.0))
            records.append(
                {
                    "trader_id": trader_id,
                    "symbol": symbol,
                    "avg_holding_minutes": round(avg_holding_minutes, 2),
                    "avg_position_size": round(avg_position_size, 2),
                    "long_short_bias": round(long_short_bias, 3),
                    "concentration_score": round(float(concentration), 4),
                }
            )
    return pd.DataFrame(records).sort_values(["trader_id", "concentration_score"], ascending=[True, False]).reset_index(drop=True)


def build_behavioral_flags(traders: pd.DataFrame, daily_performance: pd.DataFrame) -> pd.DataFrame:
    trader_lookup = traders.set_index("trader_id")
    records: list[dict[str, Any]] = []

    for trader_id, frame in daily_performance.groupby("trader_id"):
        sorted_frame = frame.sort_values("trading_date").copy()
        average_trades = float(sorted_frame["number_of_trades"].mean())
        average_drawdown = float(sorted_frame["max_intraday_drawdown_pct"].mean())
        violation_rate = float(sorted_frame["rule_violation_flag"].mean())
        risk_std = float(sorted_frame["avg_risk_per_trade_pct"].std(ddof=0))
        positive_day_share = float((sorted_frame["net_pnl_usd"] > 0).mean())
        pnl_std = float(sorted_frame["net_pnl_usd"].std(ddof=0))
        max_gap_days = int(sorted_frame["trading_date"].diff().dt.days.fillna(0).max())

        previous_loss = sorted_frame["net_pnl_usd"].shift(1) < 0
        increased_trades = sorted_frame["number_of_trades"] > sorted_frame["number_of_trades"].shift(1).fillna(sorted_frame["number_of_trades"]) * 1.25
        increased_risk = sorted_frame["avg_risk_per_trade_pct"] > sorted_frame["avg_risk_per_trade_pct"].shift(1).fillna(sorted_frame["avg_risk_per_trade_pct"]) * 1.10
        revenge_events = int((previous_loss & increased_trades & increased_risk).sum())
        revenge_opportunities = int(previous_loss.sum())
        revenge_ratio = revenge_events / max(revenge_opportunities, 1)

        overtrading_flag = int(average_trades >= 5.3 or (average_trades >= 4.7 and violation_rate > 0.10))
        inconsistent_sizing_flag = int(risk_std >= 0.22 or (sorted_frame["avg_risk_per_trade_pct"].mean() > 0 and risk_std / sorted_frame["avg_risk_per_trade_pct"].mean() > 0.32))
        inactivity_flag = int(len(sorted_frame) < 26 or max_gap_days > 22)
        revenge_trading_proxy = int(revenge_ratio >= 0.28)

        trader_row = trader_lookup.loc[trader_id]
        discipline_score = float(
            np.clip(
                100
                * (
                    0.42 * float(trader_row["_discipline"])
                    + 0.16 * positive_day_share
                    + 0.14 * np.clip(1.0 - violation_rate * 2.5, 0.0, 1.0)
                    + 0.10 * np.clip(1.0 - average_drawdown / 5.0, 0.0, 1.0)
                    + 0.08 * np.clip(1.0 - risk_std / 0.35, 0.0, 1.0)
                    + 0.10 * np.clip(1.0 - pnl_std / 800.0, 0.0, 1.0)
                    - 0.08 * overtrading_flag
                    - 0.08 * revenge_trading_proxy
                    - 0.06 * inconsistent_sizing_flag
                    - 0.05 * inactivity_flag
                ),
                18,
                95,
            )
        )

        records.append(
            {
                "trader_id": trader_id,
                "revenge_trading_proxy": revenge_trading_proxy,
                "overtrading_flag": overtrading_flag,
                "inconsistent_sizing_flag": inconsistent_sizing_flag,
                "inactivity_flag": inactivity_flag,
                "discipline_score": round(discipline_score, 2),
            }
        )
    return pd.DataFrame(records).sort_values("trader_id").reset_index(drop=True)


def finalize_accounts(
    traders: pd.DataFrame,
    accounts_shell: pd.DataFrame,
    daily_performance: pd.DataFrame,
    behavioral_flags: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    performance_summary = daily_performance.groupby("trader_id").agg(
        days_traded=("trading_date", "count"),
        avg_net_pnl_usd=("net_pnl_usd", "mean"),
        pnl_volatility_usd=("net_pnl_usd", "std"),
        avg_win_rate=("daily_win_rate", "mean"),
        avg_rr=("avg_rr", "mean"),
        avg_risk_pct=("avg_risk_per_trade_pct", "mean"),
        avg_drawdown_pct=("max_intraday_drawdown_pct", "mean"),
        violation_rate=("rule_violation_flag", "mean"),
        positive_day_share=("net_pnl_usd", lambda values: float((values > 0).mean())),
    )
    regime_summary = (
        daily_performance.groupby(["trader_id", "market_regime"])["net_pnl_usd"]
        .mean()
        .unstack(fill_value=0.0)
        .rename_axis(None, axis=1)
    )
    performance_summary = performance_summary.join(regime_summary, how="left")
    performance_summary["pnl_volatility_usd"] = performance_summary["pnl_volatility_usd"].fillna(0.0)
    performance_summary["expectancy"] = performance_summary["avg_win_rate"] * performance_summary["avg_rr"] - (1.0 - performance_summary["avg_win_rate"])
    performance_summary["regime_resilience"] = performance_summary[["trending", "volatile", "range", "event-driven"]].min(axis=1)

    base = traders.set_index("trader_id").join(performance_summary, how="left").join(behavioral_flags.set_index("trader_id"), how="left")
    base["quality_signal"] = (
        0.85 * base["expectancy"]
        + 0.18 * (base["avg_net_pnl_usd"] / 150.0)
        - 0.26 * (base["avg_drawdown_pct"] / 4.0)
        - 0.18 * (base["avg_risk_pct"] / 1.1)
        + 0.55 * (base["discipline_score"] / 100.0)
        + 0.22 * base["positive_day_share"]
        - 0.18 * base["violation_rate"]
        - 0.10 * base["overtrading_flag"]
        - 0.08 * base["revenge_trading_proxy"]
        - 0.09 * base["inconsistent_sizing_flag"]
        - 0.06 * base["inactivity_flag"]
        + 0.12 * np.clip(base["regime_resilience"] / 120.0, -1.0, 1.0)
    )

    records: list[dict[str, Any]] = []
    for row in accounts_shell.to_dict("records"):
        trader_row = base.loc[row["trader_id"]]
        quality_signal = float(trader_row["quality_signal"])
        size_penalty = {10_000: -0.02, 25_000: 0.00, 50_000: -0.03, 100_000: -0.08, 150_000: -0.12}[row["account_size"]]
        attempt_bonus = 0.04 * max(row["_attempt_number"] - 1, 0) if trader_row["discipline_score"] >= 65 else 0.01 * max(row["_attempt_number"] - 1, 0)
        type_effect = CHALLENGE_EFFECTS[row["challenge_type"]]["pass"]

        phase_1_probability = float(np.clip(sigmoid(-0.65 + 1.70 * quality_signal + type_effect + attempt_bonus + size_penalty), 0.05, 0.88))
        phase_1_passed = int(rng.random() < phase_1_probability)

        if phase_1_passed:
            phase_2_probability = float(
                np.clip(
                    sigmoid(
                        -0.30
                        + 1.55 * quality_signal
                        + type_effect * 0.8
                        + attempt_bonus
                        + size_penalty * 1.15
                        - 0.08 * trader_row["overtrading_flag"]
                    ),
                    0.03,
                    0.82,
                )
            )
            phase_2_passed = int(rng.random() < phase_2_probability)
        else:
            phase_2_passed = 0

        funded = int(phase_2_passed and (rng.random() < 0.985))
        if funded:
            payout_probability = float(
                np.clip(
                    sigmoid(
                        -0.58
                        + 1.28 * quality_signal
                        + CHALLENGE_EFFECTS[row["challenge_type"]]["payout"]
                        + 0.22 * trader_row["positive_day_share"]
                        + 0.16 * trader_row["expectancy"]
                        - 0.16 * trader_row["overtrading_flag"]
                        - 0.10 * trader_row["inactivity_flag"]
                    ),
                    0.04,
                    0.78,
                )
            )
            payout_requested = int(rng.random() < payout_probability)
        else:
            payout_requested = 0

        payout_amount_usd = 0.0
        if payout_requested:
            payout_pct = float(
                np.clip(
                    rng.normal(
                        0.015
                        + 0.010 * max(quality_signal, -0.25)
                        + 0.004 * trader_row["positive_day_share"]
                        + 0.002 * int(row["challenge_type"] == "swing"),
                        0.007,
                    ),
                    0.004,
                    0.060,
                )
            )
            payout_amount_usd = round(row["account_size"] * payout_pct, 2)

        records.append(
            {
                "trader_id": row["trader_id"],
                "account_id": row["account_id"],
                "challenge_type": row["challenge_type"],
                "account_size": row["account_size"],
                "purchase_date": row["purchase_date"],
                "phase_1_passed": phase_1_passed,
                "phase_2_passed": phase_2_passed,
                "funded": funded,
                "payout_requested": payout_requested,
                "payout_amount_usd": payout_amount_usd,
            }
        )
    return pd.DataFrame(records).sort_values(["purchase_date", "account_id"]).reset_index(drop=True)


def validate_data(data_frames: dict[str, pd.DataFrame]) -> None:
    traders = data_frames["traders"]
    accounts = data_frames["accounts"]
    daily_performance = data_frames["daily_performance"]
    trade_level_summary = data_frames["trade_level_summary"]
    behavioral_flags = data_frames["behavioral_flags"]

    assert len(traders) >= 10_000, "The case requires at least 10,000 traders."
    assert traders["trader_id"].is_unique, "Traders must be unique."
    assert accounts["account_id"].is_unique, "Accounts must be unique."
    assert set(accounts["trader_id"]).issubset(set(traders["trader_id"])), "Accounts must map to traders."
    assert set(daily_performance["trader_id"]).issubset(set(traders["trader_id"])), "Daily performance must map to traders."
    assert set(trade_level_summary["trader_id"]).issubset(set(traders["trader_id"])), "Trade summaries must map to traders."
    assert set(behavioral_flags["trader_id"]).issubset(set(traders["trader_id"])), "Behavior flags must map to traders."
    assert accounts.loc[accounts["phase_2_passed"] == 1, "phase_1_passed"].eq(1).all(), "Phase 2 requires phase 1."
    assert accounts.loc[accounts["funded"] == 1, "phase_2_passed"].eq(1).all(), "Funding requires phase 2."
    assert accounts.loc[accounts["payout_requested"] == 1, "funded"].eq(1).all(), "Payouts require funding."


def generate_case_data(seed: int = RANDOM_SEED) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    traders_internal = build_traders(rng)
    accounts_shell = build_account_shells(traders_internal, rng)
    regime_calendar = build_regime_calendar()
    daily_performance = build_daily_performance(traders_internal, accounts_shell, regime_calendar, rng)
    trade_level_summary = build_trade_level_summary(traders_internal, rng)
    behavioral_flags = build_behavioral_flags(traders_internal, daily_performance)
    accounts = finalize_accounts(traders_internal, accounts_shell, daily_performance, behavioral_flags, rng)

    traders_public = traders_internal[
        ["trader_id", "registration_date", "country", "prior_trading_experience", "acquisition_channel"]
    ].copy()

    data_frames = {
        "traders": traders_public,
        "accounts": accounts,
        "daily_performance": daily_performance,
        "trade_level_summary": trade_level_summary,
        "behavioral_flags": behavioral_flags,
    }
    validate_data(data_frames)
    return data_frames


def save_case_data(data_frames: dict[str, pd.DataFrame]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for table_name, frame in data_frames.items():
        frame.to_csv(DATA_DIR / f"{table_name}.csv", index=False)


def main() -> None:
    save_case_data(generate_case_data())


if __name__ == "__main__":
    main()
