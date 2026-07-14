# Demo 1 Walkthrough - Autonomous Backlog Ticket Fixing

**Total runtime:** about 1 minute by default, or about 3 minutes in full mode.

## Prereqs

- Repo cloned, deps installed with `uv sync`, `pnpm install`, and `(cd demos/backlog && npm install)`.
- Runback dev stack runnable with `uv run runback dev`.

## Setup

```bash
bash demos/backlog/seed.sh
uv run runback dev
```

Open http://localhost:3000 in a browser.

## Run

```bash
bash scripts/demo-1.sh
```

The script re-seeds the fixture, prepends `.fake-bin/` to `PATH`, enables
`RUNBACK_DEMO_MODE=1`, defaults `RUNBACK_DEMO_TICKET_LIMIT=2`, defaults
`RUNBACK_CLAUDE_MODEL=sonnet`, then calls `runback claude` or
`uv run runback claude` from the demo directory.

For the full 5-ticket version:

```bash
RUNBACK_DEMO_TICKET_LIMIT=5 bash scripts/demo-1.sh
```

To try another Claude model supported by your CLI/account:

```bash
RUNBACK_CLAUDE_MODEL=haiku bash scripts/demo-1.sh
```

## What you should see

1. `UserPromptSubmit`, `Read BACKLOG.md`, and `TodoWrite` nodes appear.
2. Tickets #1 through #2 create fake PR ledger files under `.fake-prs/`.
3. The run stops after the second processed ticket.
4. In full mode, later tickets continue through the same fake-PR path. If ticket #4 fails, open the failed node and replay from the checkpoint with this hint:

   `Hint: the email validation regex should accept + in the local part.`

5. In full mode, ticket #4 can be replayed, ticket #5 runs, and the final ledger has 5 fake PRs.

## Verify

```bash
ls demos/backlog/.fake-prs/*.json | wc -l
jq -s 'map(.head) | sort' demos/backlog/.fake-prs/*.json
```

## Reset

```bash
bash demos/backlog/seed.sh
```
