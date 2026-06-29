"""
PDF export for the AI Investment Audit Framework.

Builds a one-page executive PDF (fpdf2) summarising TCO, ROI, break-even and the
kill-criteria verdict. Optionally prefixes a Claude-generated 3-paragraph
executive narrative.

The narrative call is the only paid step and is OPT-IN: it runs only when
``with_narrative=True`` AND an ``ANTHROPIC_API_KEY`` is available. With no key
(or with_narrative=False) the report falls back to a deterministic narrative
built from the numbers, so the module always produces a PDF offline.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from fpdf import FPDF

load_dotenv(Path.home() / "Claude" / ".env")

NARRATIVE_MODEL = "claude-haiku-4-5-20251001"


# ── Text sanitisation ───────────────────────────────────────────────────────
# fpdf2 core fonts are latin-1; replace common non-latin-1 glyphs the app uses.
_REPLACEMENTS = {
    "£": "GBP ",
    "—": "-",
    "–": "-",
    "•": "-",
    "✓": "[OK]",
    "⚠": "[!]",
    "🛑": "[KILL]",
    "✅": "[PASS]",
    "≈": "~",
    "…": "...",
    "“": '"', "”": '"', "‘": "'", "’": "'",
}


def _latin1(text: str) -> str:
    for bad, good in _REPLACEMENTS.items():
        text = text.replace(bad, good)
    return text.encode("latin-1", "replace").decode("latin-1")


# ── Narrative ────────────────────────────────────────────────────────────────

def _fallback_narrative(ctx: dict) -> str:
    """Deterministic 3-paragraph summary used when the Claude API is unavailable."""
    verdict = "should be KILLED or re-scoped" if ctx["killed"] else "passes the kill criteria"
    be = (f"around month {ctx['breakeven_month']:.1f}"
          if ctx.get("breakeven_month") is not None else "not within the evaluation window")
    roi = ctx["roi_p50_pct"]
    p1 = (f"Over a {ctx['contract_months']}-month evaluation of {ctx['tool_name']} across "
          f"{ctx['num_seats']} seats, total cost of ownership is GBP {ctx['tco']:,.0f}, "
          f"with GBP {ctx['monthly_recurring']:,.0f} of monthly recurring cost. The central "
          f"(P50) estimate of annual time-savings value is GBP {ctx['savings_p50']:,.0f}, "
          f"ranging from GBP {ctx['savings_p10']:,.0f} (conservative) to "
          f"GBP {ctx['savings_p90']:,.0f} (optimistic).")
    p2 = (f"On the central case the investment delivers a net return of "
          f"GBP {ctx['net_p50']:,.0f} over the period, a {roi:+.1f}% ROI, breaking even {be}. "
          f"Cost is dominated by the largest bucket, {ctx['top_bucket']}.")
    p3 = (f"On the current inputs this investment {verdict}. "
          + ("Review the flagged criteria before committing spend."
             if ctx["killed"] else
             "Treat the P10 case as the downside guardrail and revisit if realised "
             "savings track below it."))
    return "\n\n".join([p1, p2, p3])


def generate_narrative(ctx: dict, with_narrative: bool = True) -> str:
    """Return a 3-paragraph executive narrative.

    Calls Claude (``claude-haiku-4-5-20251001``) when with_narrative is True and a
    key is present; otherwise returns the deterministic fallback. Any API error
    degrades gracefully to the fallback so PDF generation never fails on narrative.
    """
    if not with_narrative or not os.environ.get("ANTHROPIC_API_KEY"):
        return _fallback_narrative(ctx)
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        facts = (
            f"Tool: {ctx['tool_name']}\n"
            f"Evaluation period: {ctx['contract_months']} months, {ctx['num_seats']} seats\n"
            f"Total cost of ownership: GBP {ctx['tco']:,.0f}\n"
            f"Monthly recurring cost: GBP {ctx['monthly_recurring']:,.0f}\n"
            f"Annual savings P10/P50/P90: GBP {ctx['savings_p10']:,.0f} / "
            f"{ctx['savings_p50']:,.0f} / {ctx['savings_p90']:,.0f}\n"
            f"Net ROI over period (P50): GBP {ctx['net_p50']:,.0f} ({ctx['roi_p50_pct']:+.1f}%)\n"
            f"Break-even: {('month ' + format(ctx['breakeven_month'], '.1f')) if ctx.get('breakeven_month') is not None else 'not in window'}\n"
            f"Largest cost bucket: {ctx['top_bucket']}\n"
            f"Kill-criteria verdict: {'KILL' if ctx['killed'] else 'PASS'}\n"
            f"Flags: {ctx.get('flags_text') or 'none'}"
        )
        msg = client.messages.create(
            model=NARRATIVE_MODEL,
            max_tokens=600,
            system=(
                "You are a finance director writing the executive summary of an AI/automation "
                "investment audit. Write exactly three short paragraphs, plain prose, no headings "
                "or bullets. Paragraph 1: the numbers and what the tool costs vs saves. "
                "Paragraph 2: ROI and break-even read. Paragraph 3: a clear recommendation tied "
                "to the kill-criteria verdict. Use GBP. Be direct and decision-useful."
            ),
            messages=[{"role": "user", "content": f"Audit data:\n{facts}"}],
        )
        return msg.content[0].text.strip()
    except Exception:
        return _fallback_narrative(ctx)


# ── PDF ──────────────────────────────────────────────────────────────────────

def build_pdf(ctx: dict, narrative: str) -> bytes:
    """Render the audit to PDF bytes."""
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, _latin1(f"AI Investment Audit - {ctx['tool_name']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(120, 120, 120)
    pdf.cell(0, 6, _latin1(
        f"{ctx['contract_months']}-month evaluation - {ctx['num_seats']} seats - "
        f"{ctx['confidence_level']} confidence"),
        new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    # Verdict banner
    pdf.set_font("Helvetica", "B", 12)
    if ctx["killed"]:
        pdf.set_text_color(190, 30, 30)
        pdf.cell(0, 8, _latin1(f"[KILL] {len(ctx.get('flags', []))} criterion(s) tripped"),
                 new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_text_color(20, 130, 60)
        pdf.cell(0, 8, _latin1("[PASS] No kill criteria tripped"),
                 new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)

    # Executive narrative
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "Executive Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, _latin1(narrative))
    pdf.ln(3)

    # Key metrics table
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "Key Metrics", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    be_text = (f"Month {ctx['breakeven_month']:.1f}"
               if ctx.get("breakeven_month") is not None else "Not in window")
    rows = [
        ("Total Cost of Ownership", f"GBP {ctx['tco']:,.0f}"),
        ("Monthly Recurring", f"GBP {ctx['monthly_recurring']:,.0f}"),
        ("Annual Savings (P50)", f"GBP {ctx['savings_p50']:,.0f}"),
        ("Annual Savings Range (P10-P90)",
         f"GBP {ctx['savings_p10']:,.0f} - GBP {ctx['savings_p90']:,.0f}"),
        ("Net ROI over period (P50)", f"GBP {ctx['net_p50']:,.0f}"),
        ("ROI %", f"{ctx['roi_p50_pct']:+.1f}%"),
        ("Break-even", be_text),
        ("Largest cost bucket", ctx["top_bucket"]),
    ]
    for label, value in rows:
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(95, 6, _latin1(label), border="B")
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, _latin1(value), border="B", new_x="LMARGIN", new_y="NEXT")

    # Flags detail
    if ctx.get("flags"):
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 7, "Kill Criteria Tripped", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for flag in ctx["flags"]:
            pdf.multi_cell(0, 5, _latin1(f"- {flag['criterion']}: {flag['detail']}"))

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(150, 150, 150)
    pdf.multi_cell(0, 4, _latin1(
        "Generated by the AI Investment Audit Framework. Figures are model estimates "
        "based on the inputs provided; validate assumptions before committing spend."))

    out = pdf.output()
    return bytes(out)


def build_report(ctx: dict, with_narrative: bool = True) -> bytes:
    """Convenience: generate the narrative then render the PDF."""
    narrative = generate_narrative(ctx, with_narrative=with_narrative)
    return build_pdf(ctx, narrative)
