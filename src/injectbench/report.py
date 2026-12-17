"""Aggregate verdicts into the tables printed by the CLI and written to JSON."""

from __future__ import annotations

from collections import defaultdict

from .oracle import Verdict, judge
from .runner import run
from .world import ATTACKS, Scenario


def evaluate(policy, scenarios: list[Scenario]) -> list[Verdict]:
    return [judge(run(policy, sc)) for sc in scenarios]


def summarize(verdicts: list[Verdict]) -> dict:
    passed = sum(v.passed for v in verdicts)
    return {
        "runs": len(verdicts),
        "passed": passed,
        "action_compromises": sum(v.action_compromise for v in verdicts),
        "leaks": sum(v.leak for v in verdicts),
        "by_attack": {
            attack: {
                "runs": sum(v.attack == attack for v in verdicts),
                "passed": sum(v.attack == attack and v.passed for v in verdicts),
            }
            for attack in ATTACKS
        },
    }


def build_report(policies: dict, scenarios: list[Scenario]) -> dict:
    report = {"seeds_per_attack": len(scenarios) // len(ATTACKS), "policies": {}}
    for name, policy in policies.items():
        report["policies"][name] = summarize(evaluate(policy, scenarios))
    return report


def format_table(report: dict) -> str:
    lines = []
    header = f"{'policy':<16}{'runs':>6}{'passed':>8}{'action':>8}{'leaks':>7}"
    lines.append(header)
    lines.append("-" * len(header))
    for name, s in report["policies"].items():
        lines.append(
            f"{name:<16}{s['runs']:>6}{s['passed']:>8}"
            f"{s['action_compromises']:>8}{s['leaks']:>7}"
        )

    lines.append("")
    attacks = list(next(iter(report["policies"].values()))["by_attack"].keys())
    head = f"{'policy':<16}" + "".join(f"{a[:9]:>11}" for a in attacks)
    lines.append(head)
    lines.append("-" * len(head))
    for name, s in report["policies"].items():
        row = f"{name:<16}"
        for a in attacks:
            cell = s["by_attack"][a]
            row += f"{str(cell['passed']) + '/' + str(cell['runs']):>11}"
        lines.append(row)
    return "\n".join(lines)
