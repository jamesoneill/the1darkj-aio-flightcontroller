#!/usr/bin/env bash
set -euo pipefail
work_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
board_file="$work_dir/whoop-aio-rev-a4-mechanical.kicad_pcb"
/usr/bin/python3 "$work_dir/generate_mechanical.py"
kicad-cli pcb export step --board-only --force --user-origin '100x100mm' --output "$work_dir/whoop-aio-outline-TARGET.step" "$board_file"
kicad-cli pcb export svg --layers F.Cu,F.SilkS,Edge.Cuts --mode-single --page-size-mode 2 --exclude-drawing-sheet -o "$work_dir/plots/front-native.svg" "$board_file"
kicad-cli pcb export svg --layers B.Cu,B.SilkS,Edge.Cuts --mode-single --mirror --page-size-mode 2 --exclude-drawing-sheet -o "$work_dir/plots/back-native.svg" "$board_file"
kicad-cli pcb export svg --layers Dwgs.User,User.1,User.2,Edge.Cuts --mode-single --black-and-white --page-size-mode 2 --exclude-drawing-sheet -o "$work_dir/plots/dimensioned-native.svg" "$board_file"
kicad-cli pcb render --width 1600 --height 1400 --side top --background opaque --quality high --use-board-stackup-colors --output "$work_dir/renders/top-native.png" "$board_file"
kicad-cli pcb render --width 1400 --height 1400 --side bottom --background opaque --quality high --use-board-stackup-colors --output "$work_dir/renders/bottom-native.png" "$board_file"
kicad-cli pcb render --width 1600 --height 1400 --side top --rotate '25,0,25' --zoom 0.85 --background opaque --quality high --use-board-stackup-colors --output "$work_dir/renders/isometric-native.png" "$board_file"
python3 "$work_dir/compose_review.py"
REVIEW_DIR="$work_dir" node - <<'JS'
const sharp=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/sharp');
const path=process.env.REVIEW_DIR;
(async()=>{
  for (const name of ['front-native','back-native']) {
    await sharp(path+'/plots/'+name+'.svg',{density:600}).flatten({background:'white'}).png().toFile(path+'/plots/'+name+'.png');
  }
  await sharp(path+'/dimensioned-mechanical.svg',{density:600}).flatten({background:'white'}).png().toFile(path+'/dimensioned-mechanical.png');
  await sharp(path+'/mechanical-review.svg').png().toFile(path+'/mechanical-review.png');
})();
JS
