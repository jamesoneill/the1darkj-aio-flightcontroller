"""Nuron Rev B0 #17 regulator and FC return paths on a separate KiCad study."""
import sys, uuid, hashlib, json, shutil, subprocess, math
from pathlib import Path
import pcbnew as pcb
NAME='TOOTHPICK-48-STUDY'
KEY=Path('hardware/rev-b0')/(NAME+'.kicad_pcb')
FC='+3V3_FC'
def require(cond,*msg):
    if not cond: raise ValueError(msg)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(source,dest):
    require(not dest.exists() and not dest.is_relative_to(source),'Choose a new destination outside the source')
    require(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in source.rglob('*')),
            'Study must contain only regular files and directories')
    require(digest(source/KEY)=='e865c1721ad95750be19c144dffecf9cd8e6263c6209e90de5b45435c2a5fec3','Wrong PCB')
    require(digest((source/KEY).with_suffix('.kicad_pro'))=='6b6397099ede548f348e550287c28ea5298b939608ea58484f39b6963bee830a','Wrong project')
    require(digest(source/'locations.json')=='2f1fccc83c5b8cffa57e82b79268223c49435f220ea5a755f78fd812d604056d','Wrong locations')
    shutil.copytree(source,dest,ignore=shutil.ignore_patterns('nets.csv','copper017','*.kicad_prl'))
    out=dest/'return-evidence'
    out.mkdir()
    board=dest/KEY
    b=pcb.LoadBoard(str(board))
    data=json.loads((dest/'locations.json').read_text())
    moves={}
    def move(k,x,y,angle):
        m=data[k]
        require(not m['locked'] and m['side']=='B','immovable',k)
        obj=b.FindFootprintByReference(k)
        original=[m['x_mm'],m['y_mm'],m['kicad_rotation']]
        moves[k]=[original,[x,y,angle]]
        l,t,r,d=m['box']
        w,h=(r-l)//2,(d-t)//2
        if (angle-original[2])%180:w,h=h,w
        u,v=round((x-120)*1e4),round((y-120)*1e4)
        m.update(x_mm=x,y_mm=y,rotation=(angle-180)%360,kicad_rotation=angle,box=[u-w,v-h,u+w,v+h])
        obj.SetOrientationDegrees(angle if angle<=180 else angle-360)
        obj.SetPosition(pcb.VECTOR2I(round(x*1e6),round(y*1e6)))
    move('U610',115.25,99.4,180)
    move('C611',118.43,97.73,0)
    move('R7421',120.79,97.99,270)
    move('R610',114.99,101.84,0)
    for key in moves:
        l,t,r,d=data[key]['box']
        for other,m in data.items():
            if other==key or m['side']!='B':continue
            i,j,k,h=m['box']
            require(max(l,i)>=min(r,k) or max(t,j)>=min(d,h),'envelope',key,other)
    pcb.SaveBoard(str(board),b)
    # pcbnew expands a minimal .kicad_pro when writing the PCB. Restore exact rule file before native checks.
    shutil.copyfile((source/KEY).with_suffix(".kicad_pro"),board.with_suffix(".kicad_pro"))
    (dest/'locations.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    copper=[];paths=[]
    def uid(*args):return uuid.uuid5(uuid.NAMESPACE_URL,'the1DarkJ/Nuron/017/returns/'+str(args))
    def path(net,side,w,*pts):
        length=0
        for (x,y),(u,v) in zip(pts,pts[1:]):
            length+=math.hypot(x-u,y-v)
            copper.append(f'(segment (start {x} {y}) (end {u} {v}) (width {w}) (layer "{side}.Cu") (net "{net}") (uuid "{uid(net,side,w,x,y,u,v)}"))')
        paths.append(dict(net=net,side=side,width=w,points=pts,length_mm=round(length,5)))
    def via(x,y,net='GND'):
        copper.append(f'(via (at {x} {y}) (size 0.55) (drill 0.3) (layers "F.Cu" "B.Cu") (net "{net}") (uuid "{uid("via",x,y)}"))')
        paths.append(dict(net=net,via=[x,y]))
    # Straight outer pin exits to the exposed-pad ground node, no via in any pad.
    path('GND','F',.2,(123.825,118.6),(125.465,118.6))
    path('GND','F',.2,(124.95,115.075),(124.95,116.025),(125.64,116.715))
    path('GND','F',.25,(128.0,119.05),(128.8175,119.05))
    via(128.8175,119.05)
    # Existing track endpoints remain fixed while joining the translated PG and VOUT lands.
    path('FC_PG_N','B',.2,(116.15,100.4),(116.15,101.6))
    path(FC,'B',.25,(114.5,100.4),(114.5,101.6))
    path('FC_FB','B',.2,(116.15,99.9),(115.59,99.9),(115.5,99.99),(115.5,101.84),(115.5,102.93),(115.46,102.97))
    # Common ground near the two ground lands, with the MODE strap at AGND.
    path('GND','B',.2,(116.15,98.9),(116.15,99.4))
    path('GND','B',.25,(114.7,99.4),(116.15,99.4),(116.725,99.4),(116.825,99.5),(116.825,100.52),(117.68,101.375))
    # Local bypass loop only, no routed battery feed.
    path('VBAT','B',.25,(114.5,98.4),(114.5,98.05))
    path('VBAT','B',.25,(116.15,98.4),(116.15,98.05))
    path('VBAT','B',.6,(114.5,98.05),(116.15,98.05),(117.68,98.05),(117.68,99.825))
    path('GND','B',.2,(119.205,97.73),(119.205,98.475),(118.48,99.2),(118.48,100.575),(117.68,101.375))
    path('GND','F',.2,(131.47,117.9),(131.975,117.9),(132.525,118.45),(132.525,120.525),(132.25,120.8))
    text=board.read_text().rstrip()
    require(text.endswith(')'),'malformed PCB')
    board.write_text(text[:-1]+'\n'.join(copper)+'\n)\n')
    (out/'routes.json').write_text(json.dumps(dict(moves=moves,paths=paths),indent=2)+'\n')
    cmd=['kicad-cli','pcb','drc','--schematic-parity','--all-track-errors','--refill-zones','--save-board','--severity-all','--exit-code-violations','--format','json','-o',out/'drc.json',board]
    rc=subprocess.run(cmd).returncode
    require(rc==5,'native exit',rc)
    result=json.loads((out/'drc.json').read_text())
    for v in result['violations']:
        if not any(' of U1004' in a['description'] or ' of U1701' in a['description'] for a in v['items']):print(v)
    require(not result['schematic_parity'] and len(result['violations'])==7,'layout discrepancy')
    rc=subprocess.run(['kicad-cli','sch','erc','--exit-code-violations','--format','json',
        '--severity-all','-o',out/'erc.json',board.with_suffix('.kicad_sch')]).returncode
    require(rc==5,'ERC exit',rc)
    board.with_suffix(".kicad_prl").unlink(missing_ok=True)
    fresh=pcb.LoadBoard(str(board))
    print(digest(board),fresh.GetConnectivity().GetUnconnectedCount(False))
if __name__=='__main__':run(*(Path(x).resolve() for x in sys.argv[1:]))
