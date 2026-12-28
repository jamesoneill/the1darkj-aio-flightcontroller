"""Cross-check the Rev B0 native ERC errors against each actual power path. No approval."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

INVENTORY=Path(__file__).resolve().parents[3]/'manufacturing/b0-component-inventory-DRAFT.csv'
LOCAL='/25-AI-CONTROL-RESERVOIR/'
DIODE=LOCAL+'CTRL_DIODE_IN'
MID=LOCAL+'CTRL_LIMIT_MID'
RAW='/20-AI-HOLDUP-INPUT/AI_CHARGE_LOCAL'
BUCK='/15-AI-SMPS-SUPPLY/AI_1V8_BUCK_SW'
# Each tuple declares an input, its conditional downstream connection and their pin types.
# A converter step is an energy dependency, never treated as a conductive short.
EDGES={}
def bridge(name,value,source,target,pins='1 2',types='passive passive',mode='series'):
    EDGES[target]=(name,value,source,pins.split(),types.split(),mode)

bridge('R801','1mR 1% 2W shunt','BAT_CELL','VBAT')
bridge('U610','TPS63802DLAR','VBAT','+3V3_FC','10 6','power_in power_out','buck-boost')
bridge('FB630','220R at 100MHz; 45mR max DCR','+3V3_FC','3V3_VIDEO')
bridge('FB1101','220R at 100MHz; 45mR max DCR','+3V3_FC','+3V3_GPS')
for i in range(1,5):
    bridge(f'R7{i}60','0R VDD link','VBAT',f'E{i}_VDD')
bridge('R2601','220R 1%','VBAT',MID)
bridge('R2602','220R 1%',MID,DIODE)
bridge('U2201','TPS2553DBVR','VBAT',RAW,'1 6','power_in power_out','switched')
bridge('U2001','LM66100DCKR',RAW,'AI_PRIMARY_VIN','1 6','power_in power_out','ideal diode')
bridge('U320','TPS62823DLCR','AI_PRIMARY_VIN','AI_1V8_SW','7 6','power_in power_out','switch node')
bridge('L320','470nH TFM201610ALM-R47MTAA','AI_1V8_SW','1V8_AI_AUX')
bridge('R316','0R / filter option','1V8_AI_AUX','1V8_DEC_PLL')
bridge('R317','0R / filter option','1V8_AI_AUX','1V8_DEC_ANA')
bridge('FB1301','EMI bead (PMU)','1V8_AI_AUX','AI_1V8_PMU_FILTERED')
bridge('FB1302','EMI bead (analogue 1V8)','1V8_AI_AUX','AI_1V8_ANALOG')
bridge('U1501','TPS6282618DMQR','AI_PRIMARY_VIN',BUCK,'6 5','power_in passive','switch node')
bridge('L1501','0.47uH',BUCK,'AI_1V8_SMPS_INPUT')
bridge('U1301','STM32N657Z0H3Q','AI_1V8_SMPS_INPUT','AI_SMPS_SW','J1 H1','power_in power_out','internal SMPS switch')
bridge('L1301','1uH / DRAFT: ST internal SMPS','AI_SMPS_SW','AI_CORE')

# First endpoint in each entry identifies the actual KiCad finding.
LOADS={'3V3_VIDEO':'U301.4', '1V8_DEC_PLL':'U303.4','1V8_DEC_ANA':'U303.32',
       '1V8_AI_AUX':'U303.20 U1301.D4','+3V3_GPS':'U1101.B1 U1101.J4',
       'AI_1V8_PMU_FILTERED':'U1301.F1','AI_1V8_ANALOG':'U1301.K4 U1301.P2 U1301.R3',
       'AI_1V8_SMPS_INPUT':'U1301.J1 U1301.J2 U1301.J3',
       'AI_CORE':'U1301.M5 U1301.M6 U1301.M7 U1301.M8 U1301.M9',DIODE:'U2601.1',
       **{f'E{i}_VDD':f'U70{i}.4' for i in range(1,5)}}
# Independent specifications for the six reviewed passive DC supply paths.
PASSIVES = {
    '3V3_VIDEO': ('FB630', 'BLM21PG221SN1D', 'Nuron_KiCad016:L_0805_2012Metric',
                  'C312.1 C315.1 C632.1 C633.1 FB630.2 U301.4'),
    '+3V3_GPS': ('FB1101', 'BLM21PG221SN1D', 'Nuron_KiCad016:L_0805_2012Metric',
                 'C1101.1 C1102.1 FB1101.2 R1101.1 U1101.B1 U1101.J4'),
    **{f'E{i}_VDD': (f'R7{i}60', 'ERJ2GE0R00X', 'Resistor_SMD:R_0402_1005Metric',
                     f'C7{i}60.1 C7{i}61.1 R7{i}60.2 TP{i}94.1 U70{i}.4') for i in range(1, 5)},
}
BYPASS_CAPS = {'C312':'100nF', 'C315':'10uF', 'C632':'10uF 6.3V X7R', 'C633':'100nF 10V X7R',
               'C1101':'4.7uF GNSS decouple', 'C1102':'100nF GNSS decouple',
               **{f'C7{i}60':'4.7uF 10V X7R' for i in range(1, 5)},
               **{f'C7{i}61':'100nF 10V X7R' for i in range(1, 5)}}
PULLS={'AI_CHARGE_REQUEST':('R2404','10k 1% request pull-down','U2402.1 U2403.1'),
       'AI_AON_EN':('R1701','100k 1%','U1701.3'),'AI_MAIN_EN':('R1604','100k EN pull-down','U1601.1'),
       'AI_SMPS_EN':('R1501','100k 1%','U1501.1'),'AI_AUX33_EN':('R2301','100k 1%','U2301.3 U2903.6'),
       'AI_AUX_ENABLE_FROM_SEQUENCER':('R323','470k','U320.1 U2902.6'),
       'AI_UART_ISO_EN':('R1401','47k','U1401.6')}

# Native pin UUIDs identify the two reviewed unused ST connections and the
# same nonphysical ground flag in KiCad's report. Keep every raw ERC marker.
STATUS_SHEETS = {
    'U2001': ('/20-AI-HOLDUP-INPUT/', 'f6c7fa18-b231-5ffa-b429-376deff6ffe4'),
    'U2601': ('/25-AI-CONTROL-RESERVOIR/', '832aa2f2-8132-5157-acd7-a978429b611a'),
}
GROUND_FLAG_PIN = '7c156c94-9cb5-51c6-a751-876102a43851'

def need(ok,message):
    if not ok:
        raise ValueError(message)

def divider(v,hi,lo,t):
    # Feedback accuracy is limited to the cited PWM test conditions.
    return [round(v*(1+.01*s)*(1+hi*(1+t*s)/(lo*(1-t*s))),6) for s in [-1,0,1]]

def inspect(root,erc,inventory):
    pins={}
    for net in root.findall('./nets/net'):
        for node in net.findall('node'):
            key=node.get('ref')+'.'+node.get('pin')
            need(key not in pins,'duplicate '+key)
            pins[key]=(net.get('name'),node.get('pintype'))
    comps={c.get('ref'):c for c in root.findall('./components/comp')}
    checked=set()
    parts=set()
    def device(ref,value=None):
        need(ref in inventory and ref in comps,'missing '+ref)
        row,c=inventory[ref],comps[ref]
        need(c.findtext('value')==row['value'] and (value is None or row['value']==value),ref+' value')
        need(row['dnp']=='0' and row['on_board']=='1' and
             row['fitted_per_board']==('0' if ref=='J601' else '1') and
             c.find("property[@name='dnp']") is None,ref+' fit')
        parts.add(ref)
    def check(key,net,kind):
        need(pins.get(key)==(net,kind),key+' expected '+net+' '+kind)
        device(key.split('.')[0])
        checked.add(key)
    def passive(ref,value,left,right):
        device(ref,value)
        check(ref+'.1',left,'passive')
        check(ref+'.2',right,'passive')
    passive('J601','1S battery pads','GND','BAT_CELL')
    for target,(ref,value,source,ends,types,mode) in EDGES.items():
        device(ref,value)
        for pin,net,kind in zip(ends,[source,target],types):
            check(ref+'.'+pin,net,kind)
        expected={ref+'.'+ends[1]} if types[1]=='power_out' else set()
        need({p for p,(n,t) in pins.items() if n==target and t in ('power_out','output')}==expected,
             'unexpected source on '+target)
    for ref,value in {'U301':'THS7314D','U303':'TVP5150AM1IPBS','U1101':'MIA-M10Q',
                      'U2601':'LM66100DCKR',**{f'U70{i}':'EFM8BB51F16G-C-QFN20' for i in range(1,5)}}.items():
        device(ref,value)
    for ref,rail in [('U2001','AI_PRIMARY_VIN'),('U2601','AI_CONTROL_VIN')]:
        for pin,kind in [('2','power_in'),('4','passive'),('5','open_collector')]:
            check(ref+'.'+pin,'GND',kind)
        check(ref+'.3',rail,'input')
        check(ref+'.6',rail,'power_out')
    for rail,(ref,value,inputs) in PULLS.items():
        passive(ref,value,rail,'GND')
        for key in inputs.split():
            check(key,rail,'input')
        need({p for p,(n,t) in pins.items() if n==rail}==set(inputs.split()+[ref+'.1']),rail+' review driver')
    passive('R104','100k','AI_EN','GND')
    check('U101.20','AI_EN','bidirectional')
    check('U1301.C2','AI_NRST','bidirectional')
    for net,expected in [('AI_EN',{'R104.1','U101.20'}),('AI_NRST',{'U1301.C2'})]:
        need({p for p,(n,t) in pins.items() if n==net}==expected,net+' review interface')
    for spec in [('L610','0.47uH; Isat>=5.4A; 4x4x2mm','FC_SW_L','FC_SW_R'),
                 ('R610','511k 1%','+3V3_FC','FC_FB'),('R611','91k 1%','FC_FB','GND'),
                 ('R320','200k 0.1%','1V8_AI_AUX','AI_1V8_FB'),('R321','100k 0.1%','AI_1V8_FB','GND'),
                 ('R2201','49.9k 1%','/20-AI-HOLDUP-INPUT/AI_ILIM_LOCAL','GND')]:
        passive(*spec)
    for key,net in [('U610.1','VBAT'),('U610.4','FC_FB'),('U320.2','AI_1V8_FB'),
                    ('U1501.3','AI_1V8_SMPS_INPUT'),('U1301.F3','AI_CORE'),('U2201.3','AI_RESERVOIR_EN')]:
        check(key,net,'input')
    check('U2201.5','/20-AI-HOLDUP-INPUT/AI_ILIM_LOCAL','output')
    check('U2403.4','AI_RESERVOIR_EN','output')
    for pin,net in [('U610.9','FC_SW_L'),('U610.7','FC_SW_R'),('U1301.H2','AI_SMPS_SW'),('U1301.H3','AI_SMPS_SW')]:
        check(pin,net,'passive')
    check('U1101.J6','unconnected-(U1101-VIO_SEL-PadJ6)','bidirectional+no_connect')
    for key in 'U610.3 U610.8 U2201.2 U320.3 U320.5 U1501.4 U301.5 U303.3 U303.7 U303.19 U303.31'.split():
        check(key,'GND','power_in')
    for key in 'U1301.G1 U1301.G2 U1301.G3 U1101.A1'.split():
        check(key,'GND','passive')
    for i in range(1,5):
        for p in (3,12,21):
            check(f'U70{i}.{p}','GND','power_in')
    for net,(ref,mpn,land,members) in PASSIVES.items():
        row,component=inventory[ref],comps[ref]
        codes=[field.text for field in component.findall("./fields/field[@name='MPN']")]
        need(row['candidate_mpn']==mpn and codes==[mpn],ref+' candidate MPN')
        need(row['footprint']==component.findtext('footprint')==land,ref+' package')
        need(component.find("property[@name='exclude_from_bom']") is None,ref+' BOM exclusion')
        need({pin for pin,(rail,_) in pins.items() if rail==net}==set(members.split()),'site membership '+net)
        for pin in members.split():
            cap=pin.split('.')[0]
            if cap in BYPASS_CAPS:
                passive(cap,BYPASS_CAPS[cap],net,'GND')
    status_connections = []
    errors=[]
    for sheet in erc['sheets']:
        for item in sheet['violations']:
            if item['severity']!='error':
                continue
            ids=[]
            for obj in item['items']:
                match=re.match(r'Symbol (\S+) Pin (\S+) ',obj['description'])
                need(match,'unknown ERC error')
                ids.append('.'.join(match.groups()))
            need(not item.get('excluded',False),'excluded ERC error')
            errors.append((item['type'],tuple(sorted(ids))))
            if item['type'] == 'pin_to_pin':
                status_id, = [key for key in ids if key != '#FLG602.1']
                ref = status_id.split('.')[0]
                need(ref in STATUS_SHEETS and status_id == ref+'.5','unreviewed pin conflict')
                path, uid = STATUS_SHEETS[ref]
                pin_ids = dict(zip(ids, (o['uuid'] for o in item['items'])))
                need(sheet['path'] == path and comps[ref].find('sheetpath').get('names') == path,
                     ref+' status sheet')
                need(pin_ids == {status_id:uid, '#FLG602.1':GROUND_FLAG_PIN},ref+' status pins')
                need(comps[ref].findtext("./fields/field[@name='MPN']") ==
                     inventory[ref]['candidate_mpn'] == 'LM66100DCKR',ref+' status MPN')
                node = root.find(f"./nets/net[@name='GND']/node[@ref='{ref}'][@pin='5']")
                need(node is not None and node.get('pinfunction') == 'ST_5',ref+' unused ST')
                status_connections.append(status_id)
    wanted=[('power_pin_not_driven',(loads.split()[0],)) for rail,loads in LOADS.items() if rail not in PASSIVES]
    wanted.extend(('pin_to_pin',('#FLG602.1',ref+'.5')) for ref in ('U2001','U2601'))
    need(Counter(wanted)==Counter(errors),'unexpected native error set')
    need(sorted(status_connections) == ['U2001.5','U2601.5'],'grounded status markers')
    paths=[]
    for rail,loads in LOADS.items():
        for key in loads.split():
            check(key,rail,'power_in')
        need({p for p,pair in pins.items() if pair==(rail,'power_in')}==set(loads.split()),'consumers '+rail)
        net=rail
        chain=[]
        while net!='BAT_CELL':
            ref,value,source,ends,types,mode=EDGES[net]
            chain.append([source,ref+'.'+ends[0],mode,ref+'.'+ends[1],net])
            net=source
        blocks=[]
        for stage in reversed(chain):
            blocks.extend({'U2201.1':['AI_CHARGE_REQUEST'],'U320.7':['AI_AUX_ENABLE_FROM_SEQUENCER'],
                           'U1501.6':['AI_SMPS_EN'],'U1301.J1':['AI_AUX_ENABLE_FROM_SEQUENCER']}.get(stage[1],[]))
        paths.append(dict(rail=rail,erc_pin=None if rail in PASSIVES else loads.split()[0],consumers=loads.split(),missing_controls=blocks,
                          source_pad='J601.2',supply_order=chain[::-1]))
    return dict(paths=paths,verified_passive_sources=sorted(PASSIVES),errors_retained=len(errors),pin_checks=len(checked),missing_control_drivers=list(PULLS),
                reset_endpoints=['U1301.C2'],st_ground=sorted(status_connections),
                erc_disposition=dict(unresolved_supply_inputs=len(errors)-len(status_connections),
                                     datasheet_grounded_unused_st=sorted(status_connections)),
                pwm_divider_only_min_nom_max_volts={'FC':divider(.5,511,91,.01),'AUX':divider(.6,200,100,.001)},
                unresolved_geometry={p:inventory[p]['footprint_check'] for p in sorted(parts)
                                     if inventory[p]['footprint_check']!='BUNDLED_GEOMETRY_UNAPPROVED'},
                electrical_approval=False,physical_test=False,release=False),checked

def load(xml,erc,inventory=INVENTORY):
    with inventory.open(newline='') as fp:
        return ET.parse(xml).getroot(),json.loads(erc.read_bytes()),{r['reference']:r for r in csv.DictReader(fp)}

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('xml',type=Path)
    args.add_argument('erc',type=Path)
    a=args.parse_args()
    report,_=inspect(*load(a.xml,a.erc))
    report['sha256']={p.name:sha256(p.read_bytes()).hexdigest() for p in [a.xml,a.erc,INVENTORY]}
    print(json.dumps(report,indent=2))
