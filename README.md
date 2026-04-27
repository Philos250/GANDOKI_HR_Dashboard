# GANDOKI Airways — HR Business Intelligence Dashboard

A production-grade HR analytics web application built with **Python (Flask)** + **vanilla HTML/CSS/JS**. Built as a case study response for the GANDOKI Airways HR BI Analyst assessment.

---

## Quick Start

```bash
# 1. Navigate to the project
cd gandoki_hr

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py

# 4. Open your browser
open http://localhost:5050
```

That's it. No database setup, no build step, no environment variables.

---

## Project Structure

```
gandoki_hr/
├── app.py                  # Flask routes + application entry point
├── data_engine.py          # All data loading, cleaning, and analytics logic
├── requirements.txt
├── data/
│   └── GANDOKI_HR_Data.xlsx
├── templates/
│   ├── base.html           # Shared layout (sidebar, topbar, fonts)
│   ├── index.html          # Executive Summary dashboard
│   ├── workforce.html      # Workforce Analytics (headcount, engagement, absenteeism)
│   ├── risk.html           # Flight Risk Radar (predictive attrition model)
│   └── recruitment.html    # Recruitment Pipeline tracker
└── static/
    ├── css/main.css        # Full design system (dark theme, responsive)
    └── js/main.js          # Chart.js config + utility helpers
```

---

## Data Analysis Approach

### 1. Data Cleaning & Modeling
- **Employees**: Parsed hire/exit dates, computed `Tenure_Years` dynamically (active employees measured to April 2026 reference date; leavers measured to exit date)
- **Monthly Metrics**: Derived `Turnover_Rate` from departures/headcount ratio per month
- **Recruitment**: Computed `Days_Open` for all requisitions (closed = actual days; open = days to reference date)
- **Training**: Aggregated hours per employee to measure training investment
- **All sheets join on `Employee_ID`** — this is the primary key linking performance, training, and risk scores

### 2. Flight Risk Score Model (0–100 points)

| Factor | Weight | Rationale |
|---|---|---|
| Performance Rating | 30 pts | Low performers disengage before leaving — leading indicator |
| Tenure | 25 pts | First-year turnover at 35% (vs 18% industry) — new hires most at risk |
| Salary vs Dept Average | 25 pts | 38% of leavers cited better compensation elsewhere |
| Training Hours | 20 pts | Undertrained staff feel underinvested in — correlates with disengagement |

**Thresholds**: High ≥ 60 | Medium 35–59 | Low < 35

---

## Key Findings from the Data

### 1. Turnover Crisis — 21.7% vs 15% Industry Average
- **265 employees** departed in the fiscal year
- **Estimated total replacement cost: ~$7.87M** (1.5× average salary × departures)
- Ground Handling (30%) and Cabin Crew (27.9%) are the critical hotspots

### 2. Time-to-Fill Is 88% Over Industry Benchmark
- GANDOKI average: **79 days** vs industry 42 days
- **All 14 open requisitions** are already aged (>60 days)
- This delays operations and increases workload on remaining staff → drives overtime → fuels more turnover

### 3. Engagement Score at 3.24/5.0 (Industry: 3.8)
- Consistently below benchmark across all 12 months
- Directly correlated with absenteeism (6.4% vs industry 3.5%)
- Overtime averaging 18 hrs/month vs 10 hrs benchmark — burnout risk is real

### 4. Training Investment Gap
- Only **49.9% of active employees** have a certified training record
- GANDOKI spends $850/employee vs industry $1,400 — a 39% underinvestment
- Employees without training investment are systematically higher flight risks

### 5. High-Risk Population
- **186 active employees** (19.5% of workforce) flagged as High flight risk
- These are concentrated in Cabin Crew and Ground Handling
- High-potential employees in this category represent the most critical retention targets

---

## Business Recommendations

1. **Compensation Audit** — 38% of leavers cited better pay. Conduct a market salary benchmarking exercise, prioritizing Ground Handling (Avg: $11,200) and Cabin Crew ($14,500) where salaries are furthest from market
2. **Onboarding Investment** — First-year turnover at 35% indicates a broken onboarding experience. Structured 90-day programs with buddy systems would directly reduce this
3. **Manager Development for Ground Handling** — 18% of leavers cited poor management. Ground Handling's 30% turnover combined with lowest avg salary and tenure suggests systemic leadership issues
4. **Training Spend Increase** — Closing the $550/employee training gap to industry standard would directly improve retention and reduce the 186 high-risk employees
5. **Recruitment Process Redesign** — 79-day average TTF (nearly double industry) creates cascading pressure on remaining staff. Fast-track panels for recurring roles (Cabin Crew, Ground Handling) would help

---

## Technical Design Decisions

- **No frontend framework** — Chart.js via CDN is sufficient; avoids build tooling complexity while remaining fully interactive
- **No database** — Pandas in-memory processing with a module-level cache gives fast repeated reads from a 1,200-row dataset
- **Mobile-first CSS** — Custom properties (CSS variables), responsive grid, and sidebar collapse work across all viewports
- **Clean separation** — `data_engine.py` has zero Flask dependencies; it can be tested in isolation or swapped for a database backend later
- **Single data load** — `_cache` dict warms on first request; all subsequent API calls are ~0ms data access

---

## API Reference

| Endpoint | Description |
|---|---|
| `GET /api/kpis?dept=&month=` | KPI summary cards with industry benchmarks |
| `GET /api/turnover_by_dept` | Turnover rate, headcount, tenure, salary by dept |
| `GET /api/monthly_trend?dept=` | 12-month trend of headcount, hires, departures, engagement |
| `GET /api/exit_reasons` | Departure reason breakdown |
| `GET /api/tenure_dist` | Tenure distribution of leavers |
| `GET /api/risk?dept=` | Flight risk score summary (overall + by dept + top 10) |
| `GET /api/recruitment` | Recruitment pipeline, funnel, aged reqs |
| `GET /api/cost_of_turnover` | Replacement cost calculation by department |
