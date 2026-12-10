#!/usr/bin/env bash
# Crée l'environnement virtuel Python 3.11 de PulmoAI (Linux, macOS, Git Bash).
# Utilisation, depuis la racine du projet : bash scripts/setup_env.sh
set -euo pipefail

PYTHON="${PYTHON:-}"
if [ -z "$PYTHON" ]; then
  for candidate in python3.11 python3.12 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then PYTHON="$candidate"; break; fi
  done
fi
"$PYTHON" -c 'import sys; assert sys.version_info >= (3, 11), "Python 3.11 ou supérieur est requis"'
echo "Python $("$PYTHON" --version) utilisé pour créer venv"

"$PYTHON" -m venv venv
venv/bin/python -m pip install --upgrade pip setuptools wheel
venv/bin/python -m pip install -r requirements.txt
venv/bin/python -c "import pandas, requests, yaml; print('OK')"
echo "Environnement prêt. Activez-le avec : source venv/bin/activate"
