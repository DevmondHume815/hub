#!/bin/bash
# Hub gate, run by publish.sh before the pre-ship review: the AI Hub's live tables must match the
# config and nothing public may name a server, repo or path; every slash command it names must exist.
set -e
HUB="$(cd "$(dirname "$0")" && pwd)"
python3 "$HUB/tools/build_ai.py" --check
python3 "$HUB/../../Study Helper/tools/check_docs.py" "$HUB/ai/llms.txt" "$HUB/ai/files"
