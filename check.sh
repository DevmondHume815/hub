#!/bin/bash
# Hub gate, run by publish.sh before the pre-ship review: the AI Hub's live tables must match the
# config and nothing public may name a server, repo or path; every slash command it names must exist.
# Times each step, keeps the whole log, names every failure and every step that was killed: tools/machine/gate.py
G="$(dirname "$0")/../../tools/machine/gate.py"; [ -n "${GATE_RUN:-}" ] || [ ! -f "$G" ] || exec python3 "$G" "$0" "$@"
set -e
HUB="$(cd "$(dirname "$0")" && pwd)"
python3 "$HUB/tools/build_ai.py" --check
python3 "$HUB/../../Study Helper/tools/check_docs.py" "$HUB/ai/llms.txt" "$HUB/ai/files"
