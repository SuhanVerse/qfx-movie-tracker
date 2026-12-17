#!/bin/sh
# Run from the service working directory. Record only confirmed deliveries.
set -eu
: "${STATE_DIRECTORY:?Requires the qfx-watch service state directory}"
.venv/bin/python -I -B -u qfx.py watch "$@"
exec /usr/bin/touch "$STATE_DIRECTORY/sent"
