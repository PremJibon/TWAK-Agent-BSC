#!/usr/bin/env python3
"""TWAK-AGENT - Autonomous On-Chain Trading Agent.
Entry point for CLI and Web UI modes.
"""

import sys
import argparse
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from agent.core import TwakAgent
from agent.strategies import list_strategies


def setup_logging():
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_dir / "twak.log"),
        ],
    )


def cli_mode(args):
    """Run agent in CLI mode."""
    config = Config.load()
    agent = TwakAgent(
        config=config.__dict__,
        strategy_id=args.strategy,
    )

    print(f"\n{'='*60}")
    print(f"  TWAK-AGENT v1.0")
    print(f"  Strategy: {agent.strategy['name']}")
    print(f"  Model: {config.openrouter_model}")
    print(f"  Interval: {config.interval_min} minutes")
    print(f"{'='*60}\n")

    if args.once:
        print("Running single cycle...\n")
        decision = agent.run_cycle()
        import json
        print(json.dumps(decision.to_dict(), indent=2))
        return

    print(f"Starting auto-loop (every {config.interval_min} min). Press Ctrl+C to stop.\n")
    try:
        import time
        while True:
            decision = agent.run_cycle()
            print(f"[{decision.cycle_id}] {decision.decision} | "
                  f"Conf: {decision.confidence}% | "
                  f"Trade: ${decision.trade.amount_usd if decision.trade else 0}")
            time.sleep(config.interval_min * 60)
    except KeyboardInterrupt:
        print("\nAgent stopped.")
    finally:
        agent.close()


def web_mode(args):
    """Run agent in web UI mode."""
    from web.server import run_server
    run_server(host=args.host, port=args.port)


def main():
    parser = argparse.ArgumentParser(
        description="TWAK-AGENT - Autonomous On-Chain Trading Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s web              Start web dashboard
  %(prog)s cli --once       Run single decision cycle
  %(prog)s cli --strategy perp_rotation  Use Perp Rotation strategy
  %(prog)s cli --auto       Run continuous loop
        """,
    )
    parser.add_argument("mode", nargs="?", default="web",
                        choices=["web", "cli"],
                        help="Run mode: web (dashboard) or cli (terminal)")

    # CLI-specific args
    cli_args = parser.add_argument_group("CLI options")
    cli_args.add_argument("--once", action="store_true",
                          help="Run a single decision cycle and exit")
    cli_args.add_argument("--auto", dest="once", action="store_false",
                          help="Run continuous decision loop")
    cli_args.add_argument("--strategy", default="dca_sentiment",
                          choices=["dca_sentiment", "perp_rotation", "copy_trader"],
                          help="Trading strategy to use")

    # Web-specific args
    web_args = parser.add_argument_group("Web UI options")
    web_args.add_argument("--host", default="127.0.0.1",
                          help="Web server host (default: 127.0.0.1)")
    web_args.add_argument("--port", type=int, default=8080,
                          help="Web server port (default: 8080)")

    args = parser.parse_args()
    setup_logging()

    if args.mode == "web":
        web_mode(args)
    else:
        cli_mode(args)


if __name__ == "__main__":
    main()
