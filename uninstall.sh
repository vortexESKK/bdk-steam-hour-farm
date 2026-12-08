#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"

echo "==> Removendo BDK Steam Hour Farm..."
bash "$ROOT/packaging/uninstall.sh"

echo "O programa foi removido."
echo "Suas configurações e AppIDs foram preservados."
