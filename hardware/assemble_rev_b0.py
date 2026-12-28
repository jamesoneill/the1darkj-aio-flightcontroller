#!/usr/bin/env python3
"""Compose all recovered schematic sources into one editable engineering draft.
No native ERC or native netlist is claimed. Re-run after any lane changes.
"""
from pathlib import Path
import csv, json, re, sys, uuid, os, collections
R=Path(__file__).resolve().parents[1]; I=R/'integrated'; O=R/'hardware/rev-b0'; O.mkdir(exist_ok=True); (O/'sheets').mkdir(exist_ok=True); (O/'libraries').mkdir(exist_ok=True)
sys.path.insert(0,str(I)); from sexpr_audit import parse,children,one,audit
from pin_connect_audit import audit as pins
from revb0.lands016 import assign
from revb0.gnss067.overlay import apply as gnss_links
from revb0.clock015.buffer import apply as clock_buffer, LIB as CLOCK_LIB
from revb0.rails015.passives import apply as passive_sources
from revb0.pilot015 import apply as isolate_pilot
from revb0.aux_rail_overlay import apply as aux_overlay
from revb0.erc_boundary_overlay import apply as erc_boundary_overlay
Q=lambda s:json.dumps(str(s),ensure_ascii=False)
uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/rev-b0/assembly/'+s))
PROJECT='the1darkj-whoop-aio'; ROOT_ID=uid('root')
# Raw child extraction preserves KiCad string quoting and numeric formatting.
TOK=re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^()\s]+')
def blocks(s):
 depth=0; begin=None
 for t in TOK.finditer(s):
  if t.group()=='(':
   depth+=1
   if depth==2:begin=t.start()
  elif t.group()==')':
   if depth==2:yield s[begin:t.end()]
   depth-=1
 if depth:raise ValueError('unbalanced source')
def prop(n):return {p[1]:p[2] for p in children(n,'property')}
def libtable(src):
 return {one(l,'name')[1]:one(l,'uri')[1].replace('${KIPRJMOD}/','') for l in children(parse(src.read_text()),'lib')}
def write_table(name,entries):
 rows=[f' (lib (name {Q(k)}) (type "KiCad") (uri {Q("${KIPRJMOD}/"+v)}) (options "") (descr "Rev B0 engineering candidate"))' for k,v in sorted(entries.items())]
 (O/name).write_text('('+('sym_lib_table' if name=='sym-lib-table' else 'fp_lib_table')+' (version 7)\n'+'\n'.join(rows)+'\n)\n')
