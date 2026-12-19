#!/bin/sh
# Uses "docker compose" (v2) if present, otherwise falls back to "docker-compose" (v1)
if docker compose version >/dev/null 2>&1; then
  exec docker compose "$@"
else
  exec docker-compose "$@"
fi
