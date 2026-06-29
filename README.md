# AI Investment Audit Framework

A working Streamlit tool for evaluating whether an AI or automation tool is worth adopting — built around the financial metrics FP&A cares about, not vendor-supplied ROI claims.

Designed for FP&A analysts and finance managers who need a defensible, auditable methodology to present to a CFO or VP Finance before committing budget.

## What it does

Fill in inputs (tool cost, seats, training time, expected hours saved) and get:

- **Total Cost of Ownership** — license, implementation, training, infrastructure, all projected over a configurable time horizon
- **Time Savings with confidence intervals** — P10 / P50 / P90 scenarios so decision-makers see the range, not just the headline number
- **Break-even timeline** — month-by-month chart showing when cumulative savings overtake cumulative cost
- **ROI summary table** — net ROI, ROI %, cost per seat per month, annual hours saved
- **Kill criteria verdict** — PASS/KILL against three predefined thresholds (negative ROI at P50, break-even beyond your chosen threshold, cost overrun >20% of approved budget), with per-flag reasons
- **PDF audit report** — downloadable report with verdict banner, key-metrics table and kill-criteria flags. Optional Claude-generated (`claude-haiku-4-5-20251001`) 3-paragraph executive summary, with a deterministic offline fallback so the report always builds without an API key

## Run

```bash
cd ~/Claude/accounting-automations/ai-investment-audit
conda run -n base pip install -r requirements.txt
conda run -n base streamlit run main.py
```

Opens at `http://localhost:8501`. No API key required — the app runs fully offline.

## Typical use cases

- Microsoft Copilot rollout across a finance team
- Claude API integration for document processing
- Any third-party automation vendor claiming productivity improvements
- Build-vs-buy decision for a workflow tool

## Part of

[accounting-automations](../) — public portfolio of finance automation tools by a CIMA management accountant.

## GitHub Topics

Suggested repository topics (set these on the GitHub repo once created):

`python` `finance` `accounting` `automation` `streamlit` `roi` `tco` `claude-api` `investment-appraisal`
