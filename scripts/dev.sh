#!/usr/bin/env bash
# One-command local development: starts the backend and frontend together.
#   ./scripts/dev.sh
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRONTEND_DIR="$(cd "$BACKEND_DIR/../opencircle_frontend" 2>/dev/null && pwd || true)"

if [[ -z "$FRONTEND_DIR" || ! -f "$FRONTEND_DIR/package.json" ]]; then
  echo "Could not find opencircle_frontend next to opencircle_backend." >&2
  exit 1
fi

if [[ ! -f "$BACKEND_DIR/.env" ]]; then
  echo "Creating opencircle_backend/.env with a fresh encryption key..."
  key="$(cd "$BACKEND_DIR" && uv run --with cryptography python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
  cat > "$BACKEND_DIR/.env" <<EOF
SERVER_HOST=127.0.0.1
SERVER_PORT=8000
RELOAD=true
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ENCRYPTION_KEY=$key
DATABASE_URL=sqlite:///./opencircle.db
EOF
fi

if [[ ! -f "$FRONTEND_DIR/.env" ]]; then
  echo "VITE_API_URL=http://127.0.0.1:8000" > "$FRONTEND_DIR/.env"
fi

echo "Installing backend dependencies..."
(cd "$BACKEND_DIR" && uv sync)

if command -v bun >/dev/null 2>&1; then
  echo "Installing frontend dependencies with bun..."
  (cd "$FRONTEND_DIR" && bun install)
  FRONTEND_CMD=(bun run dev)
else
  echo "Installing frontend dependencies with npm..."
  (cd "$FRONTEND_DIR" && npm install)
  FRONTEND_CMD=(npm run dev)
fi

cleanup() {
  trap - EXIT INT TERM
  kill 0 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting backend on http://127.0.0.1:8000 and frontend on http://localhost:5173 ..."
(cd "$BACKEND_DIR" && uv run dev) &
(cd "$FRONTEND_DIR" && "${FRONTEND_CMD[@]}") &
wait
