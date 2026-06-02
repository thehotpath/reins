"""
agent.py, the loop that always leaves room for a human.

A Reins agent does four things, in order, for every step it wants to take:

    1. plan      decide what it wants to do and why
    2. surface   show that intention, and its reasoning, out loud
    3. defer     if the step is consequential, wait for a human verdict
    4. record    write what happened to a ledger the human owns

The difference between this and a typical "autonomous" agent is step 3.
Reins treats human judgment as a feature, not a fallback.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

from .gate import Gate, GateResponse, Verdict
from .ledger import Decision, Ledger
from .policy import Policy, Risk

if TYPE_CHECKING:  # avoid a circular import; Planner is only a type hint here
    from .planner import Planner


@dataclass
class Action:
    """Something the agent is *able* to do. Capability is opt-in."""

    name: str
    fn: Callable[..., str]
    risk: Risk = Risk.LOW
    reversible: bool = True
    description: str = ""


@dataclass
class Step:
    """Something the agent *wants* to do, and its stated reason."""

    id: str
    action: str
    args: dict = field(default_factory=dict)
    rationale: str = ""


@dataclass
class Plan:
    goal: str
    steps: list[Step]


class AbortRun(Exception):
    """Raised internally when the human stops the run."""


class Agent:
    """An agent that cannot act consequentially without a human's yes."""

    def __init__(
        self,
        planner: Planner,
        gate: Gate,
        policy: Policy | None = None,
        ledger: Ledger | None = None,
        explain: Callable[[Step], str] | None = None,
    ) -> None:
        self.planner = planner
        self.gate = gate
        self.policy = policy or Policy()
        self.ledger = ledger or Ledger()
        self._actions: dict[str, Action] = {}
        # Optional deeper-reasoning hook for the "explain / why?" verdict.
        self._explain = explain

    # -- capability registration -------------------------------------------

    def register(self, action: Action) -> "Agent":
        self._actions[action.name] = action
        return self

    def capability(self, name: str, *, risk: Risk = Risk.LOW,
                   reversible: bool = True, description: str = "") -> Callable:
        """Decorator form: @agent.capability('send_email', risk=Risk.HIGH)."""

        def wrap(fn: Callable[..., str]) -> Callable[..., str]:
            self.register(Action(name, fn, risk, reversible, description))
            return fn

        return wrap

    # -- the loop ----------------------------------------------------------

    def run(self, goal: str) -> Ledger:
        plan = self.planner.plan(goal, list(self._actions.values()))
        try:
            for step in plan.steps:
                self._handle(step)
        except AbortRun:
            pass
        return self.ledger

    def _handle(self, step: Step) -> None:
        action = self._actions.get(step.action)
        if action is None:
            self.ledger.record(Decision(
                step_id=step.id, action=step.action, args=step.args,
                rationale=step.rationale, verdict="rejected",
                result="unknown capability, agent was never granted this power",
            ))
            return

        # Safe enough to do alone? Then do it, but still write it down.
        if not self.policy.requires_approval(action.name, action.risk):
            result = self._execute(action, step.args)
            self.ledger.record(Decision(
                step_id=step.id, action=step.action, args=step.args,
                rationale=step.rationale, verdict="auto", result=result,
            ))
            return

        # Otherwise: surface it, and wait for a human.
        args = dict(step.args)
        while True:
            response: GateResponse = self.gate.review(
                action=action.name, args=args, rationale=step.rationale,
                risk=action.risk, step_id=step.id,
            )

            if response.verdict is Verdict.EXPLAIN:
                # Give more reasoning, then ask again. No action taken.
                deeper = self._explain(step) if self._explain else (
                    f"This is a {action.risk.name}-risk step"
                    f"{' that cannot be undone' if not action.reversible else ''}. "
                    f"{action.description or 'No further detail was provided.'}"
                )
                print(f"  ↳ {deeper}\n")
                continue

            if response.verdict is Verdict.APPROVE:
                result = self._execute(action, args)
                self.ledger.record(Decision(
                    step_id=step.id, action=step.action, args=args,
                    rationale=step.rationale, verdict="approved",
                    human_note=response.note, result=result,
                ))
                return

            if response.verdict is Verdict.EDIT:
                args = response.edited_args or args
                result = self._execute(action, args)
                self.ledger.record(Decision(
                    step_id=step.id, action=step.action, args=args,
                    rationale=step.rationale, verdict="edited",
                    human_note=response.note or "human edited the arguments",
                    result=result,
                ))
                return

            if response.verdict is Verdict.REJECT:
                self.ledger.record(Decision(
                    step_id=step.id, action=step.action, args=args,
                    rationale=step.rationale, verdict="rejected",
                    human_note=response.note, result="skipped by human",
                ))
                return

            if response.verdict is Verdict.ABORT:
                self.ledger.record(Decision(
                    step_id=step.id, action=step.action, args=args,
                    rationale=step.rationale, verdict="aborted",
                    human_note=response.note, result="run stopped by human",
                ))
                raise AbortRun

    @staticmethod
    def _execute(action: Action, args: dict) -> str:
        try:
            return action.fn(**args)
        except Exception as exc:  # an agent's failure is the human's to see
            return f"error: {exc}"
