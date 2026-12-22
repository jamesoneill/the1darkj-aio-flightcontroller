#!/usr/bin/env python3
"""Reconstruct reference PCB connectivity as editable, pad-level KiCad draft.
No native ERC or RF design approval; all pin electrical types deliberately passive.
"""
import csv,json,re,uuid,shutil
from pathlib import Path
R=Path(__file__).resolve().parent.parent
I=R/'integrated'; OUT=I/'revb0'; OUT.mkdir(exist_ok=True)
PROJECT='the1darkj-whoop-aio-b0-rf-review'; LIB='the1darkj_RevB0_RF'; Q=json.dumps
U=lambda x:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/rf006/'+x))
SHEET_ID=U('hierarchy-sheet'); ROOT_ID='abe94594-b076-5c9a-8783-5705bd0de1f2'
SKIP={'U1','C1','J7'}

def source():
    rows=[]
    for line in (R/'rf/anyleaf-single-radio-padmap.tsv').read_text().splitlines():
        if not line or line.startswith('#'):continue
        ref,value,fp,pins=line.split('\t')
        rows.append((ref,value,fp,[tuple(p.split(':',2)) for p in pins.split('|')]))
    return rows

def mapped(ref,net):
    if net=='-' or net.startswith('unconnected-'):return None
    if net=='GND':return 'GND'
    if net=='/RX':return 'FC_ELRS_TX'
    if net=='/TX':return 'FC_ELRS_RX'
    if net=='+3V3' or (ref=='J4' and net=='/PWR_IN'):return '+3V3_ELRS'
    if net=='/PWR_IN':raise ValueError('unexpected legacy input')
    return 'ELRS_'+re.sub('[^A-Za-z0-9_]+','_',net.lstrip('/')).strip('_').upper()

def refmap(ref):return re.sub(r'\d+',lambda m:str(1000+int(m.group())),ref)

