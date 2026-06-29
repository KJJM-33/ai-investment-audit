"""
AI Investment Audit Framework — main.py
Streamlit app to model AI/automation tool ROI, TCO, and break-even timing.
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
from models.cost_model import calculate_tco, build_monthly_cost_series
from models.time_model import calculate_time_savings, build_monthly_savings_series
from models.breakeven import find_breakeven, interpolate_breakeven_month
from models.kill_criteria import evaluate_kill_criteria
from export.pdf_report import build_report

st.set_page_config(
    page_title="AI Investment Audit",
    page_icon="🤖",
    layout="wide",
)

# ── Styles ────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
[data-testid="stMetricValue"] { font-size: 1.6rem; }
[data-testid="stMetricLabel"] { font-size: 0.75rem; color: #9ca3af; }
.section-header {
    font-size: 0.75rem; font-weight: 600; color: #6b7280;
    text-transform: uppercase; letter-spacing: 0.05em;
    margin-bottom: 0.5rem; margin-top: 1.5rem;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar — Inputs ──────────────────────────────────────────────────────────

with st.sidebar:
    st.title("⚙️ Inputs")

    st.markdown('<p class="section-header">Tool Details</p>', unsafe_allow_html=True)
    tool_name = st.text_input("Tool / Vendor name", value="New AI Tool")
    contract_months = st.slider("Evaluation period (months)", 6, 60, 24)

    st.markdown('<p class="section-header">Cost Inputs</p>', unsafe_allow_html=True)
    license_cost_monthly = st.number_input("License cost / seat / month (£)", 0.0, 10000.0, 50.0, step=5.0)
    num_seats = st.number_input("Number of seats / users", 1, 5000, 25, step=1)
    implementation_cost_once = st.number_input("One-time implementation cost (£)", 0.0, 500000.0, 15000.0, step=1000.0)
    training_hours_per_person = st.number_input("Training hours per person", 0.0, 200.0, 8.0, step=1.0)
    num_staff_trained = st.number_input("Staff to train", 1, 5000, 25, step=1)
    hourly_rate_staff = st.number_input("Blended staff hourly rate (£)", 1.0, 500.0, 50.0, step=5.0)
    infrastructure_monthly = st.number_input("Monthly infrastructure cost (£)", 0.0, 50000.0, 500.0, step=100.0)
    internal_it_hours_monthly = st.number_input("Internal IT support hours / month", 0.0, 200.0, 10.0, step=1.0)

    st.markdown('<p class="section-header">Kill Criteria</p>', unsafe_allow_html=True)
    approved_budget = st.number_input(
        "Approved budget (£, 0 = none)", 0.0, 5_000_000.0, 0.0, step=1000.0,
        help="If set, TCO exceeding this by >20% trips the cost-overrun kill criterion.")
    breakeven_kill_months = st.slider(
        "Break-even kill threshold (months)", 6, 60, 36,
        help="Break-even later than this many months trips a kill criterion.")

    st.markdown('<p class="section-header">Time Savings Inputs</p>', unsafe_allow_html=True)
    hours_saved_weekly = st.number_input("Hours saved / person / week", 0.0, 40.0, 3.5, step=0.5)
    confidence_level = st.selectbox("Confidence level", ["low", "medium", "high"], index=1,
                                    help="How confident are you in the hours-saved estimate? Low = ±40%, Medium = ±20%, High = ±10%")
    num_users = st.number_input("Number of users (for savings)", 1, 5000, 25, step=1)
    hourly_rate_savings = st.number_input("Fully-loaded hourly rate for savings (£)", 1.0, 500.0, 50.0, step=5.0)

# ── Run models ────────────────────────────────────────────────────────────────

cost_inputs = {
    "license_cost_monthly": license_cost_monthly,
    "num_seats": num_seats,
    "implementation_cost_once": implementation_cost_once,
    "training_hours_per_person": training_hours_per_person,
    "hourly_rate_staff": hourly_rate_staff,
    "num_staff_trained": num_staff_trained,
    "infrastructure_monthly": infrastructure_monthly,
    "internal_it_hours_monthly": internal_it_hours_monthly,
    "contract_months": contract_months,
}

savings_inputs = {
    "hours_saved_per_person_weekly": hours_saved_weekly,
    "confidence_level": confidence_level,
    "num_users": num_users,
    "hourly_rate": hourly_rate_savings,
}

tco = calculate_tco(cost_inputs)
savings = calculate_time_savings(savings_inputs)

months = contract_months
cost_series = build_monthly_cost_series(cost_inputs, months)   # length months+1 (index 0=pre-launch)
savings_series = build_monthly_savings_series(savings_inputs, months)  # {p10, p50, p90} each length months

# Align: both to months 1..N (skip cost index 0)
cum_cost = cost_series[1:]                   # length = months
cum_savings_p50 = savings_series["p50"]      # length = months
cum_savings_p10 = savings_series["p10"]
cum_savings_p90 = savings_series["p90"]

be_p50 = find_breakeven(cum_cost, cum_savings_p50)
be_frac = interpolate_breakeven_month(cum_cost, cum_savings_p50, start_index=1)

kill_verdict = evaluate_kill_criteria(
    tco,
    savings,
    breakeven={"breakeven_month": be_frac, "breakeven_achieved": be_frac is not None},
    budget=approved_budget if approved_budget > 0 else None,
    breakeven_threshold_months=float(breakeven_kill_months),
)

# ── Page header ───────────────────────────────────────────────────────────────

st.title(f"🤖 AI Investment Audit — {tool_name}")
st.caption(f"{contract_months}-month evaluation · {num_seats} seats · {confidence_level} confidence")

# ── KPI row ───────────────────────────────────────────────────────────────────

c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.metric("Total Cost of Ownership", f"£{tco['grand_total_tco']:,.0f}")
with c2:
    st.metric("Monthly Recurring", f"£{tco['monthly_recurring']:,.0f}")
with c3:
    st.metric("Annual Savings (P50)", f"£{savings['p50_annual_value']:,.0f}")
with c4:
    st.metric("Annual Savings Range",
              f"£{savings['p10_annual_value']:,.0f}–£{savings['p90_annual_value']:,.0f}",
              help="P10 (conservative) to P90 (optimistic)")
with c5:
    if be_frac:
        st.metric("Break-even", f"Month {be_frac:.1f}",
                  delta="within window" if be_frac <= months else "beyond window",
                  delta_color="normal" if be_frac <= months else "inverse")
    else:
        st.metric("Break-even", "Not in window", delta="beyond window", delta_color="inverse")

st.divider()

# ── Kill Criteria ─────────────────────────────────────────────────────────────

st.markdown('<p class="section-header">Kill Criteria</p>', unsafe_allow_html=True)
if kill_verdict["killed"]:
    st.error(f"🛑 **KILL** — {len(kill_verdict['flags'])} criterion(s) tripped. "
             f"This investment should be stopped or re-scoped.")
    for flag in kill_verdict["flags"]:
        st.markdown(f"- **{flag['criterion']}** — {flag['detail']}")
else:
    st.success("✅ **PASS** — no kill criteria tripped on the current inputs.")
m = kill_verdict["metrics"]
overrun = m["cost_overrun_pct"]
st.caption(
    f"ROI (P50 over period): {m['roi_p50_pct']:+.1f}% · "
    f"Break-even: {('month ' + format(m['breakeven_month'], '.1f')) if m['breakeven_month'] is not None else 'not in window'} · "
    f"Cost overrun: {(format(overrun, '+.1f') + '%') if overrun is not None else 'n/a (no budget set)'}"
)

st.divider()

# ── Main chart — cumulative cost vs savings ───────────────────────────────────

month_labels = list(range(1, months + 1))

fig = go.Figure()

# Cost curve
fig.add_trace(go.Scatter(
    x=month_labels, y=cum_cost,
    name="Cumulative Cost", line=dict(color="#f59e0b", width=2.5),
    hovertemplate="Month %{x}<br>Cost: £%{y:,.0f}<extra></extra>",
))

# P90 savings (optimistic)
fig.add_trace(go.Scatter(
    x=month_labels, y=cum_savings_p90,
    name="Savings P90 (optimistic)", line=dict(color="#22c55e", width=1, dash="dot"),
    hovertemplate="Month %{x}<br>Savings P90: £%{y:,.0f}<extra></extra>",
))

# P50 savings (central)
fig.add_trace(go.Scatter(
    x=month_labels, y=cum_savings_p50,
    name="Savings P50 (central)", line=dict(color="#22c55e", width=2.5),
    hovertemplate="Month %{x}<br>Savings P50: £%{y:,.0f}<extra></extra>",
))

# P10 savings (conservative) + shaded band
fig.add_trace(go.Scatter(
    x=month_labels + month_labels[::-1],
    y=cum_savings_p90 + cum_savings_p10[::-1],
    fill="toself",
    fillcolor="rgba(34,197,94,0.08)",
    line=dict(color="rgba(255,255,255,0)"),
    name="P10–P90 range",
    hoverinfo="skip",
))

fig.add_trace(go.Scatter(
    x=month_labels, y=cum_savings_p10,
    name="Savings P10 (conservative)", line=dict(color="#22c55e", width=1, dash="dot"),
    hovertemplate="Month %{x}<br>Savings P10: £%{y:,.0f}<extra></extra>",
))

# Break-even annotation
if be_frac and be_frac <= months:
    fig.add_vline(
        x=be_frac, line_dash="dash", line_color="rgba(255,255,255,0.3)", line_width=1.5,
    )
    fig.add_annotation(
        x=be_frac, y=max(max(cum_cost), max(cum_savings_p90)) * 0.95,
        text=f"Break-even<br>~month {be_frac:.1f}",
        showarrow=False, font=dict(color="#d1d5db", size=11),
        bgcolor="rgba(0,0,0,0.5)", bordercolor="rgba(255,255,255,0.1)", borderwidth=1,
    )

fig.update_layout(
    title=dict(text="Cumulative Cost vs. Savings", font=dict(size=15)),
    xaxis=dict(title="Month", showgrid=False, color="#6b7280"),
    yaxis=dict(title="£ Cumulative", tickformat=",.0f", showgrid=True,
               gridcolor="rgba(255,255,255,0.05)", color="#6b7280"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                font=dict(size=11)),
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#d1d5db"),
    height=400, margin=dict(l=60, r=20, t=60, b=40),
    hovermode="x unified",
)

st.plotly_chart(fig, use_container_width=True)

# ── Cost breakdown + ROI table ────────────────────────────────────────────────

col_left, col_right = st.columns([1, 1])

with col_left:
    st.markdown('<p class="section-header">Cost Breakdown</p>', unsafe_allow_html=True)

    buckets = tco["cost_buckets"]
    total = tco["grand_total_tco"]

    fig_pie = go.Figure(go.Pie(
        labels=list(buckets.keys()),
        values=list(buckets.values()),
        hole=0.55,
        marker=dict(colors=["#6366f1", "#f59e0b", "#3b82f6", "#14b8a6", "#8b5cf6"]),
        textinfo="label+percent",
        textfont=dict(size=10, color="#d1d5db"),
        hovertemplate="%{label}<br>£%{value:,.0f} (%{percent})<extra></extra>",
    ))
    fig_pie.update_layout(
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        height=280, margin=dict(l=0, r=0, t=10, b=0),
        annotations=[dict(text=f"£{total:,.0f}<br><span style='font-size:10px'>TCO</span>",
                          x=0.5, y=0.5, font_size=13, showarrow=False,
                          font_color="#d1d5db")],
    )
    st.plotly_chart(fig_pie, use_container_width=True)

    breakdown_rows = [
        {"Cost Bucket": k, "Total (£)": f"£{v:,.0f}", "% of TCO": f"{v/total*100:.1f}%"}
        for k, v in buckets.items()
    ]
    st.dataframe(pd.DataFrame(breakdown_rows), hide_index=True, use_container_width=True)

with col_right:
    st.markdown('<p class="section-header">ROI Summary</p>', unsafe_allow_html=True)

    net_p50 = savings["p50_annual_value"] * (months / 12) - tco["grand_total_tco"]
    roi_pct = (net_p50 / tco["grand_total_tco"] * 100) if tco["grand_total_tco"] > 0 else 0

    summary_rows = [
        ("Total Cost of Ownership", f"£{tco['grand_total_tco']:,.0f}"),
        ("Implementation (1×)", f"£{tco['implementation_cost']:,.0f}"),
        ("Training (1×)", f"£{tco['training_cost_total']:,.0f}"),
        ("Monthly Recurring", f"£{tco['monthly_recurring']:,.0f}"),
        ("Cost / Seat / Month", f"£{tco['cost_per_seat_monthly']:,.2f}"),
        ("─", "─"),
        ("Annual Savings P10 (conservative)", f"£{savings['p10_annual_value']:,.0f}"),
        ("Annual Savings P50 (central)", f"£{savings['p50_annual_value']:,.0f}"),
        ("Annual Savings P90 (optimistic)", f"£{savings['p90_annual_value']:,.0f}"),
        ("Annual Hours Saved P50", f"{savings['p50_annual_hours']:,.0f} hrs"),
        ("─", "─"),
        ("Net ROI (P50 over period)", f"£{net_p50:,.0f}"),
        ("ROI %", f"{roi_pct:+.1f}%"),
        ("Break-even month", f"Month {be_frac:.1f}" if be_frac else "Not in window"),
    ]

    df_summary = pd.DataFrame(summary_rows, columns=["Metric", "Value"])
    st.dataframe(df_summary, hide_index=True, use_container_width=True, height=400)

# ── Monthly detail table ──────────────────────────────────────────────────────

with st.expander("📋 Month-by-month detail"):
    rows = []
    for m in range(1, months + 1):
        net = cum_savings_p50[m - 1] - cum_cost[m - 1]
        rows.append({
            "Month": m,
            "Cum Cost (£)": round(cum_cost[m - 1]),
            "Cum Savings P50 (£)": round(cum_savings_p50[m - 1]),
            "Net (P50) (£)": round(net),
            "Status": "✓ ROI positive" if net >= 0 else "⚠ Cost exceeds savings",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

# ── PDF export ────────────────────────────────────────────────────────────────

st.divider()
st.markdown('<p class="section-header">Export</p>', unsafe_allow_html=True)

buckets = tco["cost_buckets"]
top_bucket = max(buckets, key=buckets.get) if buckets else "n/a"
pdf_ctx = {
    "tool_name": tool_name,
    "contract_months": contract_months,
    "num_seats": num_seats,
    "confidence_level": confidence_level,
    "tco": tco["grand_total_tco"],
    "monthly_recurring": tco["monthly_recurring"],
    "savings_p10": savings["p10_annual_value"],
    "savings_p50": savings["p50_annual_value"],
    "savings_p90": savings["p90_annual_value"],
    "net_p50": net_p50,
    "roi_p50_pct": roi_pct,
    "breakeven_month": be_frac,
    "top_bucket": top_bucket,
    "killed": kill_verdict["killed"],
    "flags": kill_verdict["flags"],
    "flags_text": "; ".join(f"{f['criterion']}: {f['detail']}" for f in kill_verdict["flags"]),
}

exp_col1, exp_col2 = st.columns([1, 2])
with exp_col1:
    use_narrative = st.checkbox(
        "Include AI narrative", value=False,
        help="Generates a Claude-written executive summary (claude-haiku-4-5-20251001). "
             "Requires ANTHROPIC_API_KEY and makes one paid API call. "
             "Off = deterministic summary built from the numbers, no API call.")
    if st.button("📄 Build PDF report", use_container_width=True):
        with st.spinner("Building report…"):
            st.session_state["audit_pdf"] = build_report(pdf_ctx, with_narrative=use_narrative)

with exp_col2:
    if st.session_state.get("audit_pdf"):
        safe_name = "".join(c if c.isalnum() else "_" for c in tool_name).strip("_") or "audit"
        st.download_button(
            "⬇️ Download PDF",
            data=st.session_state["audit_pdf"],
            file_name=f"ai_investment_audit_{safe_name}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
