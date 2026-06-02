"""
gate.py, the moment the agent looks up and asks.

A Gate is where freedom of human decision actually lives. Before the agent
does anything consequential, it shows you the move and its reasoning, then
hands you the reins:

    approve , yes, do it
    edit    , almost; change this and then do it
    reject  , no, skip this step
    explain , tell me more about why before I decide
    abort   , stop the whole thing, I'll take it from here

Reins ships three gates: a real interactive one for humans (ConsoleGate),
and two for tests and demos (AutoGate, ScriptedGate).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Verdict(str, Enum):
    APPROVE = "approve"
    EDIT = "edit"
    REJECT = "reject"
    EXPLAIN = "explain"
    ABORT = "abort"


@dataclass
class GateResponse:
    verdict: Verdict
    edited_args: dict | None = None   # used when verdict is EDIT
    note: str = ""                    # free text the human leaves behind


class Gate:
    """Base class. A gate turns a proposed step into a human decision."""

    def review(self, *, action: str, args: dict, rationale: str,
               risk, step_id: str) -> GateResponse:
        raise NotImplementedError


class AutoGate(Gate):
    """Always returns the same verdict. Handy for CI and headless demos."""

    def __init__(self, verdict: Verdict = Verdict.APPROVE, note: str = "auto-gate") -> None:
        self.verdict = verdict
        self.note = note

    def review(self, **_) -> GateResponse:
        return GateResponse(self.verdict, note=self.note)


class ScriptedGate(Gate):
    """Plays back a list of pre-written decisions, in order.

    Lets you demo or test a full human-in-command run without a live human,
    while still exercising the real approval flow. Runs out of script -> APPROVE.
    """

    def __init__(self, responses: list[GateResponse]) -> None:
        self._responses = list(responses)
        self._i = 0

    def review(self, **_) -> GateResponse:
        if self._i < len(self._responses):
            r = self._responses[self._i]
            self._i += 1
            return r
        return GateResponse(Verdict.APPROVE, note="(script exhausted, default approve)")


class ConsoleGate(Gate):
    """The real thing: prompts a person at the terminal and waits."""

    PROMPT = "  [a]pprove  [e]dit  [r]eject  [w]hy  [q]uit > "

    def review(self, *, action: str, args: dict, rationale: str,
               risk, step_id: str) -> GateResponse:
        bar = "─" * 64
        print(f"\n{bar}")
        print(f"  PROPOSED  {action}   (risk: {getattr(risk, 'name', risk)})")
        print(f"  WHY       {rationale}")
        if args:
            print("  ARGS")
            for k, v in args.items():
                print(f"            {k} = {v!r}")
        print(bar)

        while True:
            choice = input(self.PROMPT).strip().lower()
            if choice in ("a", "approve", ""):
                return GateResponse(Verdict.APPROVE)
            if choice in ("r", "reject", "n", "no"):
                note = input("  reason (optional): ").strip()
                return GateResponse(Verdict.REJECT, note=note)
            if choice in ("w", "why", "explain"):
                return GateResponse(Verdict.EXPLAIN)
            if choice in ("q", "quit", "abort"):
                note = input("  reason (optional): ").strip()
                return GateResponse(Verdict.ABORT, note=note)
            if choice in ("e", "edit"):
                edited = dict(args)
                print("  edit args, press enter to keep current value:")
                for k, v in args.items():
                    raw = input(f"            {k} [{v!r}]: ").strip()
                    if raw != "":
                        edited[k] = raw
                return GateResponse(Verdict.EDIT, edited_args=edited)
            print("  (didn't catch that)")
