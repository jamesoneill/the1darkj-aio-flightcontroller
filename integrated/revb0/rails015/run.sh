#!/bin/sh
# Run on a clean checkout, with a fresh output directory outside it.
set -eu
[ "$#" -eq 1 ]
out=$1
d=integrated/revb0/rails015
test "$(kicad-cli version)" = 10.0.8
sh integrated/revb0/sequence015/run.sh "$out"
python3 -B "$d/trace.py" "$out/pre.xml" "$out/pre.json" > "$out/paths.json"
python3 -B "$d/test_paths.py" "$out/pre.xml" "$out/pre.json"
python3 -B firmware/targets/wiring.py "$out/pre.xml"
python3 -B "$d/shutdown.py" "$out/pre.xml" > "$out/shutdown.json"
python3 -B "$d/boot.py" "$out/pre.xml" > "$out/boot.json"
python3 -B "$d/test_shutdown.py" "$out/pre.xml" -v
python3 -B "$d/pulses.py" generate "$out"
sch="$out/buffered/the1darkj-whoop-aio.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o "$out/buffered.xml" "$sch"
rc=0
kicad-cli sch erc --exit-code-violations --severity-all --format json -o "$out/buffered.json" "$sch" || rc=$?
echo "buffered ERC status $rc"
test "$rc" -eq 5
python3 -B "$d/pulses.py" verify "$out"
