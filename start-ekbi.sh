#!/usr/bin/env bash
# =============================================================================
#  EKBI - macOS / Linux starter
#  Run:  bash start-ekbi.sh
#  The first run installs the requirements, creates the sample database,
#  starts the app and opens your browser.
# =============================================================================
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3.11+ is required. Install it with your package manager or from python.org."
  exit 1
fi

if [ ! -d venv ]; then
  echo "Creating a virtual environment..."
  python3 -m venv venv
fi
# shellcheck disable=SC1091
source venv/bin/activate

echo "Installing requirements..."
pip install --upgrade pip -q
pip install -r requirements.txt

if [ ! -f ekbi.db ]; then
  echo "Creating the sample database..."
  python3 database/seed/seed_all.py
fi

echo
echo "Starting EKBI at http://127.0.0.1:5000"
echo "Sign in with: aisha.kamal@kamal.co.za / KamalAdmin@2026"
echo "(or click 'Sign in as demo Administrator' on the login page)"
echo "Press Ctrl+C to stop the server."
echo

(
  sleep 3
  if command -v open >/dev/null 2>&1; then open http://127.0.0.1:5000
  elif command -v xdg-open >/dev/null 2>&1; then xdg-open http://127.0.0.1:5000
  fi
) &

python3 backend/run.py
