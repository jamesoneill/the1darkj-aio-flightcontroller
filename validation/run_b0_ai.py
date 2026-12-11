#!/usr/bin/env python3
"""Rebuild and test the Rev B0 AI processor schematic and draft land pattern.
Pass does not grant manufacturing readiness. No native KiCad executable present.
"""
import subprocess,sys,json,pathlib,time
R=pathlib.Path(__file__).resolve().parent.parent
commands=[
  [sys.executable,'integrated/generate_n657_breakout.py'],
  [sys.executable,'integrated/generate_uart_isolation.py'],
  [sys.executable,'integrated/make_b0_hierarchy.py'],
  [sys.executable,'integrated/make_n657_draft_footprint.py'],
  [sys.executable,'-m','unittest','validation/test_n657_bga.py','-v'],
  [sys.executable,'-m','unittest','validation/test_uart_isolation.py','-v'],
  [sys.executable,'scripts/release_gate.py','--phase','integration'],
]
results=[]
for cmd in commands:
    p=subprocess.run(cmd,cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    print('$',' '.join(cmd),'->',p.returncode,'\n'+p.stdout)
    results.append({'command':' '.join(cmd),'returncode':p.returncode,'output_tail':p.stdout[-1600:]})
    if p.returncode:
        break
report={'phase':'B0 AI SCHEMATIC / ENG ONLY','test_pass':all(x['returncode']==0 for x in results) and len(results)==len(commands),
 'native_erc':'NOT_RUN','native_drc':'NOT_RUN','full_assembly_netlist':'MISSING','pcb_routed':False,
 'manufacturing_ready':False,'results':results}
(R/'validation/b0-ai-verification.json').write_text(json.dumps(report,indent=2)+'\n')
if not report['test_pass']:sys.exit(1)
print('PASS: Verified AI draft source. MANUFACTURING RELEASE STILL BLOCKED.')