def build():
    src=source(); rows=[r for r in src if r[0] not in SKIP]
    assert len(src)==49 and len(rows)==46
    lib=[]; inst=[]; audit=[]; bom=[]
    # A1 page: ICs in distinct columns, remaining components grid below.
    small=0
    large={'U2':(103,99),'U3':(300,99),'U6':(497,99)}
    for ref,val,fp,pins in rows:
        dst=refmap(ref); name=dst+'_PADMAP'; ident=LIB+':'+name
        n=(len(pins)+1)//2; w=17.78 if ref in large else 10.16
        h=max(5.08,(n+1)*1.27); coords={}
        if ref in large:x,y=large[ref]
        else:
            x=75+(small%5)*150;y=169+(small//5)*37;small+=1
        # Snap each symbol origin once. Its wires, labels and NC markers follow
        # the same local pin offsets on the KiCad 50 mil connection grid.
        x, y = (round(round(v / 1.27) * 1.27, 2) for v in (x, y))
        base=[f'(symbol {Q(ident)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
            f'(property "Reference" {Q(re.sub(r"[0-9]+","",ref))} (at 0 {h+5.08:.2f} 0) (effects (font (size 1 1))))',
            f'(property "Value" {Q(name)} (at 0 {h+2.54:.2f} 0) (effects (font (size 1 1))))',
            f'(symbol {Q(name+"_0_1")} (rectangle (start {-w} {h:.2f}) (end {w} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol {Q(name+"_1_1")}']
        for j,(num,pin,net) in enumerate(pins):
            side=j>=n; row=j-n if side else j; px=(w+2.54)*(1 if side else -1); py=round((n-1)*1.27-row*2.54,2)
            # Unknown SE2431 pads and unconnected pins retained as observed, not assumed manufacturer NC.
            label='UNVERIFIED_PAD' if pin=='?' else pin
            base.append(f'(pin passive line (at {px:.2f} {py:.2f} {180 if side else 0}) (length 2.54) (name {Q(label)} (effects (font (size 0.85 0.85)))) (number {Q(num)} (effects (font (size 0.85 0.85)))))')
            coords[num]=(round(x+px,2),round(y-py,2),side)
        lib+=base+['))']
        inst += [f'(symbol (lib_id {Q(ident)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(dst)})',f'(property "Reference" {Q(dst)} (at {x} {y-h-5.08:.2f} 0) (effects (font (size 1 1))))',f'(property "Value" {Q(val)} (at {x} {y-h-2.54:.2f} 0) (effects (font (size 1 1))))',f'(property "Footprint" {Q(fp)} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))']
        for num,pin,net in pins:inst.append(f'(pin {Q(num)} (uuid {U(dst+"/pin/"+num)}))')
        inst.append(f'(instances (project {Q(PROJECT)} (path "/{ROOT_ID}/{SHEET_ID}" (reference {Q(dst)}) (unit 1)))))')
        for num,pin,net in pins:
            sx,sy,side=coords[num]; target=mapped(ref,net); k=dst+'/'+num
            audit.append([ref,dst,num,pin,net,target or '', 'SOURCE_OPEN_REVIEW' if target is None else 'DRAFT'])
            if target is None:inst.append(f'(no_connect (at {sx} {sy}) (uuid {U(k+"/nc")}))');continue
            ex=round(sx+(5.08 if side else -5.08),2)
            inst += [f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(k+"/wire")}))',f'(global_label {Q(target)} (shape passive) (at {ex} {sy} 0) (effects (font (size 0.85 0.85)) (justify {"left" if side else "right"} bottom)) (uuid {U(k+"/label")}))']
        bom.append([ref,dst,val,fp,1,4,'DRAFT / sourcing and land pattern unverified'])
    notes=['DRAFT ONLY - 3V3_ELRS supply deliberately has no source; never tie directly to 1S or AI rail.', 'Reference PCB pad-net graph, not a verified manufacturer symbol library. All pins passive; native ERC pending.', 'U1004 schematic hidden pin 5 absent from reference PCB; U1006 unnamed pads and U1003 VDD_RTC need vendor review.', 'ELRS_ANT_TRACE is a PCB-dependent ESP RF antenna; not implemented. Two SX antenna ports retained for matching review.', 'Upstream: AnyLeaf ELRS hardware 7302cdf; MIT (c) 2023 AnyLeaf LLC. No routing or manufacturing authorization.']
    for i,note in enumerate(notes):inst.append(f'(text {Q(note)} (at 20 {510+i*6} 0) (effects (font (size 1.2 1.2)) (justify left)) (uuid {U("note"+str(i))}))')
    (OUT/'10-elrs-rf.kicad_sch').write_text('\n'.join([f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {U("sheet")}) (paper "A1")','(title_block (title "the1darkj Rev B0 ELRS reference circuit adaptation") (rev "ENGINEERING DRAFT / NOT PRINTABLE"))','(lib_symbols',*lib,')',*inst,'(embedded_fonts no))'])+'\n')
    # Standalone symbols for library-based editing; embedded copies are also retained.
    (OUT/(LIB+'.kicad_sym')).write_text('\n'.join(['(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor")',*[l.replace('"'+LIB+':','"',1) if l.startswith('(symbol "'+LIB+':') else l for l in lib],')'])+'\n')
    table=I/'sym-lib-table';t=table.read_text()
    if '(name "'+LIB+'")' not in t:
        ent=' (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/revb0/'+LIB+'.kicad_sym") (options "") (descr "reference pad graph draft, passive pin types"))\n'
        table.write_text(t.rstrip()[:-1]+ent+')\n')
    root=(I/'the1darkj-whoop-aio-a7.kicad_sch').read_text().replace('the1darkj-whoop-aio-a7',PROJECT)
    entry=f'''(sheet (at 299 186) (size 72 38) (fields_autoplaced)
(stroke (width 0.1524) (type default)) (fill (color 0 0 0 0)) (uuid {SHEET_ID})
(property "Sheetname" "10-ELRS-RF / DRAFT" (at 300.27 184.73 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
(property "Sheetfile" "revb0/10-elrs-rf.kicad_sch" (at 300.27 225.27 0) (effects (font (size 1.27 1.27)) (justify left top)))
(instances (project {Q(PROJECT)} (path "/" (page "14")))))
'''
    root=root.replace('(embedded_fonts no))',entry+'(embedded_fonts no))').replace('ELRS RF + AI CPU power/breakout are NOT PRESENT; no board layout or Gerbers exist','ELRS pad-net draft present; supply, RF layout and AI remain incomplete; NOT FOR FABRICATION').replace('Rev A7 electrical hierarchy','Rev B0 RF review hierarchy').replace('A7 / DEVELOPMENT','B0 / RF DRAFT').replace('Do not fabricate: complete AI and ELRS RF still absent, footprints and PCB not validated','Do not fabricate: ELRS supply, RF/AI, footprints and PCB not validated')
    (I/(PROJECT+'.kicad_sch')).write_text(root);shutil.copyfile(I/'the1darkj-whoop-aio-a7.kicad_pro',I/(PROJECT+'.kicad_pro'))
    for file,header,data in [('10-elrs-pinmap.csv',['source_ref','aio_ref','pad','source_pin','source_net','aio_net','review'],audit),('10-elrs-bom-draft.csv',['source_ref','aio_ref','value','reference_footprint','per_board','four_boards','status'],bom)]:
        with (OUT/file).open('w',newline='') as f: wri=csv.writer(f,lineterminator="\n");wri.writerow(header);wri.writerows(data)
    print(f'{len(rows)} reference components, {len(audit)} pads, {sum(bool(a[5]) for a in audit)} connected, source opens retained; 3 components removed; NO FABRICATION')
if __name__=='__main__':build()
