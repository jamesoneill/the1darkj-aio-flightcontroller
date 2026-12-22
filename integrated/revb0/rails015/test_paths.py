"""Adversarial trials on a transient native export. Original inputs remain untouched."""
from pathlib import Path
import sys
from xml.etree.ElementTree import Element
from trace import inspect,load,need,LOADS,PULLS,PASSIVES

def run(xml,erc):
    root,findings,inventory=load(xml,erc)
    report,pins=inspect(root,findings,inventory)
    need(len(pins)==186 and len(report['paths'])==14 and len(PULLS)==7,'baseline')
    need(sum(len(v.split()) for v in LOADS.values())==24,'power consumers')
    need(sum(bool(p['missing_controls']) for p in report['paths'])==7,'driver tally')
    need(report['pwm_divider_only_min_nom_max_volts']=={'FC':[3.219573,3.307692,3.398057],
                                                       'AUX':[1.779626,1.8,1.820426]},'divider arithmetic')
    need(report['verified_passive_sources']==sorted(PASSIVES) and report['errors_retained']==10,'reviewed sources')
    def rejected(msg):
        try:
            inspect(root,findings,inventory)
        except ValueError:
            return
        raise RuntimeError('accepted '+msg)
    for sheet in findings['sheets']:
        for item in sheet['violations']:
            if item['severity'] != 'error' or item['type'] != 'pin_to_pin':
                continue
            for target, key, bad in [(sheet,'path','/WRONG/'), (item['items'][0],'uuid','wrong'),
                                     (item['items'][1],'uuid','wrong')]:
                old = target[key]
                target[key] = bad
                rejected('incorrect ST marker '+key)
                target[key] = old
            item['excluded'] = True
            rejected('excluded ST error')
            del item['excluded']
    need(report['erc_disposition'] == {'unresolved_supply_inputs':8,
         'datasheet_grounded_unused_st':['U2001.5','U2601.5']},'electrical dispositions')
    print('Rejected eight incorrect or excluded unused-ST markers')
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
    for ref,mpn,land,_ in PASSIVES.values():
        comp=root.find(f"./components/comp[@ref='{ref}']")
        field=comp.find("./fields/field[@name='MPN']")
        for key in ('candidate_mpn','footprint','fitted_per_board'):
            old=inventory[ref][key]
            inventory[ref][key]='SUBSTITUTED'
            rejected(ref+' '+key)
            inventory[ref][key]=old
        for item in (field,comp.find('footprint')):
            old=item.text
            item.text='SUBSTITUTED'
            rejected(ref+' native part')
            item.text=old
        exclusion=Element('property',{'name':'exclude_from_bom'})
        comp.append(exclusion)
        rejected(ref+' native exclusion')
        comp.remove(exclusion)
    print('Rejected 36 supply-part and population substitutions')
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
    print('Rejected three electrical type changes and ten demoted errors')
    need(inspect(root,findings,inventory)[0]==report,'baseline not restored')
    print('PASS conditional topology only. Six fitted passive sources checked. Ten errors remain.')

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
