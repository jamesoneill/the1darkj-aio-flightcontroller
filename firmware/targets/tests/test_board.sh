#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
"${CC:-gcc}" -std=c11 -pedantic -O2 -fno-fast-math -Wall -Wextra -Werror \
    -fsanitize=undefined -fno-sanitize-recover=all -I.. -Idown \
    down/board.c down/acquire.c ../flow_velocity.c tests/test_board.c -lm -o "$d/test"
n=$("$d/test" 0 0)
for m in 1 2 3 4 5 6 7 8 9 10 11 12; do "$d/test" "$m" 0 >/dev/null; done
for f in $(seq 1 "$n"); do "$d/test" 0 "$f"; done
printf 'PASS synthetic startup and rollover, 11 rejection cases, range stream counter replay and rollover, and %s individual transport failures\n' "$n"
