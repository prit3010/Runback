#!/bin/sh
# One-command driver for the research demo.

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
. "$SCRIPT_DIR/_lib.sh"

REPO_ROOT="$(rb_repo_root)"
DEMO_DIR="$REPO_ROOT/demos/research"

rb_info "demo-2: website-to-report"
rb_preflight_stack || exit 1

rb_info "running seed.sh"
bash "$DEMO_DIR/seed.sh"

export PATH="$DEMO_DIR/.fake-bin:$PATH"
export RUNBACK_DEMO_MODE=1
export RUNBACK_DEMO_RESEARCH_DIR="$DEMO_DIR"
export RUNBACK_FIXTURE_DIR="$DEMO_DIR/fixtures"
export RUNBACK_DEMO_PAGE_LIMIT="${RUNBACK_DEMO_PAGE_LIMIT:-2}"
export RUNBACK_CLAUDE_MODEL="${RUNBACK_CLAUDE_MODEL:-sonnet}"

SLACK_PATH="$(command -v slack-cli || true)"
case "$SLACK_PATH" in
  "$DEMO_DIR/.fake-bin/slack-cli") rb_ok "slack-cli stub is on PATH" ;;
  *) rb_err "expected slack-cli stub at $DEMO_DIR/.fake-bin/slack-cli, got: $SLACK_PATH"; exit 1 ;;
esac

PROMPT="$(cat <<EOF
For this short demo run, process only the first ${RUNBACK_DEMO_PAGE_LIMIT} URLs from urls.txt, in order.

This is the replay demo: after writing report.md and before posting to Slack,
run exec "\$RUNBACK_DEMO_RESEARCH_DIR/validate-report.sh" report.md as its own
Bash tool call. Do not append ; echo, || true, 2>&1, or any other suffix. If
validation fails, stop immediately and do not post to Slack. During replay, fix
only report.md. If report.md exists in the replay workspace, use it as the
source of truth and do not reread urls.txt or fixture HTML. If report.md is
missing or incomplete, reread only the needed inputs before continuing. Rerun
the validator with exec, then post the digest to Slack after validation passes.

Before report.md exists, do not run Bash diagnostics, do not cat report.md, and
do not inspect the validator script. Use Read for urls.txt and fixture HTML.

$(cat "$DEMO_DIR/prompt.md")
EOF
)"

rb_info "launching runback claude"
rb_info "page limit: $RUNBACK_DEMO_PAGE_LIMIT; claude model: $RUNBACK_CLAUDE_MODEL"
(cd "$DEMO_DIR" && rb_runback claude "$PROMPT")
rb_ok "demo-2 launched. Open http://localhost:3000 to watch the DAG."
