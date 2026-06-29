
import numpy as np
from typing import Any


def calculate_tco(inputs: dict[str, Any]) -> dict[str, Any]:
    """
    Calculate Total Cost of Ownership for an AI/automation tool investment.

    Parameters
    ----------
    inputs : dict
        Required keys:
            license_cost_monthly    : float  - Per-seat monthly license fee
            num_seats               : int    - Number of licensed users
            implementation_cost_once: float  - One-time implementation/setup cost
            training_hours_per_person: float - Hours of training required per staff member
            hourly_rate_staff       : float  - Blended hourly rate for staff
            num_staff_trained       : int    - Number of staff requiring training
            infrastructure_monthly  : float  - Monthly infrastructure/hosting cost
            internal_it_hours_monthly: float - Internal IT support hours per month
            contract_months         : int    - Length of contract/evaluation period

    Returns
    -------
    dict
        All computed cost fields including grand total, monthly recurring,
        cost bucket breakdowns, and a month-by-month cumulative breakdown.
    """
    license_cost_monthly: float = float(inputs["license_cost_monthly"])
    num_seats: int = int(inputs["num_seats"])
    implementation_cost_once: float = float(inputs["implementation_cost_once"])
    training_hours_per_person: float = float(inputs["training_hours_per_person"])
    hourly_rate_staff: float = float(inputs["hourly_rate_staff"])
    num_staff_trained: int = int(inputs["num_staff_trained"])
    infrastructure_monthly: float = float(inputs["infrastructure_monthly"])
    internal_it_hours_monthly: float = float(inputs["internal_it_hours_monthly"])
    contract_months: int = int(inputs["contract_months"])

    # --- Cost Buckets ---
    training_cost_total: float = (
        training_hours_per_person * hourly_rate_staff * num_staff_trained
    )

    license_cost_total: float = license_cost_monthly * num_seats * contract_months

    infrastructure_total: float = infrastructure_monthly * contract_months

    it_overhead_total: float = (
        internal_it_hours_monthly * hourly_rate_staff * contract_months
    )

    implementation_cost: float = implementation_cost_once

    # --- Monthly Recurring (single month) ---
    monthly_recurring: float = (
        license_cost_monthly * num_seats
        + infrastructure_monthly
        + internal_it_hours_monthly * hourly_rate_staff
    )

    # --- Grand Total ---
    grand_total_tco: float = (
        implementation_cost
        + training_cost_total
        + license_cost_total
        + infrastructure_total
        + it_overhead_total
    )

    # --- Month-by-Month Cumulative Breakdown ---
    # Month 1 = implementation + training + one month recurring
    # Month N (N > 1) = cumulative month N-1 + monthly_recurring
    monthly_breakdown: dict[int, float] = {}
    for month in range(1, contract_months + 1):
        if month == 1:
            monthly_breakdown[month] = (
                implementation_cost + training_cost_total + monthly_recurring
            )
        else:
            monthly_breakdown[month] = monthly_breakdown[month - 1] + monthly_recurring

    # --- Cost Breakdown by Bucket (for charting / reporting) ---
    cost_buckets: dict[str, float] = {
        "Implementation (One-Time)": implementation_cost,
        "Training (One-Time)": training_cost_total,
        "License Fees": license_cost_total,
        "Infrastructure": infrastructure_total,
        "IT Overhead": it_overhead_total,
    }

    # --- Per-Seat Analysis ---
    cost_per_seat_total: float = grand_total_tco / num_seats if num_seats > 0 else 0.0
    cost_per_seat_monthly: float = (
        grand_total_tco / (num_seats * contract_months)
        if num_seats > 0 and contract_months > 0
        else 0.0
    )

    return {
        # Raw inputs echoed back for traceability
        "license_cost_monthly": license_cost_monthly,
        "num_seats": num_seats,
        "implementation_cost_once": implementation_cost_once,
        "training_hours_per_person": training_hours_per_person,
        "hourly_rate_staff": hourly_rate_staff,
        "num_staff_trained": num_staff_trained,
        "infrastructure_monthly": infrastructure_monthly,
        "internal_it_hours_monthly": internal_it_hours_monthly,
        "contract_months": contract_months,
        # Computed cost buckets
        "implementation_cost": implementation_cost,
        "training_cost_total": training_cost_total,
        "license_cost_total": license_cost_total,
        "infrastructure_total": infrastructure_total,
        "it_overhead_total": it_overhead_total,
        # Aggregates
        "monthly_recurring": monthly_recurring,
        "grand_total_tco": grand_total_tco,
        # Breakdowns
        "monthly_breakdown": monthly_breakdown,
        "cost_buckets": cost_buckets,
        # Per-seat metrics
        "cost_per_seat_total": cost_per_seat_total,
        "cost_per_seat_monthly": cost_per_seat_monthly,
    }


