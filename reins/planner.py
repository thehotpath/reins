"""
planner.py, where the agent decides what it wants to do.

Reins is deliberately model-agnostic. A Planner takes a goal and the set of
capabilities the agent has been granted, and returns an ordered Plan of Steps.

- MockPlanner: a tiny rule-based planner so the whole framework runs with
  zero dependencies and zero API keys. Great for demos, tests, and learning.
- LLMPlanner: a thin adapter that turns any "give me JSON" language model
  into a planner. You inject the model; Reins never phones home on its own.

Either way, the plan is just a *proposal*. The human still decides what
actually happens, see agent.py and gate.py.
"""

from __future__ import annotations

import json
from typing import Callable

from .agent import Action, Plan, Step


class Planner:
    def plan(self, goal: str, actions: list[Action]) -> Plan:
        raise NotImplementedError


class MockPlanner(Planner):
    """A rule-based stand-in for an LLM.

    You hand it a list of (action_name, args, rationale) tuples and it emits
    them as a plan. This keeps the framework honest: the interesting part of
    Reins is the human-in-command loop, not the model behind it.
    """

    def __init__(self, script: list[tuple[str, dict, str]]) -> None:
        self.script = script

    def plan(self, goal: str, actions: list[Action]) -> Plan:
        steps = [
            Step(id=f"s{i+1}", action=name, args=args, rationale=why)
            for i, (name, args, why) in enumerate(self.script)
        ]
        return Plan(goal=goal, steps=steps)


class LLMPlanner(Planner):
    """Adapter for a real model. Inject any callable that maps a prompt to text.

    Example:
        from openai import OpenAI
        client = OpenAI()
        def complete(prompt: str) -> str:
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
            )
            return r.choices[0].message.content

        planner = LLMPlanner(complete)

    The model is asked to return JSON. Reins parses it into a plan and then,
    crucially, runs every step past the human anyway.
    """

    SYSTEM = (
        "You are a planning component inside a human-in-command agent.\n"
        "You do NOT execute anything. You only propose a plan.\n"
        "Return ONLY JSON: a list of objects with keys "
        '"action", "args" (object), and "rationale" (one short sentence on why).\n'
        "Only use actions from the provided capability list."
    )

    def __init__(self, complete: Callable[[str], str]) -> None:
        self.complete = complete

    def plan(self, goal: str, actions: list[Action]) -> Plan:
        caps = "\n".join(
            f"- {a.name} (risk={a.risk.name}, reversible={a.reversible}): {a.description}"
            for a in actions
        )
        prompt = (
            f"{self.SYSTEM}\n\nGOAL: {goal}\n\nCAPABILITIES:\n{caps}\n\nPLAN (JSON):"
        )
        raw = self.complete(prompt)
        data = _extract_json(raw)
        steps = [
            Step(
                id=f"s{i+1}",
                action=item["action"],
                args=item.get("args", {}) or {},
                rationale=item.get("rationale", ""),
            )
            for i, item in enumerate(data)
        ]
        return Plan(goal=goal, steps=steps)


def _extract_json(raw: str) -> list:
    raw = raw.strip()
    start = raw.find("[")
    end = raw.rfind("]")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    return json.loads(raw)
