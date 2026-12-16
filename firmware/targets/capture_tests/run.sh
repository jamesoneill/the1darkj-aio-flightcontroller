#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"${CC:-gcc}" -std=c11 -O2 -pedantic -Wall -Wextra -Werror -I.. -In657 \
    -fsanitize=undefined -fno-sanitize-recover=all capture_tests/replay.c \
    n657/capture.c n657/vision.c n657/stream.c n657/line.c ../tvp5150_start.c -o "$tmp/replay"
"${CC:-gcc}" -std=c11 -O2 -pedantic -Wall -Wextra -Werror -I.. -In657 \
    -fsanitize=undefined -fno-sanitize-recover=all capture_tests/test_queue.c \
    n657/capture.c n657/vision.c n657/stream.c n657/line.c ../tvp5150_start.c -o "$tmp/queue"
"$tmp/queue"
python3 -B capture_tests/oracle.py "$tmp/replay" "$@"
