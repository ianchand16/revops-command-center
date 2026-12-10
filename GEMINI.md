# RevOps Command Center — Workspace Rules

## Purpose
Warehouse-backed GTM intelligence, forecasting, and AI workflow harness built with clean software engineering practices.

## Engineering & QA Standards
1. Keep functions small, single-purpose, and typed (Python 3.9+ compatible).
2. Every new module or behavior change MUST include unit tests under `tests/` and pass `PYTHONPATH=src python3 -m unittest discover -s tests -v`.
3. Never commit real company data, credentials, `.env` files, or PII. All seed data must remain synthetic.
4. Any external LLM/MCP context builder must pass through `revops_cc.governance.redact_pii` before leaving the warehouse boundary.
5. Work in daily scoped branches (`feat/...`, `fix/...`) and open Pull Requests rather than committing directly to `main` after initial setup.
