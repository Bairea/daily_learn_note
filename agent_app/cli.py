from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import asdict

from .app import AgentApp
from .config import AppConfig, load_config
from .errors import AgentAppError
from .logging_utils import setup_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent_app", description="Knowledge Graph Agent CLI")
    parser.add_argument("--config", help="配置文件路径(JSON)", default=None)
    parser.add_argument("--storage-dir", help="存储目录覆盖值", default=None)

    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest_parser = subparsers.add_parser("ingest", help="执行入库流程")
    ingest_parser.add_argument("--input", required=True, help="输入 markdown 文件或目录")

    ask_parser = subparsers.add_parser("ask", help="执行提问检索")
    ask_parser.add_argument("--question", required=True, help="用户问题")
    ask_parser.add_argument("--simulate-vector-failure", action="store_true", help="模拟向量检索故障")

    review_parser = subparsers.add_parser("review", help="生成复习任务")
    review_parser.add_argument("--format", choices=["json", "text"], default="json")
    return parser


def build_app_config(args: argparse.Namespace) -> AppConfig:
    config = load_config(args.config)
    if args.storage_dir:
        config.storage_dir = args.storage_dir
    return config


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = build_app_config(args)
    setup_logging(config.log_level)
    logger = logging.getLogger(__name__)

    try:
        app = AgentApp(config)
        if args.command == "ingest":
            report = app.ingest(args.input)
            print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
            return 0
        if args.command == "ask":
            result = app.ask(args.question, vector_fail_mode=args.simulate_vector_failure)
            print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
            return 0
        if args.command == "review":
            items = app.review()
            payload = [asdict(item) for item in items]
            if args.format == "json":
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                for index, item in enumerate(payload, start=1):
                    print(f"{index}. {item['prompt']}")
                    print(f"   提示: {item['hint']}")
                    print(f"   追问: {item['followup']}")
                    print(f"   下次复习: {item['next_review_at']}")
            return 0
        return 1
    except AgentAppError as exc:
        logger.error("agent error: %s", exc)
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 2
    except Exception as exc:
        logger.exception("unexpected error")
        print(json.dumps({"error": f"unexpected: {exc}"}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    sys.exit(main())
