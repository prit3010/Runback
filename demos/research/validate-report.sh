#!/bin/sh
# Deterministic publish gate for Demo 2 replay.

set -eu

REPORT="${1:-report.md}"
DEMO_DIR="${RUNBACK_DEMO_RESEARCH_DIR:-$(cd "$(dirname "$0")" && pwd)}"
SENTINEL_DIR="$DEMO_DIR/.fake-slack"
SENTINEL="$SENTINEL_DIR/.validator-first-pass-seen"

if [ ! -s "$REPORT" ]; then
  echo "validate-report: report is missing or empty: $REPORT" >&2
  exit 1
fi

mkdir -p "$SENTINEL_DIR"
if [ ! -f "$SENTINEL" ]; then
  printf '%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$SENTINEL"
  echo "validate-report: deterministic first-pass replay gate tripped; replay from this node" >&2
  exit 1
fi

MISSING=0
for section in "## Launches" "## Funding & Hiring" "## Trends"; do
  if ! grep -Fq "$section" "$REPORT"; then
    echo "validate-report: missing required section: $section" >&2
    MISSING=1
  fi
done

if ! grep -Fq "Runback-Replay-Ready: true" "$REPORT"; then
  echo "validate-report: missing publish footer: Runback-Replay-Ready: true" >&2
  MISSING=1
fi

if [ "$MISSING" -ne 0 ]; then
  exit 1
fi

echo "report ready for Slack publish"
