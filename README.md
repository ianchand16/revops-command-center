# RevOps Command Center

Warehouse-backed GTM intelligence, forecasting, and AI workflow harness built with clean Python architecture, automated QA tests, and PII governance guardrails.

## Architecture

- **`src/revops_cc/warehouse.py`** — Synthetic GTM warehouse (SQLite simulation of Snowflake/dbt marts: `reps`, `accounts`, `opportunities`, `forecast_history`).
- **`src/revops_cc/analytics.py`** — Forecast accuracy, rep pipeline coverage, stalled-deal risk detection, and custom addressable-spend account scoring.
- **`src/revops_cc/governance.py`** — Deterministic PII redaction guardrail (`email`, `phone`, `ssn`) applied before payloads leave the warehouse boundary.
- **`src/revops_cc/cli.py`** — CLI entry point for seeding and running forecast/scoring workflows.

## Quickstart

```bash
# 1. Run the QA test suite
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 2. Seed synthetic warehouse & run quarterly forecast + coverage scan
PYTHONPATH=src python3 -m revops_cc.cli seed
PYTHONPATH=src python3 -m revops_cc.cli forecast --quarter 2026-Q4

# 3. Rank target accounts (with PII governance redaction)
PYTHONPATH=src python3 -m revops_cc.cli score --limit 5
```

## Build Roadmap

- [x] **Day 1:** Synthetic GTM warehouse, forecast & coverage engine, addressable spend scorer, PII governance guardrails, `unittest` suite.
- [ ] **Day 2:** MCP server exposing `get_account_brief`, `scan_pipeline_risk`, and `score_and_route_lead`, plus GitHub Actions CI.
- [ ] **Day 3:** AI-assisted lead enrichment & routing pipeline with structured outputs and audit logging.
- [ ] **Day 4–5:** Role-based internal commercial web workspace (AE Book of Business, CSM Health/NRR, RevOps Forecast).
