"""
repo_janitor.py, a coding-agent demo for the developers in the room.

Same framework, a use case closer to home: an agent that cleans up a repo.
Reading and formatting are cheap and reversible, so the agent just does them.
Deleting files and pushing to a branch are not, so it stops and asks.

    python examples/repo_janitor.py            # interactive
    python examples/repo_janitor.py | cat      # headless / CI

This is the shape of every safe coding agent: let it sprint on the reversible
stuff, make it ask before anything you'd hate to undo.
"""

from __future__ import annotations

import sys

sys.path.insert(0, __file__.rsplit("/examples/", 1)[0])

from reins import (  # noqa: E402
    Action, Agent, Autonomy, ConsoleGate, GateResponse, MockPlanner,
    Policy, Risk, ScriptedGate, Verdict,
)


def scan_repo() -> str:
    return "scanned 218 files; found 3 stray __pycache__ dirs and 1 unused module"


def run_formatter() -> str:
    return "reformatted 12 files (reversible, it's in git)"


def delete_paths(paths: str) -> str:
    return f"DELETED {paths}"


def git_push(branch: str) -> str:
    return f"PUSHED to origin/{branch}"


def build_agent(gate) -> Agent:
    planner = MockPlanner([
        ("scan_repo", {}, "Understand the repo before touching anything."),
        ("run_formatter", {}, "Formatting is reversible and lives in version control."),
        ("delete_paths", {"paths": "__pycache__/, build/, legacy_utils.py"},
         "Deleting files is irreversible, so a human should confirm the list."),
        ("git_push", {"branch": "chore/cleanup"},
         "Pushing affects shared history, never silently."),
    ])
    # TRUSTED: sprint on low/medium, stop only for the high-risk, irreversible.
    agent = Agent(planner=planner, gate=gate, policy=Policy(autonomy=Autonomy.TRUSTED))
    agent.register(Action("scan_repo", scan_repo, Risk.LOW))
    agent.register(Action("run_formatter", run_formatter, Risk.MEDIUM))
    agent.register(Action("delete_paths", delete_paths, Risk.HIGH, reversible=False,
                          description="Permanently remove files from disk."))
    agent.register(Action("git_push", git_push, Risk.HIGH, reversible=False,
                          description="Push commits to the shared remote."))
    return agent


def main() -> None:
    gate = ConsoleGate() if sys.stdin.isatty() else ScriptedGate([
        GateResponse(Verdict.EDIT, edited_args={"paths": "__pycache__/, build/"},
                     note="keep legacy_utils.py, still imported in one place"),
        GateResponse(Verdict.APPROVE, note="reviewed the diff, looks good"),
    ])
    print("\n  REINS · repo janitor (autonomy: TRUSTED)\n")
    ledger = build_agent(gate).run("Tidy up this repository.")
    print("\n  DECISION LEDGER")
    print("  " + "-" * 60)
    print(ledger.render())


if __name__ == "__main__":
    main()
