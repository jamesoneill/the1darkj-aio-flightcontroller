"""Compare the pinned Bluejay BB51 A source against the four native schematic bridges."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

SHA = '0368d114b72f3939ea49c671b199bf0d13d9079d'
# EFM8BB51 data sheet Rev 1.1 section 6.1 QFN20 package. The exposed pad is additional.
PORT = {'0.1':1, '0.2':20, '0.3':19, '0.4':18, '0.5':17,
        '1.0':14, '1.1':13, '1.2':11, '1.3':10, '1.4':9, '1.5':8}


def require(condition, text):
    if not condition:
        raise ValueError(text)


def extract(src):
    def git(*args):
        return subprocess.check_output(['git','-C',src,*args],text=True).strip()
    require(git('rev-parse','HEAD') == SHA, 'unexpected Bluejay revision')
    layout = git('show',SHA+':src/Layouts/BB51/A.inc')
    makefile = git('show',SHA+':Makefile')
    require(re.search(r'^MCUS_X\s*=\s*X\s*$',makefile,re.M) and
            re.search(r'^LAYOUTS_X\s*=\s*A\s',makefile,re.M), 'missing BB51 A/X')
    return layout


def audit(layout, tree):
    constants = {k:int(v) for k,v in re.findall(r'^(\w+)\s+EQU\s+([0-9]+)\s*(?:;.*)?$', layout, re.M)}
    require(constants['PWM_ACTIVE_HIGH'] == 1 and constants['COM_ACTIVE_HIGH'] == 0,
            'candidate polarity differs')
    require(constants['COMPARATOR_PORT'] == 0 and constants['COMPARATOR_INVERT'] == 0,
            'comparator differs')
    init = re.search(r'^P1_INIT\s+EQU\s+([^;\n]+)',layout,re.M).group(1)
    require(''.join(init.split())=='(1SHLA_Com)+(1SHLB_Com)+(1SHLC_Com)', 'unexpected P1 initial value')
    table = {'RX':('RTX_PIN',0),'VNEUT':('V_Mux',0)}
    for phase in 'ABC':
        table['BEMF_'+phase]=(phase+'_Mux',0)
        table[phase+'_COM']=(phase+'_Com',1)
        table[phase+'_PWM']=(phase+'_Pwm',1)
    pins = {name:PORT[f'{port}.{constants[key]}'] for name,(key,port) in table.items()}
    require(len(set(pins.values())) == 11, 'aliased functions')
    components = {c.get('ref'):c.findtext('value') for c in tree.findall('./components/comp')}
    nets = {}
    for net in tree.findall('./nets/net'):
        for node in net.findall('node'):
            pair = node.get('ref'),int(node.get('pin')) if node.get('pin').isdigit() else node.get('pin')
            require(pair not in nets, f'duplicate terminal {pair}')
            nets[pair] = net.get('name')

    def component(ref, value, *signals):
        require(components.get(ref) == value, f'{ref} wrong part or value')
        for pin,want in enumerate(signals,1):
            require(nets.get((ref,pin)) == want, f'{ref}.{pin} expected {want}')

    for i in range(1,5):
        ref=f'U70{i}'
        pre=f'E{i}_'
        require(components.get(ref)=='EFM8BB51F16G-C-QFN20',f'{ref} wrong device')
        for name,pin in {**pins,'VDD':4}.items():
            require(nets.get((ref,pin))==pre+name, f'{ref}.{pin} expected {pre+name}')
        for pin in (3,12,21):
            require(nets.get((ref,pin))=='GND', f'{ref}.{pin} missing ground')
        component(f'R7{i}60','0R VDD link','VBAT',pre+'VDD')
        component(f'R7{i}61','100R DShot',f'DSHOT{i}',pre+'RX')
        component(f'R7{i}90','33k neutral top','VBAT',pre+'VNEUT')
        component(f'R7{i}91','10k neutral bottom',pre+'VNEUT','GND')
        for k,phase in enumerate('ABC'):
            r=f'R7{i}{k}'
            high,low=[pre+'GATE_'+phase+side for side in ('_H','_L')]
            out=pre+'PHASE_'+phase
            component(r+'1','22R high gate',pre+phase+'_COM',high)
            component(r+'2','22R low gate',pre+phase+'_PWM',low)
            component(r+'3','100k PMOS gate pullup',high,'VBAT')
            component(r+'4','100k NMOS gate pulldown',low,'GND')
            component(r+'5','33k BEMF series',out,pre+'BEMF_'+phase)
            component(r+'6','10k BEMF return',pre+'BEMF_'+phase,'GND')
            component(f'Q{i}{k}1','AO3401A P-CH',high,'VBAT',out)
            component(f'Q{i}{k}2','IRLML6244 N-CH',low,'GND',out)
    return {'bluejay':SHA,'candidate':'A/X','mapped_esc_signal_pins_per_copy':pins,
            'copies':4,'bridges':12,'topology_check':True,'deadtime':None,'pwm':None,
            'electrical_qualification':False,'board_target_built':False,'physical_validation':False,
            'fabrication_approval':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bluejay',type=Path,required=True)
    p.add_argument('--netlist',type=Path,required=True)
    a=p.parse_args()
    layout=extract(a.bluejay)
    tree=ET.parse(a.netlist)
    report=audit(layout,tree)
    report['netlist_sha256']=hashlib.sha256(a.netlist.read_bytes()).hexdigest()
    mutations=0
    for ref,pin in [('R7161','1'), ('U702','14'), ('Q321','2'), ('R7414','2'), ('R7190','1'), ('R7291','2')]:
        node=next(n for n in tree.findall('./nets/net/node') if n.get('ref')==ref and n.get('pin')==pin)
        node.set('ref','MISSING')
        try:
            audit(layout,tree)
        except ValueError:
            mutations+=1
        finally:
            node.set('ref',ref)
    require(mutations==6,'disconnect mutation was missed')
    report['negative_disconnect_tests']=mutations
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
