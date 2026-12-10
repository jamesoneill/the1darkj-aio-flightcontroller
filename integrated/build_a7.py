#!/usr/bin/env python3
"""Rev A7: extend A6 schematic with real pilot-video, GNSS and programming circuits.
Explicitly annotate omitted pins; do NOT infer fabrication readiness.
"""
from pathlib import Path
import sys,subprocess,uuid,json,csv,importlib.util
P=Path(__file__).resolve().parent
AUD=Path(__file__).parents[2] /'..' / 'pin_connect_audit.py'
# run dependency IO generator, which doesn't alter A6 sections
subprocess.run([sys.executable,str(P/'generate_a7_io.py')],cwd=P,check=True,stdout=subprocess.DEVNULL)
sys.path.insert(0,str(Path(__file__).parents[3]))
# hardening: exact geometry of unconnected pins from pin_connect_audit
sys.path.insert(0,str(P))
from pin_connect_audit import audit as pin_audit
oldfiles=[f for f in P.glob('0*.kicad_sch') if f.name[:2] in {f'{i:02d}' for i in range(1,9)}]
patched={}
for f in oldfiles:
  body=f.read_text();d=pin_audit(f);newmarkers=[]
  for u in d['unconnected_sample']:
   # original source has intentionally open NC/DNC: add explicit no-connect symbols
   assert u['name'] in ['NC','DNC'],('UNEXPLAINED OPEN',u)
   x,y=[z/10000 for z in u['point']]
   uid=uuid.uuid5(uuid.NAMESPACE_URL,f'A7:nc:{f.name}:{u["ref"]}:{u["pin"]}')
   newmarkers.append(f'(no_connect (at {x:.4f} {y:.4f}) (uuid {uid}))')
  if newmarkers:
   target='(embedded_fonts no))'
   assert target in body,f
   body=body.replace(target,'\n'.join(newmarkers)+'\n'+target)
  # annotate with new project's name (KiCad may still need a native reannotation pass)
  body=body.replace('the1darkj-whoop-aio-a6','the1darkj-whoop-aio-a7')
  f.write_text(body)
  patched[f.name]=len(newmarkers)

names=['01-battery-reservoir','02-regulated-power','03-flight-imu','04-flow-tof','05-camera-tap','06-vision-memory','07-four-esc','08-current-monitor','09-analogue-video','11-gnss','12-usb-swd']
root='the1darkj-whoop-aio-a7'
uid=lambda k:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/aio/a7:'+k))
lines=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {uid("root")}) (paper "A2")',
'(title_block (title "the1darkj WHOOP AIO - Rev A7 electrical hierarchy") (date "2026-12-05") (rev "A7 / DEVELOPMENT")',
' (comment 1 "Do not fabricate: complete AI and ELRS RF still absent, footprints and PCB not validated")',
' (comment 2 "11 connected/reviewed subsections; no native KiCad ERC, DRC or tested firmware"))','(lib_symbols)']
for i,name in enumerate(names):
 col=i%3;row=i//3;x=20+col*93;y=30+row*52
 lines.extend([f'(sheet (at {x} {y}) (size 72 38) (fields_autoplaced)',
 '(stroke (width 0.1524) (type default)) (fill (color 0 0 0 0))',
 f'(uuid {uid(name)})',
 f'(property "Sheetname" "{name.upper()}" (at {x+1.27} {y-1.27} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))',
 f'(property "Sheetfile" "{name}.kicad_sch" (at {x+1.27} {y+39.27} 0) (effects (font (size 1.27 1.27)) (justify left top)))',
 f'(instances (project "{root}" (path "/" (page "{i+2}")))))'])
lines.extend([f'(text "ELRS RF + AI CPU power/breakout are NOT PRESENT; no board layout or Gerbers exist" (at 20 255 0) (effects (font (size 1.0 1.0)) (justify left)) (uuid {uid("warning")}))','(embedded_fonts no))'])
(P/(root+'.kicad_sch')).write_text('\n'.join(lines)+'\n')
(P/(root+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':root+'.kicad_pro','version':1}},indent=2)+'\n')
(P/'no-connect-insertion-log.json').write_text(json.dumps({'patch_counts':patched,'total':sum(patched.values()),'remaining_unintentional_opens_expected':0},indent=2)+'\n')
print(json.dumps({'revision':'A7','sheets':len(names),'explicit_NCs_added':sum(patched.values()),'files':names},indent=2))
