"""Adversarial trials on a transient native export. Original inputs remain untouched."""
from pathlib import Path
import sys
from xml.etree.ElementTree import Element
from trace import inspect,load,need,LOADS,PULLS

def run(xml,erc):
    root,findings,inventory=load(xml,erc)
    report,pins=inspect(root,findings,inventory)
    need(len(pins)==158 and len(report['paths'])==14 and len(PULLS)==7,'baseline')
    need(sum(len(v.split()) for v in LOADS.values())==24,'power consumers')
    need(sum(bool(p['missing_controls']) for p in report['paths'])==7,'driver tally')
    need(report['pwm_divider_only_min_nom_max_volts']=={'FC':[3.219573,3.307692,3.398057],
                                                       'AUX':[1.779626,1.8,1.820426]},'divider arithmetic')
    def rejected(msg):
        try:
            inspect(root,findings,inventory)
        except ValueError:
            return
        raise RuntimeError('accepted '+msg)
    nodes={n.get('ref')+'.'+n.get('pin'):n for n in root.findall('./nets/net/node')}
    for key in sorted(pins):
        node=nodes[key]
        saved=node.get('ref')
        node.set('ref','DISCONNECTED')
        rejected(key)
        node.set('ref',saved)
    print('Rejected',len(pins),'single endpoint substitutions')
    for ref in ('R801','R316','R317','L320','R2602','U2201','R2404','R7160','FB1101','L1301'):
        inventory[ref]['dnp']='1'
        rejected(ref)
        inventory[ref]['dnp']='0'
    print('Rejected ten DNP changes')
    for net in list(PULLS)+list(LOADS):
        target=root.find(f"./nets/net[@name='{net}']")
        extra=Element('node',{'ref':'INJECTED','pin':'1','pintype':'power_out'})
        target.append(extra)
        rejected('driver '+net)
        target.remove(extra)
    print('Rejected 21 extra drivers')
    for key in ['U2001.5','U2601.5','U1501.5']:
        saved=nodes[key].get('pintype')
        nodes[key].set('pintype','output')
        rejected('pin type '+key)
        nodes[key].set('pintype',saved)
    for item in [v for s in findings['sheets'] for v in s['violations'] if v['severity']=='error']:
        item['severity']='warning'
        rejected('hidden error')
        item['severity']='error'
    print('Rejected three electrical type changes and 16 demoted errors')
    need(inspect(root,findings,inventory)[0]==report,'baseline not restored')
    print('PASS conditional topology only. All 16 ERC errors retained.')

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