base=parse((I/'the1darkj-whoop-aio-a7.kicad_sch').read_text())
files=[prop(x)['Sheetfile'] for x in children(base,'sheet')]+['revb0/02b-elrs-supply.kicad_sch','revb0/10-elrs-rf.kicad_sch','revb0/13-ai-n657-bga.kicad_sch','revb0/14-ai-uart-isolation.kicad_sch']
files += ['revb0/primary011/16-ai-main-supply.kicad_sch','revb0/holdup018/20-ai-holdup-input.kicad_sch','revb0/brownout019/21-ai-battery-monitor.kicad_sch','revb0/aon013/17-ai-aon-supply.kicad_sch','revb0/15-ai-smps-supply.kicad_sch']
files += ['revb0/aux33027/22-ai-aux33-supply.kicad_sch']
files += ['revb0/discharge014/18-ai-discharge-monitor.kicad_sch','revb0/valid015/19-ai-primary-monitor.kicad_sch']
files += ['revb0/startup030/23-ai-startup-permission.kicad_sch']
files += ['revb0/auxdischarge032/24-ai-aux-discharge-monitor.kicad_sch']
files += ['revb0/control033/25-ai-control-reservoir.kicad_sch']
files += ['revb0/controlvalid034/26-ai-control-validity.kicad_sch']
files += ['revb0/discharge035/27-ai-switched-discharge.kicad_sch']
files += ['revb0/interlock036/28-ai-discharge-veto.kicad_sch']
files += ['revb0/retention037/29-ai-main-retention.kicad_sch']
files.sort(key=lambda f:Path(f).name)
assert len(files)==30 and len(set(files))==30
# Preserve all original source sheets. Rebind each generated child to its actual parent sheet UUID.
root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {ROOT_ID}) (paper "A1")','(title_block (title "the1darkj WHOOP AIO Rev B0 - consolidated electrical draft") (rev "B0 / NOT FOR FABRICATION") (comment 1 "30 recovered circuit sheets; power sequencer and routing unfinished"))','(lib_symbols)']
refs={}; labels=collections.defaultdict(set); missinglibs=collections.defaultdict(dict); reports=[]
sym_paths=libtable(I/'sym-lib-table'); fp_paths=libtable(I/'fp-lib-table')
# Preserve the existing RF symbol path even after the legacy A8 regenerator drops its table entry.
sym_paths.setdefault('the1darkj_RevB0_RF','revb0/the1darkj_RevB0_RF.kicad_sym')
flight_lib='The1DarkJ_B0_Flight016'
fp_paths[flight_lib]='revb0/flightland016/'+flight_lib+'.pretty'
fp_paths['The1DarkJ_B0_Flash016']='revb0/flash016/The1DarkJ_B0_Flash016.pretty'
tap_lib='The1DarkJ_B0_Tap016'
fp_paths[tap_lib]='revb0/tap016/'+tap_lib+'.pretty'
fp_paths[CLOCK_LIB]='revb0/clock015/'+CLOCK_LIB+'.pretty'
fp_paths['The1DarkJ_B0_Retention037']='revb0/retention037/The1DarkJ_B0_Retention037.pretty'
fp_paths['The1DarkJ_B0_Interlock036']='revb0/interlock036/The1DarkJ_B0_Interlock036.pretty'
fp_paths['The1DarkJ_B0_Discharge035']='revb0/discharge035/The1DarkJ_B0_Discharge035.pretty'
fp_paths['the1darkj-B0-Power010']='revb0/the1darkj-B0-Power010.pretty'
fp_paths['the1darkj-RevB0-AI']='the1darkj-RevB0-AI.pretty'
for sub in ('primary011','holdup018','brownout019','aon013','discharge014','valid015','startup030'):
 for k,v in libtable(I/'revb0'/sub/'fp-lib-table').items():
  assert k not in fp_paths
  fp_paths[k]='revb0/'+sub+'/'+v
 for k,v in libtable(I/'revb0'/sub/'sym-lib-table').items():
  assert k not in sym_paths
  sym_paths[k]='revb0/'+sub+'/'+v
# Register real bundled geometry where original library table omitted it; no guessed land patterns.
for k,v in {'Inductor_SMD':'../rev-a5-source/power-core-a5/Inductor_SMD.pretty'}.items():
 if (I/v).is_dir():fp_paths[k]=v
land_plan = assign.sites()
if fp_paths.keys() & assign.LIBS.keys() or {s['sheet'] for s in land_plan.values()} - {Path(f).name for f in files}:
 raise ValueError('Review B0 footprint libraries and target sheets')
