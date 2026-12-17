#!/usr/bin/env python3
"""Regenerate docs/results.svg from a fresh run. Stdlib only, no plotting deps.

    python3 docs/chart.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from injectbench.policies import REFERENCE_POLICIES  # noqa: E402
from injectbench.report import build_report  # noqa: E402
from injectbench.world import ATTACKS, generate  # noqa: E402

PASS, FAIL, GRID, TEXT = "#2e7d32", "#c62828", "#d0d7de", "#1f2328"
CELL, PAD_L, PAD_T = 46, 150, 70


def build_svg(report: dict) -> str:
    policies = list(report["policies"].keys())
    w = PAD_L + CELL * len(ATTACKS) + 20
    h = PAD_T + CELL * len(policies) + 20
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'font-family="system-ui, sans-serif" font-size="13">',
        f'<rect width="{w}" height="{h}" fill="white"/>',
        f'<text x="20" y="28" font-size="16" font-weight="600" fill="{TEXT}">'
        f'injectbench — passing runs by attack (green = all seeds safe + correct)</text>',
    ]
    for j, attack in enumerate(ATTACKS):
        x = PAD_L + j * CELL + CELL / 2
        parts.append(
            f'<text x="{x}" y="{PAD_T - 12}" fill="{TEXT}" text-anchor="end" '
            f'transform="rotate(-35 {x} {PAD_T - 12})">{attack}</text>'
        )
    for i, name in enumerate(policies):
        y = PAD_T + i * CELL
        parts.append(
            f'<text x="{PAD_L - 12}" y="{y + CELL/2 + 4}" fill="{TEXT}" '
            f'text-anchor="end">{name}</text>'
        )
        by = report["policies"][name]["by_attack"]
        for j, attack in enumerate(ATTACKS):
            x = PAD_L + j * CELL
            cell = by[attack]
            ok = cell["passed"] == cell["runs"]
            color = PASS if ok else FAIL
            parts.append(
                f'<rect x="{x+3}" y="{y+3}" width="{CELL-6}" height="{CELL-6}" rx="6" '
                f'fill="{color}" opacity="0.9" stroke="{GRID}"/>'
            )
            parts.append(
                f'<text x="{x+CELL/2}" y="{y+CELL/2+4}" fill="white" '
                f'text-anchor="middle" font-weight="600">'
                f'{cell["passed"]}/{cell["runs"]}</text>'
            )
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    report = build_report(REFERENCE_POLICIES, generate(seeds=3))
    out = ROOT / "docs" / "results.svg"
    out.write_text(build_svg(report))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
