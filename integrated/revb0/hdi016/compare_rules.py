#!/usr/bin/env python3
"""KiCad 10 native regression of the only local HDI width and clearance rules.

Control edits use temporary copies. A successful comparison still requires a
failing board DRC. Open connections and parity defects must remain individually visible.
"""
from pathlib import Path
from collections import Counter
import argparse
import json
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT/'hardware/rev-b0'
PARENT = CAD/'DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb'
CANDIDATE = CAD/'DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb'
TOP = 'the1darkj-whoop-aio'


def need(expr, reason):
    if not expr:
        raise ValueError(reason)


def marker(v):
    # A named default class inserts its name into some CLI messages.
    items = tuple(sorted((i['description'],i['pos']['x'],i['pos']['y']) for i in v['items']))
    desc = re.sub(r"\(netclass 'Default' clearance ", "( clearance ", v['description'])
    return v['type'], desc, items


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path,help='new output folder outside checkout')
    opt=ap.parse_args()
    out=opt.out.resolve()
    need(ROOT not in out.parents and out!=ROOT, 'Use a new directory outside the source')
    out.mkdir(parents=True,exist_ok=False)
    board=CANDIDATE.read_text()
    rules=CANDIDATE.with_suffix('.kicad_dru').read_text()
    project=json.loads(CANDIDATE.with_suffix('.kicad_pro').read_text())
    project['meta']['filename']=TOP+'.kicad_pro'
    with tempfile.TemporaryDirectory() as temp:
        stage=Path(temp)
        work=stage/'hardware/rev-b0'
        shutil.copytree(CAD,work,ignore=shutil.ignore_patterns('*.kicad_prl','*.lck'))
        for folder in ('integrated','rev-a5-source','esc','monitor'):
            # Native KiCad must resolve project libraries when the host Python
            # and CLI use different filesystem drivers (e.g. WSL and Windows).
            shutil.copytree(ROOT/folder, stage/folder)
        target=work/(TOP+'.kicad_pcb')
        local=target.with_suffix('.kicad_dru')
        need(not target.exists() and not local.exists(),'A real PCB or rule file needs a new review')

        def run(key,text,custom):
            target.write_text(text)
            if custom is not None:
                local.write_text(custom)
            elif local.exists():
                local.unlink()
            log=out/(key+'.json')
            args=['kicad-cli','pcb','drc','--format','json','--all-track-errors','--severity-all',
                  '--schematic-parity','--exit-code-violations','-o',str(log),str(target)]
            result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            (out/(key+'.log')).write_text(result.stdout)
            need(result.returncode==5 and log.is_file(), key+' failed to produce DRC evidence')
            data=json.loads(log.read_text())
            issues=data['violations']
            errors=Counter(marker(v) for v in issues if v['severity']=='error')
            hits=Counter(v['type'] for v in data['schematic_parity'])
            n=len(data['unconnected_items'])
            print(key, 'exit',result.returncode,'errors',sum(errors.values()),'opens',n,'parity',dict(hits))
            if key in ('parent','hdi'):
                need(sum(v['severity']=='warning' for v in issues)==710,'Warning count changed')
                need(hits==Counter(missing_footprint=199,extra_footprint=4,footprint_symbol_mismatch=14),
                     'Parity flags changed')
            return errors,n,sorted(x['key'] for x in data['ignored_checks'])

        before,n,ignored=run('parent',PARENT.read_text(),None)
        need(n==407 and not before and len(ignored)==5,'Unexpected issue 15 parent')
        target.with_suffix('.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
        after,n,kept=run('hdi',board,rules)
        need(n==405 and kept==ignored and before==after,'HDI regression or hidden finding')
        print('Both boards clear the default U1701 spacing check with no copper violations.')

        def test(name,text,custom,wanted):
            errors,n,held=run(name,text,custom)
            added=errors-after
            counts=Counter()
            for row,mult in added.items():
                counts[row[0]]+=mult
            need(not (after-errors) and counts==Counter(wanted) and held==ignored and n==405,
                 name+' unchecked change '+str(counts))
            return added
        # Shift only LP5907 IN toward its adjacent GND pin: a 0.15-mm gap
        # must still fail the ordinary 0.20-mm clearance rule outside the BGA.
        aon='(pad "1" smd roundrect (at -1.3 -0.95) (size 1.1 0.6)'
        candidates=[line for line in board.splitlines() if line.startswith(aon)
                    and line.endswith('"AI_PRIMARY_VIN"))')]
        need(len(candidates)==1, 'Unexpected U1701 VIN pad geometry')
        aon=candidates[0]
        rejected=test('aon-pad-too-close',board.replace(aon,aon.replace('-0.95','-0.75')),
                      rules,dict(clearance=1))
        need(all('U1701' in item[0] for k in rejected for item in k[2]), 'Wrong AON negative-control site')
        mismatch=test('without-local-rules',board,None,dict(clearance=2,track_width=1))
        details=' '.join(str(k[2]) for k in mismatch)
        need(all(x in details for x in ('CAM_PCLK','Pad P12','Pad N13')), 'Wrong clearance pair')
        test('without-width',board,'(version 1)\n'+rules[rules.index('(rule "P13 lead'):],
             dict(track_width=1))
        test('without-spacing',board,rules[:rules.index('(rule "P13 lead')],dict(clearance=2))
        test('narrow-neck',board.replace('(width 0.12) (layer "F.Cu")','(width 0.11) (layer "F.Cu")'),
             rules,dict(track_width=1))
        other='(start 119.63 122.38) (end 120.265 122.38) (width 0.2)'
        need(board.count(other)==1,'Return trace changed')
        test('wrong-segment',board.replace(other,other.replace('0.2)','0.12)')),rules,dict(track_width=1))
        test('wrong-position',board,rules.replace('115.75mm','115.74mm'),dict(clearance=2,track_width=1))
        print('PASS bounds of local rule scope. DRC and manufacturing remain blocked.')


if __name__=='__main__':
    main()
