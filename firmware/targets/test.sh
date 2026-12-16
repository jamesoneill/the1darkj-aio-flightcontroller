#!/bin/sh
# Native tests with synthetic sensor callbacks. Never open a hardware transport.
set -eu
case "$#" in
    0) ;;
    1) case "$1" in /*) ;; *) set -- "$PWD/$1" ;; esac ;;
    *) echo "usage: sh firmware/targets/test.sh [netlist.xml]" >&2; exit 2 ;;
esac
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
compile() {
    "${CC:-gcc}" -std=c11 -pedantic -Wall -Wextra -Werror -I.. \
        -O2 -fno-fast-math -fno-lto -fsanitize=undefined -fno-sanitize-recover=all \
        "$@" -lm -o "$work/host"
    "$work/host"
}
compile down/acquire.c ../flow_velocity.c down/test.c
compile down/acquire.c ../flow_velocity.c down/down_task.c down/test_task.c
sh tests/test_board.sh
compile -DHOST_TEST n657/line.c n657/selftest.c n657/stream.c n657/stream_probe.c n657/vision.c n657/capture.c ../tvp5150_start.c ../ai_link.c
echo "PASS synthetic BT.656 active line, sync corruption, field, CRC, decoder startup, stream age, rollover, stop, permit loss and 54-row vision crops"
echo "PASS BT.656 raw 525 and 625, 24 complete pairs across 12 alignments and 36 rejected faults"
sh capture_tests/run.sh "$@"
if [ "$#" -ne 0 ]; then
    python3 -B ../check_fc_resources.py --netlist "$1"
    python3 -B wiring.py "$1"
fi
