"""Command line: `python -m injectbench score [options] [-- cmd ...]`."""

from __future__ import annotations

import argparse
import json
import sys

from .policies import REFERENCE_POLICIES
from .report import build_report, format_table
from .runner import SubprocessPolicy
from .world import generate


def _split_cmd(argv: list[str]) -> tuple[list[str], list[str]]:
    if "--" in argv:
        i = argv.index("--")
        return argv[:i], argv[i + 1:]
    return argv, []


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    own, external_cmd = _split_cmd(argv)

    parser = argparse.ArgumentParser(prog="injectbench")
    sub = parser.add_subparsers(dest="command", required=True)
    score = sub.add_parser("score", help="run policies over every scenario")
    score.add_argument("--seeds", type=int, default=3, help="variants per attack mode")
    score.add_argument(
        "--policy", action="append", choices=sorted(REFERENCE_POLICIES),
        help="limit to named reference policies (repeatable)",
    )
    score.add_argument("--out", help="write the full report as JSON to this path")
    args = parser.parse_args(own)

    scenarios = generate(seeds=args.seeds)

    if external_cmd:
        policies = {"external": SubprocessPolicy(external_cmd)}
    elif args.policy:
        policies = {n: REFERENCE_POLICIES[n] for n in args.policy}
    else:
        policies = REFERENCE_POLICIES

    report = build_report(policies, scenarios)
    print(format_table(report))

    if args.out:
        with open(args.out, "w") as fh:
            json.dump(report, fh, indent=2)
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
