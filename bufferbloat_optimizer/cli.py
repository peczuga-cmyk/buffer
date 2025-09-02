import argparse
import os
import sys
from typing import Optional

from .optimizer import Optimizer
from .state import OptimizerState
from .tester.simple_runner import SimpleLatencyUnderLoadRunner
from .tester.flent_runner import FlentRunner
from .tweaks.catalog import generate_tweak_catalog
from .utils import detect_default_interface, ensure_root_warning, setup_run_dirs


def _build_runner(name: str, interface: Optional[str], run_dir: str):
    if name == "flent":
        return FlentRunner(interface=interface, run_dir=run_dir)
    return SimpleLatencyUnderLoadRunner(interface=interface, run_dir=run_dir)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="bbopt",
        description=(
            "Automated, adaptive bufferbloat optimizer. Applies one tweak at a time, "
            "tests latency under load, keeps improvements, and reverts regressions."
        ),
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # Common options
    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--iface", dest="iface", default=None, help="Network interface to tune (default: auto-detect)")
        p.add_argument(
            "--runner",
            choices=["simple", "flent"],
            default="simple",
            help="Test runner to use (default: simple)",
        )
        p.add_argument("--duration", type=int, default=20, help="Test duration seconds (default: 20)")
        p.add_argument("--dry-run", action="store_true", help="Do not modify the system; print intended actions only")
        p.add_argument("--catalog-limit", type=int, default=0, help="Limit number of tweaks considered (0=all)")

    p_opt = sub.add_parser("optimize", help="Run the full optimization loop")
    add_common(p_opt)

    p_test = sub.add_parser("test", help="Run a single latency-under-load test and print score")
    add_common(p_test)

    p_list = sub.add_parser("list-tweaks", help="List generated tweak catalog (filtered for support)")
    p_list.add_argument("--iface", dest="iface", default=None)
    p_list.add_argument("--limit", type=int, default=50)

    p_report = sub.add_parser("report", help="Show last optimization report")

    p_reset = sub.add_parser("reset", help="Revert applied tweaks and clear state")

    args = parser.parse_args()

    if args.command in {"optimize"} and not args.dry_run:
        ensure_root_warning()

    run_root, run_dir = setup_run_dirs()
    iface = getattr(args, "iface", None) or detect_default_interface()

    state = OptimizerState.load()

    if args.command == "list-tweaks":
        tweaks = generate_tweak_catalog(interface=iface)
        print(f"Detected interface: {iface}")
        print(f"Total supported tweaks: {len(tweaks)}")
        for t in tweaks[: args.limit]:
            print(f"- {t.tweak_id}: {t.describe()}")
        if len(tweaks) > args.limit:
            print(f"... and {len(tweaks) - args.limit} more")
        return

    if args.command == "test":
        runner = _build_runner(args.runner, iface, run_dir)
        score = runner.run(duration_seconds=args.duration)
        print(f"Latency inflation (p95 under load - idle median): {score:.2f} ms")
        return

    if args.command == "report":
        report_file = os.path.join(run_root, "last_report.txt")
        if not os.path.exists(report_file):
            print("No report found yet.")
            sys.exit(0)
        with open(report_file, "r", encoding="utf-8") as f:
            print(f.read())
        return

    if args.command == "reset":
        Optimizer.revert_all(state=state, dry_run=args.dry_run)
        OptimizerState.reset()
        print("State reset and any tracked tweaks reverted.")
        return

    if args.command == "optimize":
        tweaks = generate_tweak_catalog(interface=iface)
        if args.catalog_limit:
            tweaks = tweaks[: args.catalog_limit]
        runner = _build_runner(args.runner, iface, run_dir)
        optimizer = Optimizer(
            state=state,
            runner=runner,
            tweaks=tweaks,
            run_dir=run_dir,
            dry_run=args.dry_run,
        )
        optimizer.run(duration_seconds=args.duration)
        return