def build_monthly_cost_series(inputs: dict[str, Any], months: int) -> list[float]:
    """
    Build a cumulative cost series over a given number of months.

    The series has length ``months + 1``:
      - Index 0  : implementation_cost_once (pre-go-live / month 0 spend)
      - Index 1  : index 0 + training_cost_total + monthly_recurring
                   (training is front-loaded into month 1)
      - Index N  : index N-1 + monthly_recurring  (N > 1)

    Parameters
    ----------
    inputs : dict
        Same schema as ``calculate_tco``.  ``contract_months`` is ignored;
        the ``months`` argument controls series length instead.
    months : int
        Number of months to project (resulting list has months + 1 elements).

    Returns
    -------
    list[float]
        Cumulative cost at each point in time from month 0 through month N.
    """
    license_cost_monthly: float = float(inputs["license_cost_monthly"])
    num_seats: int = int(inputs["num_seats"])
    implementation_cost_once: float = float(inputs["implementation_cost_once"])
    training_hours_per_person: float = float(inputs["training_hours_per_person"])
    hourly_rate_staff: float = float(inputs["hourly_rate_staff"])
    num_staff_trained: int = int(inputs["num_staff_trained"])
    infrastructure_monthly: float = float(inputs["infrastructure_monthly"])
    internal_it_hours_monthly: float = float(inputs["internal_it_hours_monthly"])

    training_cost_total: float = (
        training_hours_per_person * hourly_rate_staff * num_staff_trained
    )

    monthly_recurring: float = (
        license_cost_monthly * num_seats
        + infrastructure_monthly
        + internal_it_hours_monthly * hourly_rate_staff
    )

    series: list[float] = [0.0] * (months + 1)

    # Index 0: implementation cost only (pre-launch spend)
    series[0] = implementation_cost_once

    for i in range(1, months + 1):
        if i == 1:
            # Month 1 front-loads all training
            series[i] = series[i - 1] + training_cost_total + monthly_recurring
        else:
            series[i] = series[i - 1] + monthly_recurring

    return series


if __name__ == "__main__":
    sample_inputs: dict[str, Any] = {
        "license_cost_monthly": 50.0,
        "num_seats": 25,
        "implementation_cost_once": 15000.0,
        "training_hours_per_person": 8.0,
        "hourly_rate_staff": 75.0,
        "num_staff_trained": 25,
        "infrastructure_monthly": 500.0,
        "internal_it_hours_monthly": 10.0,
        "contract_months": 12,
    }

    result = calculate_tco(sample_inputs)

    print("=== TCO Summary ===")
    print(f"Grand Total TCO        : ${result['grand_total_tco']:>12,.2f}")
    print(f"Monthly Recurring      : ${result['monthly_recurring']:>12,.2f}")
    print(f"Implementation (1x)    : ${result['implementation_cost']:>12,.2f}")
    print(f"Training (1x)          : ${result['training_cost_total']:>12,.2f}")
    print(f"License Fees (total)   : ${result['license_cost_total']:>12,.2f}")
    print(f"Infrastructure (total) : ${result['infrastructure_total']:>12,.2f}")
    print(f"IT Overhead (total)    : ${result['it_overhead_total']:>12,.2f}")
    print(f"Cost / Seat / Month    : ${result['cost_per_seat_monthly']:>12,.2f}")

    print("\n=== Monthly Cumulative Breakdown ===")
    for month, cumulative in result["monthly_breakdown"].items():
        print(f"  Month {month:>2}: ${cumulative:>12,.2f}")

    print("\n=== Cost Series (build_monthly_cost_series, 24 months) ===")
    series = build_monthly_cost_series(sample_inputs, 24)
    for idx, val in enumerate(series):
        print(f"  Month {idx:>2}: ${val:>12,.2f}")