fp_paths.update(assign.LIBS)
assign.verify(fp_paths, land_plan)
for idx,f in enumerate(files):
 source=I/f; raw=source.read_text(); name=source.name
 if name=='06-vision-memory.kicad_sch':raw=aux_overlay(raw)
 raw=erc_boundary_overlay(raw,name)
 raw=isolate_pilot(raw,name)
 raw=clock_buffer(raw,name)
 raw=passive_sources(raw,name,I,blocks,uid)
 raw=assign.apply(raw,name,land_plan)
 raw=gnss_links(raw,name,uid)
 if name == '07-four-esc.kicad_sch':
  # Each motor has three high-side AO3401As and three low-side IRLML6244s.
  for kind, digit, mpn, land in (
      ('P_MOS', 1, 'AO3401A', 'AOS_AO3401A_SOT23_DRAFT'),
      ('N_MOS', 2, 'IRLML6244TRPBF', 'Infineon_IRLML6244_Micro3_DRAFT')):
   expected = {f'Q{motor}{phase}{digit}' for motor in range(1, 5) for phase in range(3)}
   instances = [b for b in blocks(raw) if b.startswith(f'(symbol (lib_id "The1DarkJ_ESC4:{kind}")')]
   for instance in instances:
    fields = prop(parse(instance))
    if (fields['MPN'] != mpn or fields['Footprint'] != 'Package_TO_SOT_SMD:SOT-23'
        or fields['Reference'] not in expected):
     raise ValueError('Review ESC switch package at ' + fields['Reference'])
    expected.remove(fields['Reference'])
    raw = raw.replace(instance, instance.replace(Q(fields['Footprint']), Q('WhoopAIO:' + land)))
   if expected:
    raise ValueError(f'Missing {kind} switches: {sorted(expected)}')
 if name == '03-flight-imu.kicad_sch':
  flight_parts = (
   ('U101', 'AT32F435CGU7', 'AIO_FC:AT32F435CGU7_QFN48_6x6_P0.4_EP3.17',
    'Artery_AT32F435CxU7_QFN48_DRAFT', 'Artery component library V1.2 candidate; validate pad clearance and stencil.'),
   ('U102', 'ICM-42688-P', 'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
    'TDK_ICM42688P_LGA14_DRAFT', 'TDK terminal-sized land candidate; verify assembly process and physical axis alignment.'))
  for ref, mpn, old_land, new_land, note in flight_parts:
   instance, = [b for b in blocks(raw) if b.startswith(f'(symbol (lib_id "AIO_FC:{mpn}")')]
   fields = prop(parse(instance))
   if (fields['Reference'], fields['Manufacturer Part Number'], fields['Value'], fields['Footprint']) != (ref, mpn, mpn, old_land):
    raise ValueError('Unexpected flight package assignment at ' + ref)
   updated = instance.replace(Q(old_land), Q(flight_lib+':'+new_land)).replace(Q(fields['Engineering note']), Q(note))
   raw = raw.replace(instance, updated.replace('(property "Manufacturer Part Number"', '(property "MPN"'))
  # Issue 63: scope the reflow lands to U102's bypasses, leaving other
  # users of the generic capacitor library and the A-series source intact.
  bypasses = (
   ('C201', '100nF', '0402_1005Metric', 'GRM155R71C104KA88D', 'GRM155R71C104KA88D',
    'https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM155R71C104KA88-01.pdf'),
   ('C202', '2.2uF X7R', '0603_1608Metric', '', 'C1608X7R1A225K080AC',
    'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1A225K080AC'),
   ('C203', '10nF X7R', '0402_1005Metric', '', 'C1005X7R1E103K050BB',
    'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X7R1E103K050BB'))
  for ref, value, package, original, mpn, datasheet in bypasses:
   instance, = [b for b in blocks(raw) if b.startswith('(symbol (lib_id "Device:C")')
                and f'(property "Reference" "{ref}"' in b]
   fields = prop(parse(instance))
   if ('MPN' in fields or (fields['Value'], fields['Footprint'], fields['Manufacturer Part Number'],
       fields['Datasheet']) != (value, 'Capacitor_SMD:C_'+package, original, '')):
    raise ValueError('Review changed gyro bypass source at ' + ref)
   module = 'IMU_'+package.split('_')[0]+'_DRAFT'
   if not (I/fp_paths[flight_lib]/(module+'.kicad_mod')).is_file():
    raise ValueError('Missing gyro bypass geometry at ' + ref)
   updated = instance
   for key, target, text in (
       ('Manufacturer Part Number', 'MPN', mpn), ('Footprint', 'Footprint', flight_lib+':'+module),
       ('Datasheet', 'Datasheet', datasheet),
       ('Engineering note', 'Engineering note', 'U102 X7R candidate only. Verify effective capacitance and assembly.')):
    marker = f'(property {Q(key)} {Q(fields[key])} '
    if updated.count(marker) != 1:
     raise ValueError('Ambiguous field ' + key + ' at ' + ref)
    updated = updated.replace(marker, f'(property {Q(target)} {Q(text)} ')
   raw = raw.replace(instance, updated)
 if name == '05-camera-tap.kicad_sch':
  # The legacy camera source leaves U302's land blank. Bind the RUT drawing
  # on the B0 instance only, keeping the original A-series source intact.
  tap, = [b for b in blocks(raw) if b.startswith('(symbol (lib_id "WhoopVision:TMUX1072RUT")')]
  fields = prop(parse(tap))
  if (fields['Reference'], fields['Value'], fields['Footprint']) != ('U302','TMUX1072RUTR','') or 'MPN' in fields:
   raise ValueError('Review U302 identity and footprint before applying the B0 RUT assignment')
  blank = '(property "Footprint" ""'
  if tap.count(blank) != 1:
   raise ValueError('Expected one blank U302 footprint')
  updated = tap.replace(blank, '(property "Footprint" "' + tap_lib + ':TI_RUT0012A_TMUX1072_DRAFT"')
  mpn = '(property "MPN" "TMUX1072RUTR" (at 224.79 59.69 0) (effects (font (size 1 1)) (hide yes)))'
  raw = raw.replace(tap, updated.replace('(property "Datasheet"', mpn + '\n(property "Datasheet"'))
 d=parse(raw); sid=uid('sheet/'+f); path=f'/{ROOT_ID}/{sid}'
 # Existing sheets use global labels rather than hierarchy ports; no new connections invented.
 raw,n=re.subn(r'\(project\s+"[^"\n]+"\s+\(path\s+"[^"\n]+"\s+\(reference\s+',f'(project "{PROJECT}" (path "{path}" (reference ',raw)
 assert n==len(children(d,'symbol')),(name,n,len(children(d,'symbol')))
 dest=O/'sheets'/name; dest.write_text(raw)
 x=20+(idx%3)*100;y=30+(idx//3)*46
 root.append(f'''(sheet (at {x} {y}) (size 83 32) (fields_autoplaced) (stroke (width 0.1524) (type default)) (fill (color 0 0 0 0)) (uuid {sid})
 (property "Sheetname" {Q(name[:-10].upper())} (at {x+1.27} {y-1.27} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Sheetfile" {Q('sheets/'+name)} (at {x+1.27} {y+33.27} 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (instances (project "{PROJECT}" (path "/{ROOT_ID}" (page "{idx+2}")))))''')
 for label in children(d,'global_label'):labels[label[1]].add(name)
 for inst in children(d,'symbol'):
  p=prop(inst); ref=p['Reference']; assert ref not in refs,('duplicate reference',ref)
  refs[ref]=(name,p,inst,path)
 # Make missing custom symbol libraries available by extracting exact embedded symbols.
 libraw=next(b for b in blocks(raw) if b.startswith('(lib_symbols'))
 for block in blocks(libraw):
  parsed=parse(block)
  if parsed[0]!='symbol' or ':' not in parsed[1]:continue
  prefix,symbol=parsed[1].split(':',1)
  if prefix in sym_paths:continue
  text=re.sub(r'^\(symbol\s+"(?:\\.|[^"\\])*"',f'(symbol {Q(symbol)}',block,count=1)
  previous=missinglibs[prefix].get(symbol)
  if previous and parse(previous)!=parse(text):raise ValueError(f'Conflicting cached symbol {prefix}:{symbol}')
  missinglibs[prefix][symbol]=text
 geometry=audit(dest); pin_report=pins(dest)
 reports.append({'sheet':name,'symbol_instances':n,'pins':pin_report['pin_total'],'geometry_conflicts':geometry['copper_short_conflicts'],'no_connect_conflicts':geometry['no_connect_conflicts'],'unconnected_pins':pin_report['unconnected_pin_count'],'unknown_symbols':pin_report['unknown_symbols'],'mirrored_skipped':pin_report['mirrored_skipped']})
# The root page uses sheet_instances. Only child sheets use project instance records.
root.extend(['(sheet_instances (path "/" (page "1")))','(embedded_fonts no))'])
(O/(PROJECT+'.kicad_sch')).write_text('\n'.join(root)+'\n')
(O/(PROJECT+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':PROJECT+'.kicad_pro','version':1}},indent=2)+'\n')
for prefix,defs in missinglibs.items():
 assert re.fullmatch(r'[A-Za-z0-9_-]+',prefix)
 (O/'libraries'/f'{prefix}.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor")\n'+'\n'.join(defs.values())+'\n)\n')
syms={k:Path(os.path.relpath(I/v,O)).as_posix() for k,v in sym_paths.items()}
syms.update({k:'libraries/'+k+'.kicad_sym' for k in missinglibs})
write_table('sym-lib-table',syms); write_table('fp-lib-table',{k:Path(os.path.relpath(I/v,O)).as_posix() for k,v in fp_paths.items()})
rows=[]
for ref,(name,p,inst,path) in sorted(refs.items()):
 on_board=one(inst,'on_board')!=['on_board','no']; in_bom=one(inst,'in_bom')!=['in_bom','no']; dnp=one(inst,'dnp')==['dnp','yes']; fp=p.get('Footprint',''); prefix,_,short=fp.partition(':'); footprint_file=(I/fp_paths[prefix]/(short+'.kicad_mod')) if prefix in fp_paths and short else None
 # A name containing DRAFT is not proof that the named KiCad file exists.
 status = assign.inventory_status(on_board, fp, footprint_file)
 rows.append({'sheet':name,'reference':ref,'value':p['Value'],'footprint':fp,'on_board':int(on_board),'fitted_per_board':int(on_board and in_bom and not dnp),'quantity_four_boards':4*int(on_board and in_bom and not dnp),'dnp':int(dnp),'footprint_check':status,'footprint_path':footprint_file.relative_to(R).as_posix() if footprint_file and footprint_file.is_file() and footprint_file.is_relative_to(R) else (Path(os.path.relpath(footprint_file,R)).as_posix() if footprint_file and footprint_file.is_file() else ''),'candidate_mpn':p.get('MPN',''),'production_approved':'NO'})
with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
report={'status':'ENGINEERING ONLY; native ERC not run','root':(O/(PROJECT+'.kicad_sch')).relative_to(R).as_posix(),'sheets':reports,'symbol_instances':len(refs),'unique_references':len(refs),'on_board':sum(r['on_board'] for r in rows),'fitted_bom':sum(r['fitted_per_board'] for r in rows),'footprint_status':dict(collections.Counter(r['footprint_check'] for r in rows if r['on_board'])),'cross_sheet_global_labels':{k:sorted(v) for k,v in sorted(labels.items()) if len(v)>1},'single_sheet_labels':{k:next(iter(v)) for k,v in sorted(labels.items()) if len(v)==1},'missing_physical_power_sequencer':True}
(R/'validation/b0-assembly-static.json').write_text(json.dumps(report,indent=2)+'\n')
if any(x[k] for x in reports for k in ('geometry_conflicts','no_connect_conflicts','unconnected_pins','unknown_symbols','mirrored_skipped')):
 raise SystemExit('Static schematic audit failed; inspect validation/b0-assembly-static.json')
print('Consolidated',len(files),'sheets;',len(refs),'unique symbol references;',report['on_board'],'on-board symbols;',report['fitted_bom'],'fitted BOM entries;',report['footprint_status'])
