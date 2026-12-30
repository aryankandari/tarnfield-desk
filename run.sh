#!/bin/sh
# Starts this project's own Postgres (in .postgres, port 5440) if it isn't running, then the app on port 8000.
# Ctrl+C stops the app. To stop Postgres too: /Library/PostgreSQL/15/bin/pg_ctl -D .postgres stop
set -e
cd "$(dirname "$0")"
PG_BIN="${PG_BIN:-/Library/PostgreSQL/15/bin}"

if [ ! -d .postgres ]; then
    echo "There is no .postgres folder here. Follow 'Run it on your machine' in README.md instead." >&2
    exit 1
fi
if ! "$PG_BIN/pg_ctl" -D .postgres status >/dev/null; then
    "$PG_BIN/pg_ctl" -D .postgres -l .postgres/server.log -w start >/dev/null
fi
exec .venv/bin/uvicorn app.main:app --port 8000
