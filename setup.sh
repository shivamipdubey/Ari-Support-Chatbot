#!/bin/sh
# One-time setup for the Ari student support chatbot (macOS or Linux).
# Usage: ./setup.sh        Then: .venv/bin/streamlit run ui/app.py
set -e
cd "$(dirname "$0")"

PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3, 11), "Python 3.11 or newer is required"'

echo "1/5 Creating .venv and installing requirements (torch makes this a few minutes the first time)"
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

echo "2/5 Settings file"
if [ ! -f .env ]; then
  cp .env.example .env
  echo "    Created .env from .env.example. Put your NVIDIA_API_KEY in it before using the chat."
else
  echo "    .env already exists, left as it is."
fi

echo "3/5 Building the resource index and downloading the local models (embeddings, name redaction)"
.venv/bin/python -m app.retrieve
.venv/bin/python -c "from app import pii; pii.redact('My name is Test Person')" >/dev/null

echo "4/5 Running the offline tests (fake model, no API key needed)"
.venv/bin/python -m pytest -q

echo "5/5 Optional: block pushes that fail the regression gates"
git config core.hooksPath .githooks 2>/dev/null && echo "    pre-push hook enabled" || true

echo
echo "Done. Start the chat:        .venv/bin/streamlit run ui/app.py"
echo "Counselor dashboard:         http://localhost:8501/?page=counselor  (password: COUNSELOR_PASSWORD in .env)"
