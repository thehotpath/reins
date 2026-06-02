"""
mural_planner.py, a storyteller's agent that never speaks for the community.

This demo grew out of real work: organizing community mural workshops for a
youth center, the kind where neighbors paint tiles that become one collective
piece. An agent is genuinely useful here, it can draft a theme, rough out a
budget, write the partner emails, line up a venue, draft the social post.

But notice what it must NOT do on its own: spend the program's money, email a
partner in the community's name, commit a public space, or publish under the
project's banner. Those are human decisions. They belong to the organizer and,
through her, to the community.

So: the agent drafts. The human decides. Run it and you'll feel the difference.

    python examples/mural_planner.py            # interactive, you hold the reins
    python examples/mural_planner.py | cat      # headless, a scripted human

The story of the workshop is still written by people. The agent just hands
them a sharper pen.
"""

from __future__ import annotations

import sys

# Allow running straight from the repo without installing.
sys.path.insert(0, __file__.rsplit("/examples/", 1)[0])

from reins import (  # noqa: E402
    Action, Agent, AutoGate, ConsoleGate, GateResponse, Ledger,
    MockPlanner, Policy, Risk, ScriptedGate, Verdict,
)

# --- the agent's capabilities (it can only do what we grant) ---------------

PLAN_FILE = "mural_workshop_plan.txt"
_artifacts: list[str] = []


def draft_theme(theme: str) -> str:
    _artifacts.append(f"THEME: {theme}")
    return f"drafted theme, '{theme}'"


def draft_budget(total_usd: int) -> str:
    _artifacts.append(f"BUDGET: ${total_usd} (paint, brushes, tiles, snacks)")
    return f"drafted a ${total_usd} budget (still needs your sign-off to spend)"


def draft_social_post(text: str) -> str:
    _artifacts.append(f"SOCIAL DRAFT: {text}")
    return "wrote a social post draft"


def email_partner(to: str, subject: str) -> str:
    return f"SENT email to {to} re: '{subject}'"


def book_venue(venue: str, date: str) -> str:
    return f"BOOKED {venue} for {date}"


def publish_post(text: str) -> str:
    return f"PUBLISHED to the project's public account: '{text[:40]}...'"


def save_plan(filename: str = PLAN_FILE) -> str:
    return f"saved working plan locally to {filename} ({len(_artifacts)} items)"


def build_agent(gate) -> Agent:
    agent = Agent(planner=_planner(), gate=gate, policy=_policy())
    agent.register(Action("draft_theme", draft_theme, Risk.LOW,
                          description="Sketch a workshop theme for review."))
    agent.register(Action("draft_budget", draft_budget, Risk.LOW,
                          description="Rough out costs. Drafting is safe; SPENDING is not."))
    agent.register(Action("draft_social_post", draft_social_post, Risk.LOW,
                          description="Write a post for a human to review."))
    agent.register(Action("save_plan", save_plan, Risk.LOW,
                          description="Save the working plan to a local file."))
    agent.register(Action("publish_post", publish_post, Risk.MEDIUM, reversible=False,
                          description="Publish publicly under the project's name."))
    agent.register(Action("email_partner", email_partner, Risk.HIGH, reversible=False,
                          description="Email a real community partner on our behalf."))
    agent.register(Action("book_venue", book_venue, Risk.HIGH, reversible=False,
                          description="Commit a public venue for a date. Costs money and trust."))
    return agent


def _policy() -> Policy:
    # Draft freely; always put a human between the agent and the community.
    return Policy(always_ask=("publish_post",))


def _planner() -> MockPlanner:
    return MockPlanner([
        ("draft_theme", {"theme": "Past, Present, Paint, hands that shape us"},
         "A theme rooted in the neighborhood's own story invites everyone in."),
        ("draft_budget", {"total_usd": 600},
         "Materials for ~30 painters; flagged because money is the community's, not mine."),
        ("draft_social_post",
         {"text": "Bring your story to the wall. Free community mural day, all ages."},
         "Drafting copy is safe; posting it in the project's voice is not."),
        ("email_partner",
         {"to": "youth-center@example.org", "subject": "Mural workshop, Jan dates?"},
         "We need the partner's blessing, but I shouldn't speak for them uninvited."),
        ("book_venue", {"venue": "Lamb Library community room", "date": "Jan 10, 10am"},
         "Holding a public space is a commitment only a person should make."),
        ("publish_post",
         {"text": "Bring your story to the wall. Free community mural day, all ages."},
         "Going public under the project's name is always a human call."),
        ("save_plan", {"filename": PLAN_FILE},
         "Saving a local working copy is harmless and reversible."),
    ])


def _scripted_human() -> ScriptedGate:
    """A believable human for headless runs.

    Only the consequential steps reach the gate (the drafts run on their own),
    so these responses line up with: email_partner, book_venue, publish_post.

      1. blocks emailing the partner uninvited, she'll reach out herself
      2. approves the venue, but moves the date to a Saturday
      3. asks 'why?' before anything is published, then posts it herself
    """
    return ScriptedGate([
        GateResponse(Verdict.REJECT,
                     note="I'll reach out personally first, relationships matter"),
        GateResponse(Verdict.EDIT,
                     edited_args={"venue": "Lamb Library community room",
                                  "date": "Jan 17, 10am"},
                     note="moved to Saturday the 17th, more families can come"),
        GateResponse(Verdict.EXPLAIN),                 # ask why before going public
        GateResponse(Verdict.APPROVE, note="ok, I'll post it, in our own voice"),
    ])


def main() -> None:
    interactive = sys.stdin.isatty()
    gate = ConsoleGate() if interactive else _scripted_human()

    print("\n  REINS · community mural planner")
    print("  the agent drafts; you decide what reaches the community.\n")

    agent = build_agent(gate)
    ledger: Ledger = agent.run(
        "Plan a free community mural workshop for the youth center this January."
    )

    print("\n" + "═" * 64)
    print("  DECISION LEDGER  (yours to keep)")
    print("═" * 64)
    print(ledger.render())
    print("═" * 64)
    print(
        f"  {ledger.count('auto')} done by agent · "
        f"{ledger.count('approved')} you approved · "
        f"{ledger.count('edited')} you edited · "
        f"{ledger.count('rejected')} you blocked"
    )
    print("  Nothing reached the community without you. That's the point.\n")


if __name__ == "__main__":
    main()
