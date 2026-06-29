# AI Investment Audit Framework

---

## Constraint → KPI → Build (Audit: 2026-06-22)

**Binding constraint:** Framing. The tool is technically the most complete in the portfolio (full Streamlit app, working models, clean architecture). But it is currently framed for the wrong person.

The target user in Section 2 is "FP&A analyst or finance manager evaluating SaaS/AI tool procurement." That person does the analysis but rarely has budget authority. The CFO or Finance Director who approves the purchase needs to see a one-page investment memo with a clear recommendation ("invest / don't invest / invest but with these kill criteria"). The Streamlit app is the production engine for that memo. The PDF memo IS the product.

Market context: Deloitte Q4 2025 CFO Signals found 54% of CFOs say integrating AI agents will be a transformation priority, and 87% believe AI will be very important to finance in 2026. These CFOs are being asked to make procurement decisions with incomplete data and vendor-supplied ROI claims that often don't hold up. *This tool exists for that exact problem.*

**The right KPI:** Can a finance director, handed the one-page PDF output from this tool, make a faster and more defensible procurement decision than without it? Kill criteria for the project itself: if you cannot get a real finance director to say *"I would have used this before approving our Copilot rollout,"* the positioning needs to change.

**Vanity metric to reject:** "Streamlit renders without errors." That is a quality check. It is not evidence the tool solves a real problem.

**Build next (in order):**
1. Wire kill criteria module (`models/kill_criteria_model.py`) to `main.py` — this is the product's differentiator. No other tool in this space explicitly says "here is the threshold where you pull the plug." It is the unfair advantage.
2. Build one-page PDF export: Claude-generated executive summary (recommendation: go / no-go / conditional), top 3 risks, break-even month, kill criteria thresholds. One page. CFO-ready language.
3. Rename the product. "AI Investment Audit" describes the mechanism. Proposed: *"AI Tool Investment Case Builder"* — describes what the buyer gets, not how it works.

**Do not add new model complexity until kill criteria is wired and the PDF export exists. The PDF is the product.**

---

## Section 1 — Purpose

This tool provides a structured, repeatable framework for evaluating whether an AI or automation tool is worth adopting. Rather than relying on vendor-supplied ROI claims, this audit walks through four core financial disciplines:

- **Total Cost of Ownership (TCO):** License fees, implementation costs, training hours, infrastructure overhead, and ongoing maintenance — all surfaced in one place and projected across a configurable time horizon.
- **Time Savings with Confidence Intervals:** Expected productivity gains modeled at pessimistic, base, and optimistic scenarios. Outputs include annualized hours saved and dollar-equivalent value, each with explicit uncertainty bounds so decision-makers understand the range of outcomes, not just the headline number.
- **Break-Even Timeline:** A month-by-month chart showing the cumulative cost curve against cumulative benefit accrual. Identifies the earliest realistic break-even month and the latest plausible break-even month based on the confidence interval spread.
- **Kill Criteria Tracker:** Predefined thresholds — adoption rate floors, minimum hours-saved targets, budget overrun triggers — that signal when a tool should be discontinued. Forces the team to define exit conditions before committing, not after sunk costs accumulate.

The output is a structured audit report exportable as a PDF, accompanied by a plain-language narrative summary generated via the Claude API.

---

## Section 2 — Target User

**Primary:** FP&A analyst or finance manager responsible for evaluating SaaS or AI tool procurement decisions.

**Typical evaluation contexts:**
- Microsoft Copilot rollout across a finance team
- Claude API integration for document processing or reporting automation
- Third-party automation vendor claiming productivity improvements
- Internal build-vs-buy decision for a workflow tool

**What this user needs:**
- A defensible, auditable methodology they can present to a CFO or VP Finance
- Sensitivity analysis that does not require a custom Excel model each time
- Documentation they can archive as evidence of due diligence
- A template reusable across multiple tool evaluations without rebuilding from scratch

This tool is not designed for IT procurement or engineering leads — it is built around the financial metrics that FP&A cares about: payback period, cost per hour saved, risk-adjusted NPV equivalent, and clear go/no-go thresholds.

