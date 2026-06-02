"""
Reins, keep humans holding the reins.

An open-source agent framework where the AI proposes, explains, and waits.
The human always decides. Every consequential action passes through a
consent gate, and every decision is written to a transparent ledger that
the human owns.

Technology should serve humans, not the other way around.
"""

from .agent import Action, Agent, Plan, Step
from .gate import AutoGate, ConsoleGate, Gate, GateResponse, ScriptedGate, Verdict
from .ledger import Decision, Ledger
from .planner import LLMPlanner, MockPlanner, Planner
from .policy import Autonomy, Policy, Risk

__version__ = "0.1.0"

__all__ = [
    "Action",
    "Agent",
    "Plan",
    "Step",
    "Gate",
    "GateResponse",
    "ConsoleGate",
    "AutoGate",
    "ScriptedGate",
    "Verdict",
    "Decision",
    "Ledger",
    "Planner",
    "MockPlanner",
    "LLMPlanner",
    "Policy",
    "Autonomy",
    "Risk",
]
