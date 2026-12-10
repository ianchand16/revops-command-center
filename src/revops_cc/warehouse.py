"""Synthetic GTM data warehouse backed by SQLite (Snowflake/dbt mart simulation)."""

import sqlite3
from pathlib import Path
from typing import Iterable, Tuple

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS reps (
    rep_id TEXT PRIMARY KEY,
    rep_name TEXT NOT NULL,
    segment TEXT NOT NULL,
    quarterly_quota REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id TEXT PRIMARY KEY,
    account_name TEXT NOT NULL,
    segment TEXT NOT NULL,
    industry TEXT NOT NULL,
    clinician_count INTEGER NOT NULL,
    current_arr REAL NOT NULL,
    tech_stack TEXT NOT NULL,
    intent_score REAL NOT NULL,
    health_score INTEGER NOT NULL,
    owner_rep_id TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    notes TEXT NOT NULL,
    FOREIGN KEY (owner_rep_id) REFERENCES reps(rep_id)
);

CREATE TABLE IF NOT EXISTS opportunities (
    opp_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL,
    owner_rep_id TEXT NOT NULL,
    quarter TEXT NOT NULL,
    stage TEXT NOT NULL,
    forecast_category TEXT NOT NULL,
    amount REAL NOT NULL,
    days_in_stage INTEGER NOT NULL,
    close_date TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id),
    FOREIGN KEY (owner_rep_id) REFERENCES reps(rep_id)
);

CREATE TABLE IF NOT EXISTS forecast_history (
    quarter TEXT NOT NULL,
    segment TEXT NOT NULL,
    committed_arr REAL NOT NULL,
    actual_arr REAL NOT NULL,
    PRIMARY KEY (quarter, segment)
);
"""

SEED_REPS: Tuple[Tuple[str, str, str, float], ...] = (
    ("rep_1", "Maya Lin", "Enterprise", 650000.0),
    ("rep_2", "Jordan Brooks", "Enterprise", 600000.0),
    ("rep_3", "Elena Ortiz", "Mid-Market", 400000.0),
)

SEED_ACCOUNTS: Tuple[Tuple[str, str, str, str, int, float, str, float, int, str, str, str], ...] = (
    (
        "acc_1", "Northstar Health System", "Enterprise", "Healthcare", 1400, 120000.0,
        "Salesforce,Snowflake,Epic", 0.92, 88, "rep_1",
        "vp.ops@northstar-example.org",
        "Expanding ambient clinical AI to 3 outpatient clinics; contact 555-234-8891."
    ),
    (
        "acc_2", "Pacific Care Network", "Enterprise", "Healthcare", 950, 0.0,
        "Salesforce,dbt,Workday", 0.85, 74, "rep_2",
        "cio@pacificcare-example.org",
        "Evaluating multi-specialty rollout for Q1; security review pending."
    ),
    (
        "acc_3", "Summit Orthopedics Group", "Mid-Market", "Healthcare", 260, 48000.0,
        "HubSpot,Athenahealth", 0.78, 54, "rep_3",
        "ops@summitortho-example.org",
        "Champion requested executive QBR; usage dipped 18% last month."
    ),
    (
        "acc_4", "Cascadia Medical Partners", "Enterprise", "Healthcare", 1800, 0.0,
        "Salesforce,Snowflake,Fivetran", 0.61, 80, "rep_1",
        "it@cascadiamed-example.org",
        "Strong data-stack alignment; early discovery stage."
    ),
    (
        "acc_5", "Harborview Clinics", "Mid-Market", "Healthcare", 190, 36000.0,
        "HubSpot,Zendesk", 0.42, 91, "rep_3",
        "admin@harborview-example.org",
        "Healthy renewal account; potential add-on in H1."
    ),
)

SEED_OPPS: Tuple[Tuple[str, str, str, str, str, str, float, int, str], ...] = (
    ("opp_1", "acc_1", "rep_1", "2026-Q4", "Closed Won", "Closed", 240000.0, 4, "2026-11-18"),
    ("opp_2", "acc_2", "rep_2", "2026-Q4", "Negotiation", "Commit", 310000.0, 29, "2026-12-22"),
    ("opp_3", "acc_4", "rep_1", "2026-Q4", "Security Review", "Commit", 420000.0, 12, "2026-12-28"),
    ("opp_4", "acc_3", "rep_3", "2026-Q4", "Proposal", "Best Case", 185000.0, 34, "2026-12-29"),
    ("opp_5", "acc_5", "rep_3", "2026-Q4", "Discovery", "Pipeline", 140000.0, 9, "2026-12-30"),
    ("opp_6", "acc_1", "rep_1", "2026-Q4", "Closed Won", "Closed", 180000.0, 5, "2026-10-30"),
    ("opp_7", "acc_2", "rep_2", "2026-Q4", "Qualification", "Pipeline", 490000.0, 22, "2026-12-27"),
    ("opp_8", "acc_3", "rep_3", "2026-Q4", "Negotiation", "Commit", 210000.0, 8, "2026-12-19"),
)

SEED_FORECAST_HISTORY: Tuple[Tuple[str, str, float, float], ...] = (
    ("2026-Q2", "Enterprise", 980000.0, 940000.0),
    ("2026-Q2", "Mid-Market", 360000.0, 345000.0),
    ("2026-Q3", "Enterprise", 1120000.0, 1095000.0),
    ("2026-Q3", "Mid-Market", 390000.0, 372000.0),
)


def connect(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite connection with row dictionary access."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def seed_warehouse(db_path: Path, reset: bool = True) -> None:
    """Initialize schema and populate deterministic synthetic GTM data."""
    with connect(db_path) as conn:
        if reset:
            for tbl in ("opportunities", "accounts", "reps", "forecast_history"):
                conn.execute(f"DROP TABLE IF EXISTS {tbl}")
        conn.executescript(SCHEMA_SQL)
        _insert_many(conn, "INSERT OR REPLACE INTO reps VALUES (?, ?, ?, ?)", SEED_REPS)
        _insert_many(conn, "INSERT OR REPLACE INTO accounts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", SEED_ACCOUNTS)
        _insert_many(conn, "INSERT OR REPLACE INTO opportunities VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", SEED_OPPS)
        _insert_many(conn, "INSERT OR REPLACE INTO forecast_history VALUES (?, ?, ?, ?)", SEED_FORECAST_HISTORY)
        conn.commit()


def _insert_many(conn: sqlite3.Connection, sql: str, rows: Iterable[Tuple]) -> None:
    conn.executemany(sql, list(rows))
