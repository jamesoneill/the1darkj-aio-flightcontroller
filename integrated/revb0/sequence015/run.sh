#!/bin/sh
# From the repository root, pass a fresh directory outside the checkout.
set -eu
[ "$#" -eq 1 ]
d=integrated/revb0/sequence015
out=$1
mkdir "$out"
kicad-cli version
python3 -B "$d/generate.py" "$out/study"
cmp "$d/30-ai-sequencer.kicad_sch" "$out/study/sheets/30-ai-sequencer.kicad_sch"
cmp "$d/sequencer-bom-delta.csv" "$out/study/sequencer-bom-delta.csv"
for version in pre study; do
    folder=hardware/rev-b0
    if [ "$version" = study ]; then folder="$out/study"; fi
    sch=$folder/the1darkj-whoop-aio.kicad_sch
    kicad-cli sch export netlist --format kicadxml -o "$out/$version.xml" "$sch"
    rc=0
    kicad-cli sch erc --exit-code-violations --severity-all --format json -o "$out/$version.json" "$sch" || rc=$?
    echo "$version ERC status $rc"
    [ "$rc" = 5 ]
done
python3 -B "$d/check.py" "$out"
sha256sum "$out/study/sheets/30-ai-sequencer.kicad_sch" "$out/study/sheets/13-ai-n657-bga.kicad_sch" "$out/study/sequencer-bom-delta.csv"
