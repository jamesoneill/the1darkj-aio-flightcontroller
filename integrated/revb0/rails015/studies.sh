#!/bin/sh
# Disposable copy for the older generators, which rewrite files during their tests.
set -eu
[ "$#" -eq 1 ]
out=$(realpath "$1")
test -f "$out/pre.xml"
r=integrated/revb0
c=$r/clock015
python3 -B "$c/test_clock_power.py" -v
python3 -B "$c/clock_power.py" --pinmap "$r/13-ai-n657-pinmap.csv" > "$out/camera-clock.json"
python3 -B "$c/generate_land.py" --check
base=hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb
study=hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb
/usr/bin/python3 -B "$c/test_land.py" --board "$study"
/usr/bin/python3 -B "$c/test_route_native.py" "$base" "$study" "$out/pre.xml"
for version in base clock; do
    pcb=$base
    if [ "$version" = clock ]; then pcb=$study; fi
    rc=0
    kicad-cli pcb drc --severity-all --exit-code-violations --format json -o "$out/$version-drc.json" "$pcb" || rc=$?
    echo "$version optional study DRC status $rc"
    test "$rc" -eq 5
    python3 -B - "$out/$version-drc.json" <<'PY'
import json, sys
from collections import Counter
report = json.load(open(sys.argv[1]))
for key in ("violations", "unconnected_items", "schematic_parity"):
    print(key, Counter(row["severity"] for row in report.get(key, [])))
print("Study only. No schematic parity requested on this partial board.")
PY
done
mkdir "$out/comparison"
cp -R integrated "$out/comparison/"
cd "$out/comparison/$r"
for testfile in test_ai_smps_supply.py primary011/test_ai_main_supply.py aon013/test_aon.py \
    discharge014/test_discharge.py valid015/test_valid.py holdup018/test_input_budget.py \
    holdup018/test_holdup.py brownout019/test_brownout.py; do
    python3 -B "$testfile" -v
done
