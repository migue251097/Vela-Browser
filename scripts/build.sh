#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
bash "$ROOT/scripts/prepare-resumable.sh"
bash "$ROOT/scripts/compile-resumable.sh"
