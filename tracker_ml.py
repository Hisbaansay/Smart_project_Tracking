
import csv, json, math, random
from pathlib import Path
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA_DIR = Path("data")
REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
TODAY = datetime.utcnow().date()

def load_config():
    with open(DATA_DIR / "config.json", "r", encoding="utf-8") as f:
        return json.load(f)

def read_milestones():
    rows = []
    with open(DATA_DIR / "milestones.csv", "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            r["due_date"] = datetime.fromisoformat(r["due_date"]).date()
            r["progress"] = int(r.get("progress", 0))
            rows.append(r)
    return rows

def is_overdue(r): return r["status"] != "Done" and r["due_date"] < TODAY
def is_upcoming(r, days): return r["status"] != "Done" and TODAY <= r["due_date"] <= (TODAY + timedelta(days=days))

def kpis(rows, window):
    overdue = [r for r in rows if is_overdue(r)]
    upcoming = [r for r in rows if is_upcoming(r, window)]
    nb = {"Not Started":0, "In Progress":0, "Done":0}
    for r in rows: nb[r["status"]] += 1
    return {
        "total_milestones": len(rows),
        "overdue_count": len(overdue),
        "upcoming_count": len(upcoming),
        "status_breakdown": nb,
        "overdue": overdue,
        "upcoming": upcoming,
    }

def simulate_finish_probability(progress, days_remaining, risk_profile, sims, clip_min, clip_max):
    if progress >= 100:
        return 1.0, 0  # already done

    # If already overdue
    if days_remaining <= 0:
        return 0.0, None

    finishes = 0
    finish_days_acc = 0
    mu, sigma = risk_profile["mu"], risk_profile["sigma"]

    for _ in range(sims):
        p = float(progress)
        day = 0
        while day < days_remaining and p < 100.0:
            inc = random.gauss(mu, sigma)
            inc = max(clip_min, min(clip_max, inc))
            p += inc
            day += 1
        if p >= 100.0:
            finishes += 1
            finish_days_acc += day

    if finishes == 0:
        return 0.0, None
    return finishes / sims, int(round(finish_days_acc / finishes))

def forecast(rows, cfg):
    sims = cfg["forecast"]["simulations"]
    clip_min = cfg["forecast"]["clip_min"]
    clip_max = cfg["forecast"]["clip_max"]
    profiles = cfg["forecast"]["risk_profiles"]

    out = []
    for r in rows:
        if r["status"] == "Done":
            out.append({**r, "days_remaining": 0, "on_time_prob": 1.0, "expected_finish": r["due_date"].isoformat(), "recommendation": "No action needed"})
            continue

        days_remaining = (r["due_date"] - TODAY).days
        profile = profiles.get(r["risk"], profiles["Medium"])
        prob, exp_days = simulate_finish_probability(r["progress"], days_remaining, profile, sims, clip_min, clip_max)

        if exp_days is None:
            expected_finish = None
        else:
            expected_finish = (TODAY + timedelta(days=exp_days)).isoformat()

        # Simple recommendation rules
        if prob >= 0.8:
            rec = "On track"
        elif 0.5 <= prob < 0.8:
            rec = "Monitor closely; consider adding buffer/resources"
        else:
            rec = "At risk: plan mitigation or adjust timeline"

        out.append({
            **r,
            "days_remaining": days_remaining,
            "on_time_prob": round(prob, 3),
            "expected_finish": expected_finish,
            "recommendation": rec
        })
    return out

def save_predictions_csv(preds):
    fields = ["project","region","owner","milestone","due_date","status","progress","risk","last_update","days_remaining","on_time_prob","expected_finish","recommendation"]
    with open(REPORTS_DIR / "predictions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for p in preds:
            row = dict(p)
            if hasattr(row.get("due_date"), "isoformat"):
                row["due_date"] = row["due_date"].isoformat()
            w.writerow(row)

def chart_on_time_probability(preds):
    # Bar chart of on_time_prob per milestone
    labels = [f"{p['project']} - {p['milestone']}" for p in preds]
    probs = [p["on_time_prob"] for p in preds]

    plt.figure(figsize=(10, 6))
    plt.barh(labels, probs)
    plt.xlabel("On-time probability")
    plt.title("Forecast: On-time Completion Probability by Milestone")
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "on_time_probability.png")
    plt.close()

def write_summary_md(summary, preds, cfg):
    br = summary["status_breakdown"]
    lines = []
    lines.append(f"# Project KPI + Forecast — {TODAY.isoformat()}")
    lines.append("")
    lines.append("## KPIs")
    lines.append(f"- **Total milestones:** {summary['total_milestones']}")
    lines.append(f"- **Overdue:** {summary['overdue_count']}")
    lines.append(f"- **Upcoming (next {cfg['upcoming_days']} days):** {summary['upcoming_count']}")
    lines.append(f"- **Status:** Not Started {br.get('Not Started',0)} • In Progress {br.get('In Progress',0)} • Done {br.get('Done',0)}")
    lines.append("")
    lines.append("## Forecast Highlights")
    top_risks = sorted(preds, key=lambda x: x['on_time_prob'])[:5]
    for p in top_risks:
        lines.append(f"- {p['project']} | {p['milestone']} — **on-time prob:** {p['on_time_prob']} | rec: {p['recommendation']}")
    lines.append("")
    lines.append("Full details in `predictions.csv`.")
    (REPORTS_DIR / "summary.md").write_text("\n".join(lines), encoding="utf-8")

def main():
    cfg = load_config()
    rows = read_milestones()

    # KPIs
    summary = kpis(rows, cfg["upcoming_days"])

    # Forecast
    preds = forecast(rows, cfg)
    save_predictions_csv(preds)
    chart_on_time_probability(preds)

    # Summary
    write_summary_md(summary, preds, cfg)

    print(f"[INFO] Processed {summary['total_milestones']} milestones.")
    print(f"[INFO] Predictions saved to reports/predictions.csv")
    print(f"[INFO] Chart saved to reports/on_time_probability.png")

if __name__ == "__main__":
    main()
