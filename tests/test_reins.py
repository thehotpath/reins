"""
Tests for the part that matters: a human can always stop, change, or veto
the agent, and the ledger tells the truth about what happened.

Run:  python -m pytest -q   (or just: python tests/test_reins.py)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reins import (
    Action, Agent, Autonomy, AutoGate, GateResponse, Ledger,
    MockPlanner, Policy, Risk, ScriptedGate, Verdict,
)

# --- a tiny world the agent can act on -------------------------------------


def make_agent(gate, policy=None, log=None):
    log = log if log is not None else []

    def note(text="note"):
        log.append(("note", text))
        return f"noted: {text}"

    def send(to="x"):
        log.append(("send", to))
        return f"sent to {to}"

    planner = MockPlanner([
        ("note", {"text": "draft"}, "drafting is safe"),
        ("send", {"to": "alice"}, "sending needs a human"),
    ])
    agent = Agent(planner=planner, gate=gate, policy=policy or Policy())
    agent.register(Action("note", note, Risk.LOW))
    agent.register(Action("send", send, Risk.HIGH, reversible=False))
    return agent, log


# --- policy ----------------------------------------------------------------


def test_policy_gates_by_autonomy():
    copilot = Policy(autonomy=Autonomy.COPILOT)
    assert copilot.requires_approval("note", Risk.LOW) is True

    collab = Policy(autonomy=Autonomy.COLLABORATOR)
    assert collab.requires_approval("note", Risk.LOW) is False
    assert collab.requires_approval("post", Risk.MEDIUM) is True

    trusted = Policy(autonomy=Autonomy.TRUSTED)
    assert trusted.requires_approval("post", Risk.MEDIUM) is False
    assert trusted.requires_approval("send", Risk.HIGH) is True


def test_always_and_never_ask_override():
    p = Policy(autonomy=Autonomy.TRUSTED, always_ask=("note",), never_ask=("send",))
    assert p.requires_approval("note", Risk.LOW) is True     # forced on
    assert p.requires_approval("send", Risk.HIGH) is False   # pre-cleared


# --- the human is in command ----------------------------------------------


def test_low_risk_runs_without_a_human():
    agent, log = make_agent(AutoGate(Verdict.REJECT))
    ledger = agent.run("go")
    # The low-risk note ran on its own; the high-risk send was rejected.
    assert ("note", "draft") in log
    assert ("send", "alice") not in log
    assert ledger.count("auto") == 1
    assert ledger.count("rejected") == 1


def test_human_approval_lets_high_risk_through():
    agent, log = make_agent(AutoGate(Verdict.APPROVE))
    agent.run("go")
    assert ("send", "alice") in log


def test_human_can_edit_before_it_runs():
    gate = ScriptedGate([GateResponse(Verdict.EDIT, edited_args={"to": "bob"})])
    agent, log = make_agent(gate)
    ledger = agent.run("go")
    assert ("send", "bob") in log
    assert ("send", "alice") not in log
    assert ledger.count("edited") == 1


def test_abort_stops_the_whole_run():
    # Plan has a low-risk note then a high-risk send; abort at the gate.
    gate = ScriptedGate([GateResponse(Verdict.ABORT, note="changed my mind")])
    agent, log = make_agent(gate)
    ledger = agent.run("go")
    assert ledger.count("aborted") == 1
    # send never happened
    assert ("send", "alice") not in log


def test_explain_then_approve_acts_once():
    calls = []

    def explain(step):
        calls.append(step.id)
        return "here's the deeper why"

    gate = ScriptedGate([
        GateResponse(Verdict.EXPLAIN),
        GateResponse(Verdict.APPROVE),
    ])
    agent, log = make_agent(gate)
    agent._explain = explain
    agent.run("go")
    assert calls == ["s2"]                     # explained the send step
    assert log.count(("send", "alice")) == 1   # but only sent once


# --- the ledger is honest --------------------------------------------------


def test_ledger_is_appendable_and_serializable(tmp_path=None):
    agent, _ = make_agent(AutoGate(Verdict.APPROVE))
    ledger = agent.run("go")
    assert len(ledger) == 2
    jsonl = ledger.to_jsonl()
    assert jsonl.count("\n") == 1              # two records, one newline between
    assert '"verdict": "approved"' in jsonl


def test_unknown_capability_is_refused_not_invented():
    planner = MockPlanner([("teleport", {}, "out of scope")])
    agent = Agent(planner=planner, gate=AutoGate(Verdict.APPROVE))
    ledger = agent.run("go")
    assert ledger.count("rejected") == 1
    assert "unknown capability" in ledger.entries[0].result


# --- run directly without pytest -------------------------------------------

if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for fn in fns:
        fn()
        print(f"  ok  {fn.__name__}")
        passed += 1
    print(f"\n{passed} passed")
