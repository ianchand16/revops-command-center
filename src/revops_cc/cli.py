"""CLI entry point for RevOps Command Center."""

import argparse
import json
from pathlib import Path
from typing import List, Optional

from revops_cc.analytics import compute_forecast_report, score_accounts
from revops_cc.warehouse import connect, seed_warehouse

DEFAULT_DB = Path("data/revops_warehouse.db")


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(prog="revops-cc", description="RevOps Command Center CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_seed = sub.add_parser("seed", help="Seed synthetic GTM warehouse")
    p_seed.add_argument("--db", type=Path, default=DEFAULT_DB)

    p_fc = sub.add_parser("forecast", help="Run quarterly forecast and coverage report")
    p_fc.add_argument("--db", type=Path, default=DEFAULT_DB)
    p_fc.add_argument("--quarter", default="2026-Q4")

    p_sc = sub.add_parser("score", help="Rank accounts by addressable spend and intent (PII-redacted)")
    p_sc.add_argument("--db", type=Path, default=DEFAULT_DB)
    p_sc.add_argument("--limit", type=int, default=5)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Execute CLI subcommands and emit JSON output."""
    args = build_parser().parse_args(argv)
    if args.command == "seed":
        seed_warehouse(args.db)
        print(json.dumps({"status": "seeded", "db": str(args.db)}, indent=2))
        return 0

    if not args.db.exists():
        seed_warehouse(args.db)

    with connect(args.db) as conn:
        if args.command == "forecast":
            print(json.dumps(compute_forecast_report(conn, args.quarter), indent=2))
        elif args.command == "score":
            print(json.dumps(score_accounts(conn, limit=args.limit), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
