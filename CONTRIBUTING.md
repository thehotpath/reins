# Contributing to Reins

Thanks for being here. Reins is small on purpose, and friendly on purpose.

## The one rule

Every feature should make it *easier* for a human to stay in command, or it
doesn't belong here. If a change quietly makes the agent more autonomous by
default, it's probably a no.

## Getting set up

```bash
git clone https://github.com/thehotpath/reins.git
cd reins
python tests/test_reins.py     # should print "9 passed"
```

No dependencies required to run or test the core. That's a feature; let's keep it.

## Good first issues

- Add a new `examples/` agent that shows the human-in-command loop in a domain
  you know. Real use cases teach better than abstractions.
- Improve a docstring you found confusing. If it confused you, it confused
  someone else.
- Add a ledger backend (SQLite, signed append-only file).

## Sending a change

1. Open an issue first for anything bigger than a typo, let's talk it through.
2. Keep PRs small and the diff readable.
3. Add or update a test if you change behavior. Tests live in `tests/test_reins.py`.
4. Run the tests and at least one example before you push.

## Tone

Be kind, be clear, assume good faith. We're building tools that put power back in
people's hands; the community around them should feel the same way.
