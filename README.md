
# Smart Project Tracker — Forecast Edition (Monte Carlo)

This version adds **predictive forecasting** to the PMO tracker. It estimates each milestone’s **probability of finishing on time** using a Monte Carlo simulation based on the current progress, days remaining, and a configurable **risk profile**.

## What it does
- Computes **KPIs** (total, overdue, upcoming, status breakdown)
- Runs **Monte Carlo simulations** per milestone to estimate:
  - Probability of on-time completion
  - Expected finish date (if completed within the horizon)
  - A simple **recommendation** (On track / Monitor / At risk)
- Produces a **bar chart** of on-time probabilities
- Exports `reports/predictions.csv` + `reports/summary.md`

## How to run
```bash
python tracker_ml.py
```

## Configure
Edit `data/config.json` → tweak risk profiles and simulation count:
```json
"forecast": {
  "simulations": 2000,
  "risk_profiles": {
    "Low":    {"mu": 2.0, "sigma": 1.0},
    "Medium": {"mu": 1.2, "sigma": 1.0},
    "High":   {"mu": 0.7, "sigma": 0.8}
  },
  "clip_min": 0.0,
  "clip_max": 5.0
}
```

## CV Blurb
**Smart Project Tracker — Forecast Edition** — Built a PMO tool with **Monte Carlo simulation** to estimate on‑time completion probabilities and expected finish dates from milestone progress and risk levels. Generates KPI summaries, predictive charts, and actionable recommendations for escalation.

## Notes
- This is a heuristic simulation (no historical velocity). It’s designed to **communicate risk** and **prioritize attention** — not serve as a formal forecast model.
