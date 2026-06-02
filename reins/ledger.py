"""
ledger.py, the human's record, not the machine's.

Every decision the agent and human make together is written here, in order,
and never edited after the fact. Closed AI systems keep their reasoning in a
black box. Reins keeps yours in a notebook you can read, save, and audit.

If you can't see why an agent did something, you don't really own it.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Decision:
    """One line in the shared record between a human and their agent."""

    step_id: str
    action: str
    args: dict
    rationale: str          # the agent's stated "why," surfaced before acting
    verdict: str            # auto | approved | edited | rejected | aborted
    human_note: str = ""    # what the person said, if anything
    result: str = ""        # what actually happened
    at: str = field(default_factory=_now)

    def line(self) -> str:
        glyph = {
            "auto": "•",        # agent acted within its allowance
            "approved": "✓",    # human said yes
            "edited": "✎",      # human changed it, then said yes
            "rejected": "✗",    # human said no
            "aborted": "⛔",     # human stopped the whole run
        }.get(self.verdict, "?")
        head = f"{glyph} [{self.verdict:>8}] {self.action}({_fmt_args(self.args)})"
        note = f"  ↳ note: {self.human_note}" if self.human_note else ""
        res = f"  ↳ {self.result}" if self.result else ""
        return "\n".join(p for p in (head, note, res) if p)


def _fmt_args(args: dict) -> str:
    return ", ".join(f"{k}={v!r}" for k, v in args.items())


class Ledger:
    """An append-only log of every decision. The human owns this file."""

    def __init__(self) -> None:
        self._entries: list[Decision] = []

    def record(self, decision: Decision) -> Decision:
        self._entries.append(decision)
        return decision

    @property
    def entries(self) -> list[Decision]:
        return list(self._entries)

    def count(self, verdict: str | None = None) -> int:
        if verdict is None:
            return len(self._entries)
        return sum(1 for e in self._entries if e.verdict == verdict)

    def render(self) -> str:
        if not self._entries:
            return "(no decisions yet)"
        return "\n".join(e.line() for e in self._entries)

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(asdict(e)) for e in self._entries)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.write_text(self.to_jsonl() + "\n", encoding="utf-8")
        return path

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries)
