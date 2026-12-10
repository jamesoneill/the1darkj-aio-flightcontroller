#!/usr/bin/python3
"""Verify actual exported subsection netlist against declared component nets."""
from pathlib import Path
import json, xml.etree.ElementTree as ET
R=Path(__file__).resolve().parent
c=json.loads((R/'fc-components.json').read_text())
t=ET.parse(R/'subsection/netlist.xml')
actual={}
for net in t.findall('.//nets/net'):
 for node in net.findall('node'):
  actual[(node.attrib['ref'],node.attrib['pin'])]=net.attrib['name'].lstrip('/')
count=0;problems=[]
for ref,item in c.items():
 if ref.startswith('#'):continue
 for pin,net in item['nets'].items():
  count+=1
  if actual.get((ref,pin))!=net:problems.append(dict(reference=ref,pin=pin,expected=net,observed=actual.get((ref,pin))))
erc=json.loads((R/'subsection/erc.json').read_text())
violations=[v for s in erc['sheets'] for v in s.get('violations',[])]
report={
 'scope':'FC/IMU connected schematic subsection only; external interface circuits absent',
 'checked_pin_instances':count,'mismatches':problems,
 'erc_errors':sum(v['severity']=='error' for v in violations),
 'erc_warnings':sum(v['severity']=='warning' for v in violations),
 'erc_warning_types':{k:sum(v['type']==k for v in violations) for k in sorted({v['type'] for v in violations})},
 'erc_warning_explanation':'External boundary labels plus ground-connected configurable INT2/FSYNC pin per TDK typical application; none suppressed',
 'pcb_routing_status':'No PCB created; land-pattern proposals and generic snapshots need independent review',
}
(R/'subsection/connectivity-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
raise SystemExit(1 if problems or report['erc_errors'] else 0)
