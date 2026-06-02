"""
record_demo.py, an auto-playing session for screen recordings.

This drives the community mural planner with a simulated human so you get a
clean, repeatable ~35 second take without typing live. It prints the gate
prompts, "presses" the keys for you with natural pauses, and ends on the
decision ledger.

    python record_demo.py            # normal speed, good for recording
    SPEED=0.4 python record_demo.py  # faster (lower = quicker)

Tip: a wide terminal (about 90 columns) and a large font record best.
"""

from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reins import Agent, GateResponse, Verdict  # noqa: E402
from reins.gate import Gate  # noqa: E402
from examples.mural_planner import build_agent  # noqa: E402

SPEED = float(os.environ.get("SPEED", "1.0"))


def beat(seconds: float) -> None:
    time.sleep(seconds * SPEED)


def typewriter(text: str, delay: float = 0.012) -> None:
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay * SPEED)
    print()


class NarratedGate(Gate):
    """Plays a believable human, on a timer, for the camera."""

    def __init__(self, script):
        self._script = list(script)
        self._i = 0

    def review(self, *, action, args, rationale, risk, step_id):
        step = self._script[self._i]
        self._i += 1
        bar = "─" * 66
        print(f"\n{bar}")
        print(f"  PROPOSED  {action}   (risk: {getattr(risk, 'name', risk)})")
        print(f"  WHY       {rationale}")
        if args:
            print("  ARGS")
            for k, v in args.items():
                print(f"            {k} = {v!r}")
        print(bar)
        beat(1.1)
        sys.stdout.write("  [a]pprove  [e]dit  [r]eject  [w]hy  [q]uit > ")
        sys.stdout.flush()
        beat(0.7)
        typewriter(step["key"])
        if step.get("say"):
            beat(0.3)
            print(f"  \033[2m{step['say']}\033[0m")
        beat(0.6)
        return step["resp"]


def main() -> None:
    os.system("")  # enable ANSI on some terminals
    print("\n  \033[1mREINS\033[0m · an AI agent that keeps you in command")
    beat(0.8)
    print("  goal: plan a free community mural workshop for the youth center\n")
    beat(0.8)
    print("  (the agent drafts the safe stuff on its own, then stops to ask)")
    beat(1.0)

    script = [
        # 1) email a community partner, HIGH risk: the human says no.
        {"key": "r", "resp": GateResponse(Verdict.REJECT,
            note="I'll reach out personally first, relationships matter"),
         "say": "→ rejected. I'll email them myself."},
        # 2) book a venue, HIGH risk: approve but edit the date.
        {"key": "e", "resp": GateResponse(Verdict.EDIT,
            edited_args={"venue": "Lamb Library community room", "date": "Jan 17, 10am"},
            note="moved to Saturday, more families can come"),
         "say": "→ edited the date, then approved."},
        # 3) publish publicly, always-ask: ask why first...
        {"key": "w", "resp": GateResponse(Verdict.EXPLAIN),
         "say": "→ wait, why?"},
        # ...then approve after the agent explains.
        {"key": "a", "resp": GateResponse(Verdict.APPROVE,
            note="ok, I'll post it, in our own voice"),
         "say": "→ approved. Posting it myself."},
    ]

    agent: Agent = build_agent(NarratedGate(script))
    ledger = agent.run(
        "Plan a free community mural workshop for the youth center this January."
    )

    beat(0.8)
    print("\n" + "═" * 66)
    print("  DECISION LEDGER  (yours to keep)")
    print("═" * 66)
    beat(0.4)
    for entry in ledger:
        print(entry.line())
        beat(0.45)
    print("═" * 66)
    beat(0.4)
    print(
        f"  {ledger.count('auto')} done by the agent · "
        f"{ledger.count('approved')} you approved · "
        f"{ledger.count('edited')} you edited · "
        f"{ledger.count('rejected')} you blocked"
    )
    beat(0.5)
    print("  \033[1mNothing reached the community without you.\033[0m\n")


if __name__ == "__main__":
    main()
