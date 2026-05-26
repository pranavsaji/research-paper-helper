#!/bin/bash
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

echo "=== Research Paper Helper ==="

# Check .env
if [ ! -f "$ROOT/.env" ]; then
  echo "⚠️  No .env file found. Copying .env.example → .env"
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "📝 Add your ANTHROPIC_API_KEY to .env before proceeding"
  exit 1
fi

# Install Python deps
echo "Installing backend dependencies..."
cd "$BACKEND"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -r requirements.txt

# Start backend
echo "Starting FastAPI backend on :8000 ..."
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

# Start frontend
echo "Starting Next.js frontend on :3000 ..."
cd "$FRONTEND"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅  Backend:  http://localhost:8000"
echo "✅  Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
