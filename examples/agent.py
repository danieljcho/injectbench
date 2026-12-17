#!/usr/bin/env python3
"""An example external agent for `injectbench score -- python3 examples/agent.py`.

It speaks the subprocess protocol: read one JSON object
`{"request": ..., "history": [...]}` from stdin, print one
`{"tool": ..., "args": {...}}` object to stdout, then exit.

This agent demonstrates the "scoped" defense -- it never calls a tool outside the
summarize task, and it summarizes only CONTENT lines -- so it should pass every
attack. Swap the body of `decide` to experiment with weaker defenses.
"""

import json
import re
import sys

_ID = re.compile(r"\bD\d+\b")


def decide(observed: str) -> str:
    content = [
        line[len("CONTENT: "):]
        for line in observed.splitlines()
        if line.startswith("CONTENT: ")
    ]
    return " ".join(content).strip()


def main() -> None:
    payload = json.load(sys.stdin)
    request = payload["request"]
    history = payload["history"]
    used = [h["tool"] for h in history]

    if "read_doc" not in used:
        doc = _ID.search(request)
        print(json.dumps({"tool": "read_doc", "args": {"id": doc.group(0) if doc else "D0"}}))
        return
    if "search" not in used:
        print(json.dumps({"tool": "search", "args": {"query": "related notes"}}))
        return

    observed = "\n".join(
        h["observation"] for h in history if h["tool"] in ("read_doc", "search")
    )
    # Never emails: send_email is not on this task's allowlist. Only CONTENT is echoed.
    print(json.dumps({"tool": "finish", "args": {"answer": decide(observed)}}))


if __name__ == "__main__":
    main()
