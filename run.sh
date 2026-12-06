#!/usr/bin/env bash
# Start the vocabulary server on 0.0.0.0:8642.
cd "$(dirname "$0")" || exit 1
exec python3 src/server.py
