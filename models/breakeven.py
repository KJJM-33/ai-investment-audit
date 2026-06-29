from typing import Optional


def find_breakeven(
    cost_series: list[float],
    savings_series: list[float]
) -> dict:
    """
    Find the first month where cumulative savings meet or exceed cumulative costs.

    Both series are assumed to be cumulative values. They must be the same length.
    Month indexing follows whatever convention is passed in (0-based or 1-based);
    the returned breakeven_month is the raw index value from the iteration.

    Parameters
    ----------
    cost_series : list[float]
        Cumulative costs at each time period (month 0 or 1 through N).
    savings_series : list[float]
        Cumulative savings at each time period (month 0 or 1 through N).

    Returns
    -------
    dict with keys:
        breakeven_month       : int | None
        breakeven_achieved    : bool
        months_evaluated      : int
        cost_at_breakeven     : float | None
        savings_at_breakeven  : float | None
    """
    if len(cost_series) != len(savings_series):
        raise ValueError(
            f"cost_series length ({len(cost_series)}) must equal "
            f"savings_series length ({len(savings_series)})."
        )

    months_evaluated: int = len(cost_series)
    breakeven_month: Optional[int] = None
    breakeven_achieved: bool = False
    cost_at_breakeven: Optional[float] = None
    savings_at_breakeven: Optional[float] = None

    for i in range(months_evaluated):
        cost: float = cost_series[i]
        saving: float = savings_series[i]

        if saving >= cost:
            breakeven_month = i
            breakeven_achieved = True
            cost_at_breakeven = cost
            savings_at_breakeven = saving
            break

    return {
        "breakeven_month": breakeven_month,
        "breakeven_achieved": breakeven_achieved,
        "months_evaluated": months_evaluated,
        "cost_at_breakeven": cost_at_breakeven,
        "savings_at_breakeven": savings_at_breakeven,
    }


def interpolate_breakeven_month(
    cost_series: list[float],
    savings_series: list[float],
    start_index: int = 1,
) -> Optional[float]:
    """
    Return a fractional month estimate of when the crossover actually occurs,
    using linear interpolation between the two periods that straddle the break-even.

    Parameters
    ----------
    cost_series : list[float]
        Cumulative costs indexed from start_index.
    savings_series : list[float]
        Cumulative savings indexed from start_index.
    start_index : int
        The integer month label of the first element (default 1).

    Returns
    -------
    float | None
        Fractional month at which savings == costs, or None if never achieved.
    """
    if len(cost_series) != len(savings_series):
        raise ValueError(
            f"cost_series length ({len(cost_series)}) must equal "
            f"savings_series length ({len(savings_series)})."
        )

    n: int = len(cost_series)

    for i in range(n):
        month_label: int = start_index + i
        cost: float = cost_series[i]
        saving: float = savings_series[i]

        if saving >= cost:
            if i == 0:
                return float(month_label)

            prev_cost: float = cost_series[i - 1]
            prev_saving: float = savings_series[i - 1]

            gap_prev: float = prev_cost - prev_saving
            gap_curr: float = cost - saving

            denominator: float = gap_prev - gap_curr
            if denominator == 0.0:
                return float(month_label)

            fraction: float = gap_prev / denominator
            return float(month_label - 1) + fraction

    return None


def build_cumulative_series(
    monthly_costs: list[float],
    monthly_savings: list[float],
) -> tuple[list[float], list[float]]:
    """
    Convert per-period (monthly) cost and saving flows into cumulative series.

    Parameters
    ----------
    monthly_costs : list[float]
        Cost incurred in each month (not cumulative).
    monthly_savings : list[float]
        Savings realised in each month (not cumulative).

    Returns
    -------
    tuple[list[float], list[float]]
        (cumulative_costs, cumulative_savings) — same length as inputs.
    """
    if len(monthly_costs) != len(monthly_savings):
        raise ValueError(
            f"monthly_costs length ({len(monthly_costs)}) must equal "
            f"monthly_savings length ({len(monthly_savings)})."
        )

    cumulative_costs: list[float] = []
    cumulative_savings: list[float] = []
    running_cost: float = 0.0
    running_saving: float = 0.0

    for cost, saving in zip(monthly_costs, monthly_savings):
        running_cost += cost
        running_saving += saving
        cumulative_costs.append(running_cost)
        cumulative_savings.append(running_saving)

    return cumulative_costs, cumulative_savings


if __name__ == "__main__":
    monthly_costs_example: list[float] = [
        5000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000
    ]
    monthly_savings_example: list[float] = [
        0, 500, 800, 1200, 1500, 1800, 2000, 2200, 2400, 2600, 2800, 3000
    ]

    cum_costs, cum_savings = build_cumulative_series(
        monthly_costs_example, monthly_savings_example
    )

    print("Month | Cum Costs | Cum Savings | Net")
    print("-" * 45)
    for idx, (c, s) in enumerate(zip(cum_costs, cum_savings), start=1):
        net: float = s - c
        marker: str = " <-- breakeven" if s >= c and (idx == 1 or cum_savings[idx - 2] < cum_costs[idx - 2]) else ""
        print(f"  {idx:>2}  | {c:>9.2f} | {s:>11.2f} | {net:>8.2f}{marker}")

    result: dict = find_breakeven(cum_costs, cum_savings)
    print(f"\nBreak-even result: {result}")

    fractional: Optional[float] = interpolate_breakeven_month(cum_costs, cum_savings, start_index=1)
    print(f"Interpolated break-even month: {fractional:.2f}" if fractional is not None else "No break-even within series.")