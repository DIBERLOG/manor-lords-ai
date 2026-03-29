from __future__ import annotations

import argparse
import logging

from manor_ai.agent import ManorAgent
from manor_ai.config import load_config
from manor_ai.gui import main as gui_main


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local AI agent scaffold for Manor Lords")
    parser.add_argument("--config", default="config.json", help="Path to JSON config")
    parser.add_argument("--dry-run", action="store_true", help="Log actions without clicking")
    parser.add_argument("--single-step", action="store_true", help="Run one observe-plan-act cycle and exit")
    parser.add_argument("--confirm-delay", type=float, default=0.0, help="Wait N seconds before executing clicks")
    parser.add_argument("--gui", action="store_true", help="Launch the desktop control window")
    parser.add_argument("--log-level", default="INFO", help="Python log level")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if args.gui:
        gui_main()
        return

    config = load_config(args.config)
    agent = ManorAgent(
        config,
        dry_run=args.dry_run,
        pre_action_delay_seconds=args.confirm_delay,
    )
    agent.run(single_step=args.single_step)


if __name__ == "__main__":
    main()
