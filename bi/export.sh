#!/usr/bin/env bash
# Export the Rush_BI views for Tableau. Usage: bi/export.sh [output-dir]
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 bi/export.py "$@"