---

## Section 3 — Architecture

The codebase is organized into four layers with strict separation of concerns:

```
~/Claude/ai-investment-audit/
├── app.py                      # Orchestrator — assembles all layers into the Streamlit app
├── models/                     # Pure calculation layer — no UI, no I/O, fully testable
│   ├── __init__.py
│   ├── cost_model.py           # TCO: license, training, infra, maintenance calculations
│   ├── time_savings_model.py   # Confidence interval modeling for hours saved
│   ├── break_even_model.py     # Month-by-month cumulative cost vs. benefit projection
│   └── kill_criteria_model.py  # Threshold evaluation logic and kill signal detection
├── components/                 # Streamlit UI layer — each file is one app section
│   ├── __init__.py
│   ├── inputs.py               # Sidebar and form inputs with validation
│   ├── tco_section.py          # TCO breakdown display and waterfall chart
│   ├── savings_section.py      # Time savings display with confidence band chart
│   ├── breakeven_section.py    # Break-even timeline chart (Plotly)
│   └── kill_criteria_section.py# Kill criteria table and status indicators
└── utils/                      # Cross-cutting utilities
    ├── __init__.py
    ├── pdf_export.py           # ReportLab-based PDF report generation
    └── claude_narrative.py     # Anthropic SDK calls to generate plain-language summaries
```

**Data flow:**
1. `app.py` collects user inputs via `components/inputs.py`
2. Inputs are passed as typed dataclasses to the `models/` layer for calculation
3. Results are returned as plain Python objects (no Streamlit dependency in models)
4. `components/` sections render results using Streamlit and Plotly
5. `utils/claude_narrative.py` receives the structured results dict and returns a 3–5 sentence executive summary
6. `utils/pdf_export.py` assembles all sections into a downloadable PDF

This architecture ensures the calculation logic is independently testable and the UI can be swapped or extended without touching the financial models.

---

## Section 4 — How to Run

**Prerequisites:**
- conda `base` environment active with required packages installed
- `.env` file at `~/Claude/ai-investment-audit/.env` containing `ANTHROPIC_API_KEY=your_key_here`

**Install dependencies (first time only):**
```bash
cd ~/Claude/ai-investment-audit
conda run -n base pip install -r requirements.txt
```

**Run the application:**
```bash
cd ~/Claude/ai-investment-audit
conda run -n base python -m streamlit run app.py
```

**Access:** Streamlit will open at `http://localhost:8501` by default.

**PDF export:** Use the "Export Report" button in the app. The PDF will be saved to `~/Claude/ai-investment-audit/exports/` and also offered as a browser download.

**Environment variables:** The app uses `python-dotenv` to load `.env` automatically. The Claude narrative feature degrades gracefully — if `ANTHROPIC_API_KEY` is missing, the narrative section is skipped and a warning is displayed rather than crashing.

---

## Section 5 — Portfolio Note

This project is intentionally designed as a **reusable consulting template** and **Management Accountant / FP&A interview artifact**.

**As a consulting template:**
The inputs, thresholds, and output format are generic enough to apply to any AI or SaaS tool evaluation. A consultant can fork this repo, update the default values for a client's context, and produce a branded PDF audit report within a single session. The separation between models and UI means the financial logic can be extracted into a standalone module and embedded in other projects.

**As a Management Accountant / FP&A interview artifact:**
This tool demonstrates applied financial modeling skills (TCO, payback period, sensitivity analysis), comfort with uncertainty quantification (confidence intervals, scenario modeling), and the ability to operationalize kill criteria — a discipline rarely formalized in practice but consistently valued by finance leadership. The codebase itself signals Python proficiency and systems thinking beyond spreadsheet work.

**Relationship to broader portfolio:**
- Audience overlap with the Excel Audit Tool project (FP&A analysts, accountants, finance managers)
- Output reports and walkthroughs are suitable source material for the Video Automation pipeline
- Demonstrates that AI tooling evaluations can themselves be systematic, auditable, and repeatable — not just vendor demos and gut feel