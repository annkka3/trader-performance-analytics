from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
SQL_DIR = ROOT_DIR / "sql"
OUTPUT_DIR = ROOT_DIR / "outputs"
NOTEBOOK_DIR = ROOT_DIR / "notebooks"
DB_PATH = DATA_DIR / "trader_performance_analytics.duckdb"

RANDOM_SEED = 20260407
TRADER_COUNT = 12_000
REGISTRATION_START = "2025-01-01"
REGISTRATION_END = "2025-09-30"
PERFORMANCE_END = "2026-03-31"

CHANNEL_WEIGHTS = {
    "organic": 0.24,
    "paid_social": 0.19,
    "affiliates": 0.17,
    "influencers": 0.10,
    "direct": 0.13,
    "community": 0.17,
}

CHANNEL_CONFIG = {
    "organic": {"quality": 0.03, "discipline": 0.02, "intent": 0.03},
    "paid_social": {"quality": -0.08, "discipline": -0.06, "intent": -0.02},
    "affiliates": {"quality": -0.02, "discipline": -0.03, "intent": 0.00},
    "influencers": {"quality": -0.12, "discipline": -0.08, "intent": 0.01},
    "direct": {"quality": 0.12, "discipline": 0.09, "intent": 0.07},
    "community": {"quality": 0.15, "discipline": 0.11, "intent": 0.08},
}

COUNTRY_CONFIG = {
    "United States": {"weight": 0.18, "region": "americas"},
    "United Kingdom": {"weight": 0.08, "region": "europe"},
    "Germany": {"weight": 0.07, "region": "europe"},
    "Poland": {"weight": 0.06, "region": "europe"},
    "Spain": {"weight": 0.05, "region": "europe"},
    "Brazil": {"weight": 0.08, "region": "americas"},
    "India": {"weight": 0.11, "region": "asia"},
    "Canada": {"weight": 0.05, "region": "americas"},
    "United Arab Emirates": {"weight": 0.04, "region": "middle_east"},
    "Nigeria": {"weight": 0.05, "region": "africa"},
    "South Africa": {"weight": 0.04, "region": "africa"},
    "Mexico": {"weight": 0.05, "region": "americas"},
    "Philippines": {"weight": 0.04, "region": "asia"},
    "Turkey": {"weight": 0.05, "region": "middle_east"},
}

EXPERIENCE_WEIGHTS = {
    "none": 0.28,
    "basic": 0.31,
    "intermediate": 0.26,
    "advanced": 0.15,
}

EXPERIENCE_CONFIG = {
    "none": {"score": -0.75},
    "basic": {"score": -0.20},
    "intermediate": {"score": 0.35},
    "advanced": {"score": 0.90},
}

ARCHETYPE_CONFIG = {
    "disciplined_swing": {
        "activity": 1.7,
        "win_rate": 0.48,
        "avg_rr": 1.90,
        "risk_pct": 0.52,
        "discipline": 0.86,
        "consistency": 0.80,
        "drawdown": 1.5,
        "holding_minutes": 260,
        "base_skill": 0.48,
        "regime_fit": {"trending": 0.18, "volatile": -0.06, "range": 0.04, "event-driven": -0.08},
    },
    "systematic_consistent": {
        "activity": 2.8,
        "win_rate": 0.54,
        "avg_rr": 1.32,
        "risk_pct": 0.60,
        "discipline": 0.80,
        "consistency": 0.77,
        "drawdown": 1.9,
        "holding_minutes": 95,
        "base_skill": 0.40,
        "regime_fit": {"trending": 0.10, "volatile": -0.02, "range": 0.10, "event-driven": -0.05},
    },
    "high_win_low_rr": {
        "activity": 3.9,
        "win_rate": 0.63,
        "avg_rr": 0.88,
        "risk_pct": 0.76,
        "discipline": 0.57,
        "consistency": 0.55,
        "drawdown": 2.6,
        "holding_minutes": 38,
        "base_skill": 0.18,
        "regime_fit": {"trending": -0.03, "volatile": -0.10, "range": 0.11, "event-driven": -0.12},
    },
    "patient_expectancy": {
        "activity": 2.1,
        "win_rate": 0.44,
        "avg_rr": 2.12,
        "risk_pct": 0.58,
        "discipline": 0.79,
        "consistency": 0.74,
        "drawdown": 1.8,
        "holding_minutes": 140,
        "base_skill": 0.43,
        "regime_fit": {"trending": 0.20, "volatile": -0.04, "range": -0.02, "event-driven": -0.09},
    },
    "aggressive_scalper": {
        "activity": 5.9,
        "win_rate": 0.55,
        "avg_rr": 1.03,
        "risk_pct": 0.96,
        "discipline": 0.47,
        "consistency": 0.42,
        "drawdown": 3.4,
        "holding_minutes": 16,
        "base_skill": 0.15,
        "regime_fit": {"trending": -0.04, "volatile": 0.08, "range": 0.03, "event-driven": -0.08},
    },
    "inconsistent_gambler": {
        "activity": 5.1,
        "win_rate": 0.47,
        "avg_rr": 0.96,
        "risk_pct": 1.20,
        "discipline": 0.31,
        "consistency": 0.27,
        "drawdown": 4.4,
        "holding_minutes": 24,
        "base_skill": -0.10,
        "regime_fit": {"trending": -0.08, "volatile": -0.04, "range": -0.02, "event-driven": 0.02},
    },
    "event_chaser": {
        "activity": 4.3,
        "win_rate": 0.50,
        "avg_rr": 1.18,
        "risk_pct": 0.88,
        "discipline": 0.44,
        "consistency": 0.39,
        "drawdown": 3.0,
        "holding_minutes": 52,
        "base_skill": 0.09,
        "regime_fit": {"trending": -0.05, "volatile": 0.05, "range": -0.10, "event-driven": 0.17},
    },
}

