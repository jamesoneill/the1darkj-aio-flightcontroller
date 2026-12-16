"""Verify exact KiCad 10.0.8 trial, including via-in-pad that same-net DRC can miss."""
from pathlib import Path
import math, json, sys
import pcbnew as pcb
from return_path import KEY, require, digest

def check_via(x,y,b):
    gaps=[]
    for p in b.GetPads():
        if not p.GetNumber():continue
        r=p.GetBoundingBox()
        gap=math.hypot(max(0,r.GetLeft()-x,x-r.GetRight()),max(0,r.GetTop()-y,y-r.GetBottom()))-275000
        gaps.append((gap,p.GetParentFootprint().GetReference(),p.GetNumber()))
    require(min(gaps)[0]>=200000,'via too close to pad',min(gaps))
    return min(gaps)

def snapshot(b):
    c=b.GetConnectivity()
    nets={}
    pads={str(p.m_Uuid.AsString()):p for p in b.GetPads() if p.GetNumber()}
    def name(p):return p.GetParentFootprint().GetReference()+'.'+p.GetNumber()
    for pad in pads.values():
        n=name(pad)
        group=frozenset(name(q) for q in c.GetConnectedItems(pad) if q.GetClass()=='PAD' and q.GetNumber())
        nets[n]=group
    tracks={str(t.m_Uuid.AsString()):(t.GetNetname(),tuple(t.GetStart()),tuple(t.GetEnd()),t.GetLayer(),
        t.GetWidth(pcb.F_Cu) if t.GetClass()=='PCB_VIA' else t.GetWidth()) for t in b.GetTracks()}
    return nets,tracks

def compare(base,result):
    require(digest(base/KEY)=='e865c1721ad95750be19c144dffecf9cd8e6263c6209e90de5b45435c2a5fec3','baseline')
    for item in ((KEY.with_suffix('.kicad_pro')),KEY.with_suffix('.kicad_sch')):
        require(digest(base/item)==digest(result/item),'project drift',item)
    before=pcb.LoadBoard(str(base/KEY))
    after=pcb.LoadBoard(str(result/KEY))
    old,t=snapshot(before)
    new,f=snapshot(after)
    require(t.items()<=f.items() and len(t)==670 and len(f)==701,'original copper')
    require(old.keys()==new.keys() and all(old[k]<=new[k] for k in old),'lost connection')
    require(after.GetConnectivity().GetUnconnectedCount(False)==1038,'open count')
    require(new['U610.4']==set('U610.4 R610.2 R611.1'.split()),'feedback')
    require(new['U610.1']==set('U610.1 U610.10 C610.1 C611.1'.split()),'local battery')
    require(new['U610.6']==old['U610.6']|{'R610.1'},'supply')
    require(new['U610.8']==old['C610.2']|set('U101.8 U101.47 U101.49 U610.2 U610.3 U610.8 C611.2 C612.2'.split()),'returns')
    require(new['U610.5']==old['U610.5'],'power good')
    via,=[v for v in after.GetTracks() if v.GetClass()=='PCB_VIA' and v.m_Uuid.AsString() not in t]
    require(via.GetDrillValue()==300000 and via.GetWidth(pcb.F_Cu)==550000,'via size')
    print('minimum new via to pad gap (nm), pad',check_via(*via.GetPosition(),after))
    try:check_via(119930000,98890000,after)
    except ValueError as e:require('R306' in str(e),'unexpected mutation result')
    else:raise ValueError('rejected trial via-in-pad escape accepted')
    print('PASS rejected same-net via in R306.2')
    for kind in ('erc','drc'):
        a=json.loads((base/'copper017'/('nuron-'+kind+'.json')).read_text())
        z=json.loads((result/'return-evidence'/(kind+'.json')).read_text())
        def report(j):
            rules=(j['ignored_checks'],set(j['included_severities']),j['kicad_version'])
            entries=j['violations'] if kind=='drc' else [v for s in j['sheets'] for v in s['violations']]
            return rules,sorted((v['type'],v['severity'],v['description'],sorted(str(item) for item in v['items'])) for v in entries)
        require(report(a)==report(z) and not z.get('schematic_parity'),'native delta',kind)
    require(digest(result/KEY)=='d7b883290fa72570151ea8926727bf27124c052faace38f851977ff5364ec0b1','unexpected output hash')
    print('PASS native findings unchanged, copper retained, local graph updated. 1038 opens. Fabrication withheld.')
if __name__=='__main__':compare(*(Path(x) for x in sys.argv[1:]))
