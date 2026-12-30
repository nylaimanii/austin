#!/bin/bash
#   bash start.sh          sets up the first time, then austin trains, gets filmed, and shows up in your browser
#   bash start.sh stop     stops everything. nothing is lost
cd "$(dirname "$0")" || exit 1; D="$PWD"
if [ "$1" = stop ]; then tmux kill-session -t austin 2>/dev/null; echo "stopped. he picks up where he left off next time."; exit; fi
if [ ! -f .ready ]; then
  echo "setting up. a few minutes, only the first time."; set -e
  command -v brew >/dev/null || { echo "homebrew isn't installed, tell claude"; exit 1; }
  for t in tmux ffmpeg node; do command -v $t >/dev/null || brew install $t; done
  PY=$(command -v python3.12 || command -v python3.13 || true); [ -n "$PY" ] || { brew install python@3.12; PY="$(brew --prefix python@3.12)/bin/python3.12"; }
  [ -x .venv/bin/python ] || "$PY" -m venv .venv; .venv/bin/pip install -q --upgrade pip; .venv/bin/pip install -q "mujoco>=3.3" numpy "torch>=2.4"; npm install --silent --no-fund --no-audit
  [ -d "/Applications/Google Chrome.app" ] || npx playwright-core install chromium
  [ -f .env ] || { [ -f "$HOME/frank/.env" ] && cp "$HOME/frank/.env" .env; } || true      # same telegram bot as frank
  .venv/bin/python -c "from austin.env import Env; Env(2,5); print('austin is alive')"; set +e
  if [ ! -d .git ]; then git init -q -b main; git add -A; git commit -q -m "austin is born"; git remote add origin https://github.com/nylaimanii/austin.git; git push -q -u origin main || echo "github push didn't work. everything else is fine, send claude a screenshot"; fi
  touch .ready
fi
if ! tmux has-session -t austin 2>/dev/null; then
  tmux new-session -d -s austin -x 200 -y 50 -c "$D" "while [ ! -f runs/DONE ]; do .venv/bin/python -u -m austin.train; sleep 5; done; echo; echo 'austin is done. he can vacuum.'; exec bash"
  tmux split-window -h -t austin -c "$D" "while true; do .venv/bin/python -u -m austin.server; sleep 3; done"; tmux split-window -v -t austin -c "$D" "sleep 8; while true; do node film.mjs --watch; sleep 10; done"; tmux set -t austin mouse on
  command -v caffeinate >/dev/null && tmux new-window -d -t austin -n awake "caffeinate -dis"; sleep 4; command -v open >/dev/null && open http://localhost:4700
fi
if [ -n "$TMUX" ]; then echo "austin is running. watch him: http://localhost:4700"; else tmux attach -t austin; fi
