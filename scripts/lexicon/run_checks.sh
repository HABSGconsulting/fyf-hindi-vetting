#!/usr/bin/env bash
# Rebuild the batches and validate them. Never pipe this: the exit status is the gate.
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 -B scripts/lexicon/make_batch.py > /dev/null
python3 -B scripts/lexicon/validate_batch.py
