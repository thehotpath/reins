"""
policy.py, how much rope does the agent get?

The Policy decides which steps the agent may take on its own and which ones
require a human to look up from what they're doing and say "yes."

This is the dial that keeps a human in command. Turn it all the way up and
the agent asks before *everything*. Turn it down and you trust it with the
small stuff while still guarding anything that spends money, sends a message,
or can't be undone.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    """How much a step could hurt if it goes wrong."""

    LOW = 1      # reversible, private, cheap   (e.g. draft a note, read a file)
    MEDIUM = 2   # public or hard to walk back  (e.g. post to social, rename files)
    HIGH = 3     # irreversible, costly, on someone else's behalf
    #              (e.g. send email, spend money, delete data, book a venue)

    @classmethod
    def parse(cls, value) -> "Risk":
        if isinstance(value, Risk):
            return value
        if isinstance(value, int):
            return Risk(value)
        return cls[str(value).strip().upper()]


class Autonomy(IntEnum):
    """Presets for how independent the agent is allowed to be."""

    COPILOT = 1       # ask before every single step. Maximum human control.
    COLLABORATOR = 2  # handle low-risk steps; ask about medium and high. (default)
    TRUSTED = 3       # only stop for high-risk, irreversible steps.


@dataclass
class Policy:
    """Decides whether a given step needs explicit human approval.

    The default, COLLABORATOR, means the agent quietly does the safe,
    reversible things and stops to ask you about anything public, costly,
    or permanent. You can always tighten it to COPILOT or name specific
    actions that must *always* go through you, no matter what.
    """

    autonomy: Autonomy = Autonomy.COLLABORATOR
    always_ask: tuple[str, ...] = ()   # action names that ALWAYS need a human
    never_ask: tuple[str, ...] = ()    # action names you've explicitly pre-cleared

    def requires_approval(self, action_name: str, risk: Risk) -> bool:
        risk = Risk.parse(risk)
        if action_name in self.always_ask:
            return True
        if action_name in self.never_ask:
            return False
        # The agent may act alone only when the step's risk is strictly
        # below the line drawn by the chosen autonomy level.
        gate_at = {
            Autonomy.COPILOT: Risk.LOW,      # gate LOW and above => everything
            Autonomy.COLLABORATOR: Risk.MEDIUM,
            Autonomy.TRUSTED: Risk.HIGH,
        }[self.autonomy]
        return risk >= gate_at
