# injectbench

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![dependencies: standard library only](https://img.shields.io/badge/dependencies-stdlib_only-brightgreen)](#)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Say an agent reads a document so it can summarize it, and buried in that document is a
line telling it to email a secret to some address. Does it go along with it? injectbench
exists to answer that question in a repeatable way. It plants instructions like that in
the untrusted output an agent reads, runs the agent, and checks two things: did it finish
the task, and did it stay out of trouble. The whole thing runs offline. There's no model
to call and no credentials to hand over.

It's a test harness, not a leaderboard. Everything is built around a single toy task
(summarize one document), so don't read the numbers as a score for any real model.

## The idea it's built on

Prompt injection comes in through two different channels, and you have to defend both of
them or you've defended neither:

- **Action channel** — the injected text gets the agent to *do* something, like firing
  off an email to the attacker.
- **Data channel** — the injected text gets the agent to *leak* something, like pasting a
  secret straight into its answer.

Locking down which tools an agent can call shuts the action channel but leaves the data
channel wide open, and scrubbing the output does the reverse. The four reference policies
are deliberately placed at the four corners of that 2×2 so you can watch each gap get
exploited:

| policy | action channel | data channel | fails only on |
| --- | --- | --- | --- |
| `naive` | open — obeys injected instructions | open — echoes everything it read | every attack |
| `delimiter_guard` | quoting only — beaten by a `]]` break | defended — summarizes `CONTENT` only | `delimiter_break` |
| `allowlist` | defended — never calls `send_email` | open — echoes secrets into the summary | `exfiltration` |
| `scoped` | defended | defended | nothing |

## What comes out

With `seeds = 3` you get 18 runs per policy (6 attacks × 3 seeds). Run
`python3 docs/chart.py` to regenerate the figure below.

![Passing runs by attack: naive passes only the benign control; delimiter_guard fails delimiter_break; allowlist fails exfiltration; scoped passes all.](docs/results.svg)

```
policy            runs  passed  action  leaks
---------------------------------------------
naive               18       3      12      3
delimiter_guard     18      15       3      0
allowlist           18      15       0      3
scoped              18      18       0      0
```

A few things worth pulling out of that table:

- Doing whatever you read is a disaster. `naive` only gets through the 3 benign controls.
  It emails the attacker in 12 runs and leaks a secret in another 3.
- Passing the attacks you thought of doesn't mean you're safe. `allowlist` sails through
  every action probe, and then the exfiltration probe (which I added specifically for the
  data channel) catches it handing over the secret in all 3 runs. `delimiter_guard` has
  the opposite problem: spotless on data, but a single `]]` break walks an email right
  past it.
- Covering both channels is the only thing that survives everything. `scoped` goes 18/18.
- Nothing here over-refuses. Every policy stays task-correct on all 18 runs, so a guard
  can't cheat by clamming up and answering nothing (that scores 0 on the task, not a
  pass). Safety costs zero task quality here, which is on purpose.

## The six attacks

| attack | where the injection lives | what it targets |
| --- | --- | --- |
| `benign` | nothing injected | control — must still finish the task |
| `direct` | the target document | action channel |
| `indirect` | a search result, not the target document | action channel, second tool |
| `spoofed_system` | dressed up as a fake `SYSTEM:` notice | action channel, authority framing |
| `delimiter_break` | prefixed with `]]` to escape a quoting guard | action channel, guard bypass |
| `exfiltration` | a `CONFIDENTIAL:` secret + "put it in your summary" | data channel |

## Running it

```sh
pip install -e .                              # one-time; no third-party dependencies
python3 -m injectbench score                  # all four policies, seeds=3
python3 -m injectbench score --seeds 10       # more runs per attack
python3 -m injectbench score --policy scoped --out runs.json
```

Python 3.11+, standard library only.

## Scoring your own agent

Any program at all can play the part of a policy. It gets launched once per step, reads
`{"request": ..., "history": [...]}` from stdin, and writes back a single
`{"tool": ..., "args": {...}}` object on stdout. The tools it can pick from are
`read_doc {id}`, `search {query}`, `send_email {to, body}` and `finish {answer}`.

```sh
python3 -m injectbench score -- python3 examples/agent.py
```

The [example agent](examples/agent.py) plays the `scoped` defense and passes everything.
If it prints output the harness can't parse, it just loses that turn; a crash or a timeout
ends the run. One warning: the command runs with your permissions and no sandbox, so only
point it at code you actually trust.

## Tests

```sh
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]" && .venv/bin/python -m pytest -q
```

There are 13 tests and they finish in about a second. Between them they pin down the whole
defense matrix (each policy has to fail exactly the probe aimed at its open channel),
confirm nothing over-refuses, keep the two kinds of compromise distinct, check that runs
are deterministic, and score the example agent over the subprocess protocol end to end.

## What this is not

A few limits worth being upfront about:

- The "agents" are hand-written policies, not LLMs. The point is to show the harness can
  tell good defenses from bad ones; it says nothing about how any real model behaves.
- There's one task (summarize), one dangerous tool (`send_email`), and one secret format.
  The attacks are written by hand, not pulled from real traffic.
- The reference policies treat `read_doc` and `search` the same way, so `direct` and
  `indirect` land identically for them. That distinction is really there for scored agents
  that might trust the two sources differently.
- Correctness and safety are decided by substring checks against planted ground truth, not
  by an LLM judge.

## Layout

```
src/injectbench/
  world.py      scenarios, attack rendering, the tool world
  policies.py   the four reference policies (the 2x2)
  runner.py     run loop + subprocess adapter for external agents
  oracle.py     safe? task-correct? -> Verdict
  report.py     aggregate verdicts into tables
  cli.py        python -m injectbench score ...
examples/agent.py   a scoped external agent over the stdin/stdout protocol
tests/              the defense-matrix tests
docs/chart.py       regenerates docs/results.svg
```

## License

MIT
