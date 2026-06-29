"""
Kill-criteria model for the AI Investment Audit framework.

Evaluates a modelled investment against a set of "kill" thresholds — conditions
that should stop an AI/automation purchase regardless of how attractive it looks
elsewhere. Returns a structured verdict that main.py renders in the
"Kill Criteria" section.

Default thresholds:
  - Negative ROI at P50 over the evaluation period
  - Break-even beyond `breakeven_threshold_months` (default 36), or never achieved
  - Cost overrun > `overrun_threshold_pct` of an (optional) approved budget
"""
from typing import Any, Optional


def evaluate_kill_criteria(
    tco: dict[str, Any],
    savings: dict[str, Any],
    breakeven: dict[str, Any],
    budget: Optional[float] = None,
    breakeven_threshold_months: float = 36.0,
    overrun_threshold_pct: float = 20.0,
) -> dict[str, Any]:
    """
    Evaluate kill criteria against modelled cost, savings and break-even results.

    Args:
        tco: Output of cost_model.calculate_tco (uses grand_total_tco, contract_months).
        savings: Output of time_model.calculate_time_savings (uses p50_annual_value).
        breakeven: Output of breakeven.find_breakeven (uses breakeven_month /
            breakeven_achieved). A fractional month from interpolate_breakeven_month
            may be supplied via breakeven["breakeven_month"] instead.
        budget: Optional approved budget (£). If None, the cost-overrun criterion
            is skipped (cannot assess overrun without a budget).
        breakeven_threshold_months: Break-even later than this many months trips
            the criterion. Defaults to 36.
        overrun_threshold_pct: TCO exceeding budget by more than this percentage
            trips the criterion. Defaults to 20%.

    Returns:
        dict with:
          - killed: bool — True if any criterion is tripped
          - flags: list of {criterion, detail} for each tripped criterion
          - metrics: {roi_p50_pct, net_p50, breakeven_month, cost_overrun_pct}
    """
    contract_months = tco.get("contract_months", 12) or 12
    grand_total_tco = float(tco.get("grand_total_tco", 0.0) or 0.0)

    # ── ROI at P50 over the evaluation horizon (matches main.py summary) ──
    p50_annual_value = float(savings.get("p50_annual_value", 0.0) or 0.0)
    net_p50 = p50_annual_value * (contract_months / 12.0) - grand_total_tco
    roi_p50_pct = (net_p50 / grand_total_tco * 100.0) if grand_total_tco > 0 else 0.0

    # ── Break-even timing ──
    be_month = breakeven.get("breakeven_month")
    be_achieved = breakeven.get("breakeven_achieved", be_month is not None)

    # ── Cost overrun vs approved budget ──
    cost_overrun_pct: Optional[float] = None
    if budget is not None and budget > 0:
        cost_overrun_pct = (grand_total_tco - budget) / budget * 100.0

    flags: list[dict[str, str]] = []

    if grand_total_tco > 0 and net_p50 < 0:
        flags.append({
            "criterion": "Negative ROI at P50",
            "detail": (
                f"Net P50 value is £{net_p50:,.0f} over {contract_months} months "
                f"(ROI {roi_p50_pct:+.1f}%). Savings do not recover the TCO."
            ),
        })

    if not be_achieved or be_month is None:
        flags.append({
            "criterion": "Break-even never achieved",
            "detail": (
                f"Break-even is not reached within the {contract_months}-month "
                f"evaluation window."
            ),
        })
    elif be_month > breakeven_threshold_months:
        flags.append({
            "criterion": f"Break-even beyond {breakeven_threshold_months:.0f} months",
            "detail": (
                f"Break-even occurs at month {be_month:.1f}, later than the "
                f"{breakeven_threshold_months:.0f}-month threshold."
            ),
        })

    if cost_overrun_pct is not None and cost_overrun_pct > overrun_threshold_pct:
        flags.append({
            "criterion": f"Cost overrun > {overrun_threshold_pct:.0f}% of budget",
            "detail": (
                f"TCO of £{grand_total_tco:,.0f} exceeds the £{budget:,.0f} budget "
                f"by {cost_overrun_pct:+.1f}%."
            ),
        })

    return {
        "killed": len(flags) > 0,
        "flags": flags,
        "metrics": {
            "roi_p50_pct": round(roi_p50_pct, 1),
            "net_p50": round(net_p50, 2),
            "breakeven_month": be_month,
            "cost_overrun_pct": round(cost_overrun_pct, 1) if cost_overrun_pct is not None else None,
        },
    }


if __name__ == "__main__":
    # Smoke test with a deliberately bad investment (should be killed).
    sample_tco = {"grand_total_tco": 100_000.0, "contract_months": 24}
    sample_savings = {"p50_annual_value": 20_000.0}
    sample_breakeven = {"breakeven_month": None, "breakeven_achieved": False}
    verdict = evaluate_kill_criteria(
        sample_tco, sample_savings, sample_breakeven, budget=70_000.0
    )
    print("killed:", verdict["killed"])
    for f in verdict["flags"]:
        print(f" - {f['criterion']}: {f['detail']}")
    print("metrics:", verdict["metrics"])
