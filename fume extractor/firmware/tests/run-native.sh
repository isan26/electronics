#!/usr/bin/env bash
# Run from the firmware/ directory.
set -euo pipefail

binary="$(mktemp)"
trap 'rm -f "$binary"' EXIT

cc -std=c99 -Wall -Wextra -Werror \
    -I include \
    tests/native/test_fan_control.c \
    -o "$binary"
"$binary"
