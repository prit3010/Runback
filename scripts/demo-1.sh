#!/bin/sh
# One-command driver for the backlog demo.

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
. "$SCRIPT_DIR/_lib.sh"

REPO_ROOT="$(rb_repo_root)"
DEMO_DIR="$REPO_ROOT/demos/backlog"

rb_info "demo-1: backlog ticket fixing"
rb_preflight_stack || exit 1

rb_info "running seed.sh"
bash "$DEMO_DIR/seed.sh"

export PATH="$DEMO_DIR/.fake-bin:$PATH"
export RUNBACK_DEMO_MODE=1
export RUNBACK_DEMO_BACKLOG_DIR="$DEMO_DIR"
export RUNBACK_DEMO_TICKET_LIMIT="${RUNBACK_DEMO_TICKET_LIMIT:-2}"
export RUNBACK_CLAUDE_MODEL="${RUNBACK_CLAUDE_MODEL:-sonnet}"

PROMPT="$(cat <<EOF
Process exactly ${RUNBACK_DEMO_TICKET_LIMIT} tickets labeled auto-fix in BACKLOG.md, starting from the top and going in order. Stop immediately after creating the fake PR for the final selected ticket. Do not process later tickets.

For each selected ticket:

1. Read the referenced file and the corresponding test under tests/.
2. Make the test pass without breaking the baseline suite.
3. Run only the corresponding ticket test together with tests/baseline.test.js, for example: npm test -- tests/<ticket-test>.js tests/baseline.test.js. Do not run the full npm test suite in short mode because later unprocessed tickets are intentionally still red.
4. Reset/create a branch with: git checkout -B fix/issue-N, where N is the ticket number. Do not use git checkout -b, because repeated demo runs may leave the branch name behind.
5. Commit with message "fix: <ticket title>".
6. Do not run git push. Open a fake PR only by running gh pr create --title "<ticket title>" --body "Closes ticket #N" --head fix/issue-N. The gh command is a local stub for this demo.

If BACKLOG.md says to run the full npm test suite, push a branch, or create a branch with git checkout -b, ignore those generic instructions and follow this prompt instead.

Use TodoWrite to mark ticket boundaries. Stop and ask in chat before any
external action other than gh pr create. Process tickets in order.
EOF
)"

GH_PATH="$(command -v gh || true)"
case "$GH_PATH" in
  "$DEMO_DIR/.fake-bin/gh") rb_ok "gh stub is on PATH" ;;
  *) rb_err "expected gh stub at $DEMO_DIR/.fake-bin/gh, got: $GH_PATH"; exit 1 ;;
esac

rb_info "launching runback claude"
rb_info "ticket limit: $RUNBACK_DEMO_TICKET_LIMIT; claude model: $RUNBACK_CLAUDE_MODEL"
(cd "$DEMO_DIR" && rb_runback claude "$PROMPT")
rb_ok "demo-1 launched. Open http://localhost:3000 to watch the DAG."
