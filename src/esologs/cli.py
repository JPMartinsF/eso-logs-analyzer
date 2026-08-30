"""Command line interface for ESO Logs Analyzer."""

import argparse
import sys
from pathlib import Path
from esologs.adapters.local_json import load_events_from_json
from esologs.domain.models import TimeInterval
from esologs.engine.calculator import calculate_bounded_uptime


def format_uptime_summary(
    combat_start: int,
    combat_end: int,
    ability_id: int,
    ability_name: str,
    target_id: int | None,
    active_ms: int,
    uptime_pct: float,
) -> str:
    """Format the uptime calculation results into a human-readable terminal table.

    Args:
        combat_start: Combat start timestamp in ms.
        combat_end: Combat end timestamp in ms.
        ability_id: The queried ability ID.
        ability_name: Name of the ability (if known).
        target_id: Target ID filter (None if across all targets).
        active_ms: Total active duration in ms within combat bounds.
        uptime_pct: True calculated uptime percentage.

    Returns:
        A formatted multi-line string representing the summary table.
    """
    combat_duration_ms = combat_end - combat_start
    combat_duration_sec = combat_duration_ms / 1000.0
    active_sec = active_ms / 1000.0

    ability_display = f"[{ability_id}] {ability_name}".strip() if ability_name else f"[{ability_id}]"
    target_display = f"Target ID: {target_id}" if target_id is not None else "All Targets"

    lines = [
        "=" * 60,
        " ESO Logs Analyzer - Buff / Debuff Uptime Summary",
        "=" * 60,
        f" Combat Duration : {combat_duration_sec:.2f}s ({combat_duration_ms} ms)",
        f" Ability         : {ability_display}",
        f" Target          : {target_display}",
        f" Active Duration : {active_sec:.2f}s ({active_ms} ms)",
        f" True Uptime     : {uptime_pct:.2f}%",
        "=" * 60,
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        prog="esologs",
        description="Calculate buff/debuff uptime from ESO Logs event data.",
    )
    parser.add_argument(
        "--fixture",
        type=str,
        required=True,
        help="Path to the JSON fixture file containing combat events.",
    )
    parser.add_argument(
        "--ability",
        type=int,
        required=True,
        help="Ability ID to calculate uptime for.",
    )
    parser.add_argument(
        "--target",
        type=int,
        default=None,
        help="Optional Target ID to filter events. If omitted, aggregates across all targets.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Main entry point for the CLI application.

    Args:
        argv: Optional list of argument strings. Uses sys.argv[1:] if None.

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        combat_start, combat_end, events = load_events_from_json(args.fixture)
    except (FileNotFoundError, ValueError, Exception) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    # 1. Filter events matching ability and optional target
    filtered_events = [
        ev
        for ev in events
        if ev.ability_id == args.ability and (args.target is None or ev.target_id == args.target)
    ]

    # 2. Resolve ability name
    ability_name = ""
    for ev in filtered_events:
        if ev.ability_name:
            ability_name = ev.ability_name
            break

    # 3. Build time intervals for active durations
    intervals = [
        TimeInterval(start=ev.timestamp, end=ev.timestamp + ev.duration)
        for ev in filtered_events
        if ev.duration > 0
    ]

    # 4. Calculate bounded uptime
    total_active_ms, uptime_pct = calculate_bounded_uptime(
        intervals=intervals,
        combat_start=combat_start,
        combat_end=combat_end,
    )

    # 5. Output summary table
    summary_output = format_uptime_summary(
        combat_start=combat_start,
        combat_end=combat_end,
        ability_id=args.ability,
        ability_name=ability_name,
        target_id=args.target,
        active_ms=total_active_ms,
        uptime_pct=uptime_pct,
    )
    print(summary_output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