ARCHETYPE_WEIGHTS_BY_EXPERIENCE = {
    "none": {
        "disciplined_swing": 0.05,
        "systematic_consistent": 0.12,
        "high_win_low_rr": 0.18,
        "patient_expectancy": 0.10,
        "aggressive_scalper": 0.22,
        "inconsistent_gambler": 0.20,
        "event_chaser": 0.13,
    },
    "basic": {
        "disciplined_swing": 0.08,
        "systematic_consistent": 0.17,
        "high_win_low_rr": 0.18,
        "patient_expectancy": 0.11,
        "aggressive_scalper": 0.20,
        "inconsistent_gambler": 0.14,
        "event_chaser": 0.12,
    },
    "intermediate": {
        "disciplined_swing": 0.16,
        "systematic_consistent": 0.23,
        "high_win_low_rr": 0.14,
        "patient_expectancy": 0.16,
        "aggressive_scalper": 0.14,
        "inconsistent_gambler": 0.07,
        "event_chaser": 0.10,
    },
    "advanced": {
        "disciplined_swing": 0.26,
        "systematic_consistent": 0.24,
        "high_win_low_rr": 0.09,
        "patient_expectancy": 0.20,
        "aggressive_scalper": 0.09,
        "inconsistent_gambler": 0.03,
        "event_chaser": 0.09,
    },
}

CHALLENGE_TYPES = ["standard", "aggressive", "swing", "rapid"]
CHALLENGE_PRODUCTS = {
    "standard": [25_000, 50_000, 100_000],
    "aggressive": [25_000, 50_000, 100_000],
    "swing": [50_000, 100_000, 150_000],
    "rapid": [10_000, 25_000, 50_000],
}
CHALLENGE_EFFECTS = {
    "standard": {"pass": 0.02, "payout": 0.02},
    "aggressive": {"pass": -0.14, "payout": -0.08},
    "swing": {"pass": 0.09, "payout": 0.07},
    "rapid": {"pass": -0.10, "payout": -0.03},
}

SYMBOL_POOLS = {
    "disciplined_swing": ["EURUSD", "GBPUSD", "XAUUSD", "US30"],
    "systematic_consistent": ["EURUSD", "USDJPY", "GER40", "NAS100"],
    "high_win_low_rr": ["EURUSD", "GBPUSD", "XAUUSD", "BTCUSD"],
    "patient_expectancy": ["XAUUSD", "NAS100", "US30", "XTIUSD"],
    "aggressive_scalper": ["EURUSD", "GBPUSD", "NAS100", "BTCUSD"],
    "inconsistent_gambler": ["BTCUSD", "ETHUSD", "XAUUSD", "NAS100"],
    "event_chaser": ["XAUUSD", "BTCUSD", "US30", "XTIUSD"],
}

SESSION_BY_REGION = {
    "americas": {"New_York": 0.60, "London": 0.18, "Asia": 0.08, "Overlap": 0.14},
    "europe": {"London": 0.58, "Overlap": 0.22, "New_York": 0.12, "Asia": 0.08},
    "asia": {"Asia": 0.62, "London": 0.18, "Overlap": 0.10, "New_York": 0.10},
    "middle_east": {"London": 0.32, "Asia": 0.26, "Overlap": 0.24, "New_York": 0.18},
    "africa": {"London": 0.46, "New_York": 0.22, "Overlap": 0.18, "Asia": 0.14},
}
