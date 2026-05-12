from __future__ import annotations

import argparse
import json
from pathlib import Path

from kg_agent.config import AppConfig
from kg_agent.ingest import ingest_markdown_file
from kg_agent.logging_utils import build_logger
from kg_agent.review import build_review_payload
from kg_agent.retrieve import ask_question
from kg_agent.storage import AgentStorage


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kg-agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest_parser = subparsers.add_parser("ingest")
    ingest_parser.add_argument("--input", required=True)
    ingest_parser.add_argument("--date", required=False)

    ask_parser = subparsers.add_parser("ask")
    ask_parser.add_argument("--question", required=True)
    ask_parser.add_argument("--top-k", type=int, default=5)

    review_parser = subparsers.add_parser("review")
    review_parser.add_argument("--limit", type=int, default=5)
    return parser


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    config = AppConfig.from_env()
    logger = build_logger(config.log_level)
    storage = AgentStorage(config.db_path)
    storage.init_schema()

    if args.command == "ingest":
        input_path = Path(args.input)
        report = ingest_markdown_file(storage, input_path, args.date, logger)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "ask":
        payload = ask_question(storage, args.question, args.top_k, logger)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.command == "review":
        payload = build_review_payload(storage, args.limit)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
