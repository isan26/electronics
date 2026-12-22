#!/usr/bin/env bash
set -euo pipefail

binary="$(mktemp)"
trap 'rm -f "$binary"' EXIT

g++ -std=c++11 -Wall -Wextra -Werror \
    -I firmware/include \
    firmware/tests/native/test_stk500v1.cpp \
    -o "$binary"
"$binary"
