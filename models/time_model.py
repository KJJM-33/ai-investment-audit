import numpy as np
from scipy import stats
from pathlib import Path
from typing import Union


def calculate_time_savings(inputs: dict) -> dict:
    """
    Run a Monte Carlo simulation to project time savings from AI/automation adoption.

    Draws 10,000 samples from a triangular distribution parameterized by the
    user-supplied confidence level, then computes P10/P50/P90 percentiles for
    total annual hours saved and their dollar value.

    Args:
        inputs: Dictionary with keys:
            - hours_saved_per_person_weekly (float): Point estimate of weekly hours saved per user.
            - confidence_level (str): 'low', 'medium', or 'high'.
            - num_users (int): Number of users impacted.
            - hourly_rate (float): Fully-loaded hourly cost per user (USD).
            - weeks_per_year (int, optional): Working weeks per year. Defaults to 48.

    Returns:
        Dictionary with projection results including percentile hours and dollar values.

    Raises:
        ValueError: If confidence_level is not one of 'low', 'medium', 'high'.
        KeyError: If required keys are missing from inputs.
    """
    point_estimate: float = float(inputs["hours_saved_per_person_weekly"])
    confidence_level: str = str(inputs["confidence_level"]).lower().strip()
    num_users: int = int(inputs["num_users"])
    hourly_rate: float = float(inputs["hourly_rate"])
    weeks_per_year: int = int(inputs.get("weeks_per_year", 48))

    spread_map: dict[str, float] = {
        "low": 0.40,
        "medium": 0.20,
        "high": 0.10,
    }

    if confidence_level not in spread_map:
        raise ValueError(
            f"confidence_level must be one of {list(spread_map.keys())}, "
            f"got '{confidence_level}'"
        )

    spread: float = spread_map[confidence_level]

    tri_low: float = point_estimate * (1.0 - spread)
    tri_mode: float = point_estimate
    tri_high: float = point_estimate * (1.0 + spread)

    # scipy triangular: c = (mode - low) / (high - low), loc = low, scale = high - low
    tri_range: float = tri_high - tri_low
    if tri_range == 0.0:
        # Degenerate case: point estimate is zero; all samples are zero
        samples: np.ndarray = np.zeros(10_000)
    else:
        c: float = (tri_mode - tri_low) / tri_range
        samples = stats.triang.rvs(
            c=c,
            loc=tri_low,
            scale=tri_range,
            size=10_000,
            random_state=42,
        )

    # Total annual hours saved across all users for each simulated scenario
    annual_hours_samples: np.ndarray = samples * num_users * weeks_per_year

    p10_annual_hours: float = float(np.percentile(annual_hours_samples, 10))
    p50_annual_hours: float = float(np.percentile(annual_hours_samples, 50))
    p90_annual_hours: float = float(np.percentile(annual_hours_samples, 90))

    p10_annual_value: float = p10_annual_hours * hourly_rate
    p50_annual_value: float = p50_annual_hours * hourly_rate
    p90_annual_value: float = p90_annual_hours * hourly_rate

    return {
        "point_estimate_hours_weekly": point_estimate,
        "p10_annual_hours": round(p10_annual_hours, 2),
        "p50_annual_hours": round(p50_annual_hours, 2),
        "p90_annual_hours": round(p90_annual_hours, 2),
        "p10_annual_value": round(p10_annual_value, 2),
        "p50_annual_value": round(p50_annual_value, 2),
        "p90_annual_value": round(p90_annual_value, 2),
        "confidence_level": confidence_level,
        "spread_pct": round(spread * 100, 1),
    }


def build_monthly_savings_series(inputs: dict, months: int = 12) -> dict:
    """
    Build cumulative monthly savings series at P10, P50, and P90 percentiles.

    Uses the annual rates from calculate_time_savings and divides by 12 to derive
    a monthly accrual rate, then computes cumulative totals for each month 1..months.

    Args:
        inputs: Same dictionary accepted by calculate_time_savings. The 'hourly_rate'
                is used so that the series reflects cumulative dollar value saved.
        months: Number of months to project. Defaults to 12.

    Returns:
        Dictionary with keys 'p10', 'p50', 'p90', each mapping to a list of
        cumulative dollar savings at months 1 through `months`.
    """
    projections: dict = calculate_time_savings(inputs)

    monthly_p10: float = projections["p10_annual_value"] / 12.0
    monthly_p50: float = projections["p50_annual_value"] / 12.0
    monthly_p90: float = projections["p90_annual_value"] / 12.0

    p10_series: list[float] = [round(monthly_p10 * m, 2) for m in range(1, months + 1)]
    p50_series: list[float] = [round(monthly_p50 * m, 2) for m in range(1, months + 1)]
    p90_series: list[float] = [round(monthly_p90 * m, 2) for m in range(1, months + 1)]

    return {
        "p10": p10_series,
        "p50": p50_series,
        "p90": p90_series,
    }


if __name__ == "__main__":
    sample_inputs: dict = {
        "hours_saved_per_person_weekly": 3.5,
        "confidence_level": "medium",
        "num_users": 50,
        "hourly_rate": 75.0,
        "weeks_per_year": 48,
    }

    results: dict = calculate_time_savings(sample_inputs)
    print("=== Time Savings Projection ===")
    print(f"Point estimate (weekly hrs/person): {results['point_estimate_hours_weekly']}")
    print(f"Confidence level: {results['confidence_level']}  (±{results['spread_pct']}%)")
    print()
    print(f"P10 annual hours saved: {results['p10_annual_hours']:,.0f}")
    print(f"P50 annual hours saved: {results['p50_annual_hours']:,.0f}")
    print(f"P90 annual hours saved: {results['p90_annual_hours']:,.0f}")
    print()
    print(f"P10 annual value: ${results['p10_annual_value']:,.2f}")
    print(f"P50 annual value: ${results['p50_annual_value']:,.2f}")
    print(f"P90 annual value: ${results['p90_annual_value']:,.2f}")

    monthly: dict = build_monthly_savings_series(sample_inputs, months=12)
    print()
    print("=== Cumulative Monthly Savings (P50) ===")
    for i, val in enumerate(monthly["p50"], start=1):
        print(f"  Month {i:>2}: ${val:>12,.2f}")