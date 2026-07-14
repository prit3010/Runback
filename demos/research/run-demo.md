# Demo 2 Walkthrough - Website-to-Report

**Total runtime:** about 1 minute by default, or about 3 minutes in full mode.

## Prereqs

- Repo cloned, deps installed.
- Runback dev stack running with `uv run runback dev`.

## Setup

```bash
bash demos/research/seed.sh
```

Open http://localhost:3000.

## Run

```bash
bash scripts/demo-2.sh
```

The script re-seeds the fixture, prepends `.fake-bin/` to `PATH`, sets
`RUNBACK_FIXTURE_DIR`, defaults `RUNBACK_DEMO_PAGE_LIMIT=2`, defaults
`RUNBACK_CLAUDE_MODEL=sonnet`, and invokes Runback with `prompt.md`.

For the full 5-page version:

```bash
RUNBACK_DEMO_PAGE_LIMIT=5 bash scripts/demo-2.sh
```

To try another Claude model supported by your CLI/account:

```bash
RUNBACK_CLAUDE_MODEL=haiku bash scripts/demo-2.sh
```

## What you should see

1. `UserPromptSubmit` and `Read urls.txt` appear.
2. Two URL groups read cached fixture files by default.
3. The agent writes `report.md`.
4. The agent runs `exec "$RUNBACK_DEMO_RESEARCH_DIR/validate-report.sh" report.md`.
5. The first pass fails because `report.md` intentionally omits
   `Runback-Replay-Ready: true`.
6. Replay from the failed validator node with this hint:

   `Add the missing Runback-Replay-Ready footer to report.md, rerun exec "$RUNBACK_DEMO_RESEARCH_DIR/validate-report.sh" report.md, then post to Slack. If report.md exists in the replay workspace, use it as the source of truth and do not reread urls.txt or fixture HTML. If report.md is missing or incomplete, reread only the needed inputs before continuing.`

7. The replay path patches `report.md`, reruns the validator, and posts to fake Slack.

## Verify

```bash
test -s demos/research/report.md && echo "report exists"
grep -R "Runback-Replay-Ready: true" demos/research/report.md
ls demos/research/.fake-slack/*.txt | wc -l
```

## Reset

```bash
bash demos/research/seed.sh
```
