#!/usr/bin/env python3
"""Check or refresh generated Python runtime policy blocks in product docs."""

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).parent.parent
POLICY_SOURCE = ROOT / "app/internal/ecosystems/python_runtime.go"
DOCS = [
    ROOT / "docs/product/architecture/ecosystem-adapters.md",
    ROOT / "docs/runbook-local.md",
]
START = "<!-- generated:python-runtime-policy:start -->"
END = "<!-- generated:python-runtime-policy:end -->"

RELEASE_RE = re.compile(
    r'\{Family: "([^"]+)", Lifecycle: "([^"]+)", UpstreamEOL: "([^"]+)"\}'
)
FALLBACK_RE = re.compile(r'Fallback:\s+"([^"]+)"')


def load_policy() -> Tuple[List[Tuple[str, str, str]], str]:
    source = POLICY_SOURCE.read_text(encoding="utf-8")
    releases = RELEASE_RE.findall(source)
    fallback_match = FALLBACK_RE.search(source)
    if not releases or fallback_match is None:
        raise ValueError("cannot parse embedded Python runtime policy")
    return releases, fallback_match.group(1)


def render_policy(releases: List[Tuple[str, str, str]], fallback: str) -> str:
    lines = [
        START,
        "| CPython family | Reviewed lifecycle | Scheduled upstream EOL |",
        "|---|---|---|",
    ]
    for family, lifecycle, upstream_eol in releases:
        lines.append("| {0} | {1} | {2} |".format(family, lifecycle, upstream_eol))
    lines.extend(
        [
            "",
            "The no-constraint fallback is **Python {0}**. Scanner base images use "
            "`python:<family>-slim-bookworm`.".format(fallback),
            END,
        ]
    )
    return "\n".join(lines)


def replace_block(text: str, rendered: str) -> str:
    start = text.find(START)
    end = text.find(END)
    if start == -1 or end == -1 or end < start:
        raise ValueError("generated Python runtime policy markers are missing")
    end += len(END)
    return text[:start] + rendered + text[end:]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="refresh documentation blocks instead of only checking them",
    )
    args = parser.parse_args()

    try:
        releases, fallback = load_policy()
        rendered = render_policy(releases, fallback)
    except (OSError, ValueError) as exc:
        print("Python runtime policy check failed: {0}".format(exc), file=sys.stderr)
        return 1

    drifted = []
    for path in DOCS:
        try:
            current = path.read_text(encoding="utf-8")
            expected = replace_block(current, rendered)
        except (OSError, ValueError) as exc:
            print("{0}: {1}".format(path.relative_to(ROOT), exc), file=sys.stderr)
            return 1
        if current == expected:
            continue
        if args.write:
            path.write_text(expected, encoding="utf-8")
            print("Updated {0}".format(path.relative_to(ROOT)))
        else:
            drifted.append(str(path.relative_to(ROOT)))

    if drifted:
        print(
            "Python runtime documentation is out of sync: {0}. "
            "Run scripts/sync-python-runtime-policy.py --write.".format(
                ", ".join(drifted)
            ),
            file=sys.stderr,
        )
        return 1
    if not args.write:
        print("OK — Python runtime documentation matches the embedded policy.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
