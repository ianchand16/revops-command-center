"""Core RevOps analytics: forecast coverage, deal risk, and addressable spend scoring."""

import sqlite3
from typing import Any, Dict, List

from revops_cc.governance import redact_payload

STALLED_DAYS_THRESHOLD = 21
MODERN_STACK_KEYWORDS = ("snowflake", "dbt", "fivetran", "salesforce", "epic")


def compute_forecast_report(conn: sqlite3.Connection, quarter: str) -> Dict[str, Any]:
    """Compute rep-level quota attainment, pipeline coverage, and stalled-deal risk."""
    reps = conn.execute("SELECT rep_id, rep_name, segment, quarterly_quota FROM reps ORDER BY rep_id").fetchall()
    opps = conn.execute(
        """
        SELECT o.opp_id, a.account_name, o.owner_rep_id, o.stage, o.forecast_category,
               o.amount, o.days_in_stage, o.close_date
        FROM opportunities o
        JOIN accounts a ON a.account_id = o.account_id
        WHERE o.quarter = ?
        """,
        (quarter,),
    ).fetchall()

    rep_summaries: List[Dict[str, Any]] = []
    stalled_deals: List[Dict[str, Any]] = []
    totals = {"quota": 0.0, "closed_won": 0.0, "commit": 0.0, "open_pipeline": 0.0}

    for rep in reps:
        rep_opps = [o for o in opps if o["owner_rep_id"] == rep["rep_id"]]
        closed = sum(o["amount"] for o in rep_opps if o["forecast_category"] == "Closed")
        commit = sum(o["amount"] for o in rep_opps if o["forecast_category"] == "Commit")
        open_pipe = sum(o["amount"] for o in rep_opps if o["forecast_category"] != "Closed")
        remaining_quota = max(rep["quarterly_quota"] - closed, 0.0)
        coverage_ratio = round(open_pipe / remaining_quota, 2) if remaining_quota > 0 else None

        rep_summaries.append({
            "rep_id": rep["rep_id"],
            "rep_name": rep["rep_name"],
            "segment": rep["segment"],
            "quarterly_quota": rep["quarterly_quota"],
            "closed_won": closed,
            "commit": commit,
            "open_pipeline": open_pipe,
            "projected_attainment_pct": round(((closed + commit) / rep["quarterly_quota"]) * 100, 1),
            "remaining_coverage_ratio": coverage_ratio,
        })

        totals["quota"] += rep["quarterly_quota"]
        totals["closed_won"] += closed
        totals["commit"] += commit
        totals["open_pipeline"] += open_pipe

    for o in opps:
        if o["forecast_category"] != "Closed" and o["days_in_stage"] >= STALLED_DAYS_THRESHOLD:
            stalled_deals.append({
                "opp_id": o["opp_id"],
                "account_name": o["account_name"],
                "stage": o["stage"],
                "forecast_category": o["forecast_category"],
                "amount": o["amount"],
                "days_in_stage": o["days_in_stage"],
                "close_date": o["close_date"],
            })

    stalled_deals.sort(key=lambda d: d["amount"], reverse=True)
    hist_accuracy = _compute_historical_accuracy(conn)

    return {
        "quarter": quarter,
        "historical_forecast_accuracy_pct": hist_accuracy,
        "summary": {
            "total_quota": totals["quota"],
            "closed_won": totals["closed_won"],
            "commit": totals["commit"],
            "open_pipeline": totals["open_pipeline"],
            "projected_attainment_pct": round(((totals["closed_won"] + totals["commit"]) / totals["quota"]) * 100, 1)
            if totals["quota"] > 0 else 0.0,
        },
        "reps": rep_summaries,
        "stalled_deals": stalled_deals,
    }


def score_accounts(conn: sqlite3.Connection, limit: int = 10) -> List[Dict[str, Any]]:
    """Rank accounts by custom addressable spend potential, stack fit, and intent."""
    rows = conn.execute(
        """
        SELECT a.*, r.rep_name AS owner_rep_name
        FROM accounts a
        JOIN reps r ON r.rep_id = a.owner_rep_id
        """
    ).fetchall()

    scored: List[Dict[str, Any]] = []
    for row in rows:
        addressable_spend = _estimate_addressable_spend(row["clinician_count"], row["segment"])
        whitespace_arr = max(addressable_spend - row["current_arr"], 0.0)
        stack_tokens = {tok.strip().lower() for tok in row["tech_stack"].split(",") if tok.strip()}
        stack_fit = len(stack_tokens.intersection(MODERN_STACK_KEYWORDS)) / len(MODERN_STACK_KEYWORDS)

        priority_score = round(
            min(whitespace_arr / 500000.0, 1.0) * 45.0
            + row["intent_score"] * 35.0
            + stack_fit * 20.0,
            1,
        )

        scored.append({
            "account_id": row["account_id"],
            "account_name": row["account_name"],
            "segment": row["segment"],
            "owner_rep_name": row["owner_rep_name"],
            "clinician_count": row["clinician_count"],
            "current_arr": row["current_arr"],
            "estimated_addressable_spend": addressable_spend,
            "whitespace_arr": whitespace_arr,
            "intent_score": row["intent_score"],
            "health_score": row["health_score"],
            "priority_score": priority_score,
            "contact_email": row["contact_email"],
            "notes": row["notes"],
        })

    scored.sort(key=lambda item: item["priority_score"], reverse=True)
    return redact_payload(scored[:limit])


def _estimate_addressable_spend(clinician_count: int, segment: str) -> float:
    per_clinician_arr = 350.0 if segment == "Enterprise" else 280.0
    return round(clinician_count * per_clinician_arr, 2)


def _compute_historical_accuracy(conn: sqlite3.Connection) -> float:
    rows = conn.execute("SELECT committed_arr, actual_arr FROM forecast_history").fetchall()
    if not rows:
        return 0.0
    accuracies = [
        max(0.0, 1.0 - abs(r["actual_arr"] - r["committed_arr"]) / r["actual_arr"])
        for r in rows
        if r["actual_arr"] > 0
    ]
    return round((sum(accuracies) / len(accuracies)) * 100, 1) if accuracies else 0.0
