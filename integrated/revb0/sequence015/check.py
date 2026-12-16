"""Exercise exact exported pin assignments, digital states and conditional energy limits."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET
from generate import PARTS,PINS,FP,G,T,F,M,P
from revb0.retention037.retention_screen import screen

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def read(xml):
    root=ET.parse(xml)
    pins={}
    for net in root.findall('nets/net'):
        for a in net:
            k=a.get('ref')+'.'+a.get('pin')
            check(k not in pins,k)
            pins[k]=(net.get('name'),a.get('pintype'))
    return pins,{c.get('ref'):c for c in root.findall('components/comp')}

def structural(before,actual,components):
    expected=dict(before)
    check(expected['U1301.C15']==('unconnected-(U1301-PE3-PadC15)','bidirectional+no_connect'),'PE3 already used')
    expected['U1301.C15']=('AI_BOOT_READY','bidirectional')
    for ref,(kind,value,mpn,nets) in PARTS.items():
        c=components[ref]
        check(c.findtext('value')==value and c.findtext('footprint')==FP[kind],ref)
        check(c.find('property[@name="MPN"]').get('value')==mpn,ref)
        check((c.find('property[@name="dnp"]') is not None)==(ref=='R3101'),ref+' population')
        for (pin,name,typ,*_),net in zip(PINS[kind],nets):
            if net is None:
                net=f'unconnected-({ref}-{name}-Pad{pin})'
                typ+='+no_connect'
            if net.endswith('_LOCAL'):
                net='/30-AI-SEQUENCER/'+net
            expected[f'{ref}.{pin}']=(net,typ)
    check(expected==actual,'native XML differs from contract')
    for net,driver in [('AI_AON_EN','U3111.4'),('AI_MAIN_EN','U3110.4'),
                       ('AI_AUX_ENABLE_FROM_SEQUENCER','U3120.4'),('AI_SMPS_EN','U3121.4'),
                       ('AI_AUX33_EN','U3122.4'),('AI_UART_ISO_EN','U3126.4'),
                       ('AI_CHARGE_REQUEST','U3101.4'),('AI_DISCHARGE_REQUEST','U3127.4')]:
        check([k for k,(n,t) in actual.items() if n==net and t in ('output','tri_state','power_out')]==[driver],net)
    for key,net in {'U3101.1':F,'U3101.2':G,'U3101.3':'AI_EN','U3101.6':'VBAT',
                    'U3123.1':'RST_SINK_LOCAL','U3123.5':M,'U3123.6':P,
                    'U3101.5':'ALLOW_LOCAL','R3101.2':'ALLOW_LOCAL','R3102.1':'ALLOW_LOCAL',
                    'R3102.2':G,'R3107.2':'AI_NRST','U1301.C2':'AI_NRST','C3153.1':'AI_NRST',
                    'U1401.6':'AI_UART_ISO_EN','U1301.D2':'AI_PWR_ON_OUT',
                    'U3130.1':'AI_BOOT_READY','U3130.2':M,'U3130.4':G,'U3130.5':'UART_ARM_LOCAL',
                    'U3130.6':'LINK_LOCAL','U3130.7':M,'U3130.8':M,
                    'U3124.6':'AI_NRST','U3124.3':'AI_1V8_PG','U3125.3':'AUX_LOCAL',
                    'U3131.6':'AI_BOOT_READY','U3131.3':'UART_ARM_LOCAL','U3131.4':'FRESH_LOCAL',
                    'U3109.1':'HOLD_DELAY_LOCAL','U3109.2':'HOLD_D_LOCAL','U3109.3':'HOLD_N_LOCAL',
                    'U3109.6':'HOLD_RD_N_LOCAL','R3111.1':'LIVE_LOCAL','R3111.2':'HOLD_DELAY_LOCAL',
                    'U3114.6':'HOLD_LOCAL','U3113.4':'STAGE_QUAL_LOCAL','U3129.3':'STAGE_QUAL_LOCAL',
                    'C3155.1':'HOLD_DELAY_LOCAL','C3155.2':G,
                    'U3132.1':'AI_RESERVOIR_EN','U3132.2':'GRANT_D_LOCAL','U3132.4':G,
                    'U3132.5':'GRANT_LOCAL','U3132.6':'GRANT_RD_N_LOCAL','U3132.7':T,'U3132.8':T}.items():
        check(actual[key][0].split('/')[-1]==net,key)

def logic(actual):
    # Read MUX pin order from the exported circuit. Evaluate stable rails only.
    def n(i,k):return actual[f'U{3100+i}.{k}'][0].split('/')[-1]
    gates=[(n(i,4),n(i,6),n(i,3),n(i,1)) for i in range(2,45 if 'U3143.4' in actual else 43) if i not in (9,14,23,30,32)]
    levels=['AI_AUX18_ABOVE_RAW','AI_AUX33_BELOW_RAW','AI_CORE_ABOVE_RAW','AI_SMPS_BELOW_RAW',
            'AI_RESERVOIR_EN','AI_CONTROL_VALID_RAW','AI_RESERVOIR_VALID_RAW','AI_BATTERY_OK_RAW',
            'AI_MAIN_VALID_RAW','AI_PWR_ON_OUT','LAG_LOCAL','AI_BOOT_READY','AI_NRST','AI_1V8_PG']
    state_regs=[(n(i,1),n(i,2),n(i,5),n(i,6)) for i in (9,14,30,32)]
    # Resolve the native connections once. Truth values still come from XML pin order.
    seen={G,T,P,M,'ARM_DELAY_LOCAL','HOLD_DELAY_LOCAL','HOLD_N_LOCAL',*levels,*(r[2] for r in state_regs)}
    order=[]
    while gates:
        batch=[row for row in gates if all(j in seen for j in row[1:])]
        check(batch,'loop or missing input')
        for row in batch:
            check(row[0] not in seen,'duplicate gate driver')
            order.append(row)
            seen.add(row[0])
            gates.remove(row)
    def calc(inp,q):
        x={G:0,T:1,P:1,M:1,'ARM_DELAY_LOCAL':0,'HOLD_DELAY_LOCAL':0,'HOLD_N_LOCAL':1-q[0],
           **dict(zip(levels,inp)),**dict(zip((f[2] for f in state_regs),q))}
        for y,c,a,b in order:
            x[y]=x[a] if x[c] else x[b]
        return x
    count=0
    for bits in product((0,1),repeat=18):
        x=calc(bits,bits[-4:])
        hi,lo,core,smps,en,ctrl,res,batt,main,pwr,lag,boot,nrst,pg,h,a,u,grant=bits
        done=not hi and lo and not core and smps and not pg
        raw=en and res and batt
        live=raw and grant
        run=main and pwr and a and live and h
        quiet=not run and not lag
        end=done and quiet
        expected={'DRAINED_LOCAL':done,'HOLD_RD_N_LOCAL':ctrl and (live or not end),
                  'HOLD_D_LOCAL':live if end and not main else h,
                  'RAW_LOCAL':raw,'LIVE_LOCAL':live,
                  'GRANT_D_LOCAL':not h and not main and (not res or end),
                  'GRANT_RD_N_LOCAL':ctrl and (not h or raw) and (not a or (main and pwr)),
                  'ARM_QUAL_LOCAL':main and pwr and live and h,
                  'AI_MAIN_EN':h,'AI_AON_EN':h,'STAGE_QUAL_LOCAL':live and h,
                  'AI_SMPS_EN':run and lag,'AI_AUX33_EN':run and lag,'AI_AUX_ENABLE_FROM_SEQUENCER':run and lag,
                  'AI_DISCHARGE_REQUEST':h and quiet,'LINK_LOCAL':run and lag and nrst and pg,
                  'AI_UART_ISO_EN':run and lag and nrst and boot and pg and u}
        check(all(x[key]==v for key,v in expected.items()),bits)
        count+=1
    print(count,'combinational states including four arbitrary DFF states')
    levels.extend(['ARM_DELAY_LOCAL','HOLD_DELAY_LOCAL'])
    def step(previous,**updates):
        inp={key:previous[key] for key in levels}
        inp.update(updates)
        q=[previous[r[2]] for r in state_regs]
        prior=previous
        for _ in range(8):
            x=calc([inp[key] for key in levels],q)
            # An asynchronous clear can propagate through the other gates. A
            # rising clock must only sample once while the other outputs settle.
            new=[int(x[rd] and (x[d] if x[clk] and not prior[clk] else x[out]))
                 for clk,d,out,rd in state_regs]
            if q==new:return x
            prior,q=x,new
        raise ValueError('unstable')
    init=calc([0,1,0,1,0,1,0,0,0,0,0,0,0,0,0,0],[0,0,0,0])
    prev=step(init,AI_RESERVOIR_EN=1)
    check(not prev['AI_MAIN_EN'],'early main')
    prev=step(prev,AI_RESERVOIR_VALID_RAW=1,AI_BATTERY_OK_RAW=1)
    check(prev['LIVE_LOCAL'] and not prev['AI_MAIN_EN'],'before HOLD delay')
    prev=step(prev,HOLD_DELAY_LOCAL=1)
    check(prev['AI_MAIN_EN'] and prev['AI_AON_EN'] and not prev['AI_SMPS_EN'],'no primary')
    prev=step(prev,AI_MAIN_VALID_RAW=1)
    check(not prev['AI_SMPS_EN'],'before PWR_ON')
    prev=step(prev,AI_PWR_ON_OUT=1)
    check(not prev['AI_SMPS_EN'] and prev['AI_DISCHARGE_REQUEST'],'before arm delay')
    prev=step(prev,ARM_DELAY_LOCAL=1)
    check(prev['RUN_LOCAL'] and not prev['AI_SMPS_EN'] and not prev['AI_DISCHARGE_REQUEST'],'blanking start')
    prev=step(prev,LAG_LOCAL=1)
    check(prev['AI_SMPS_EN'] and not prev['AI_UART_ISO_EN'],'before boot')
    prev=step(prev,AI_AUX18_ABOVE_RAW=1,AI_AUX33_BELOW_RAW=0,AI_CORE_ABOVE_RAW=1,AI_SMPS_BELOW_RAW=0,
              AI_1V8_PG=1,AI_NRST=1)
    check(not prev['AI_UART_ISO_EN'],'no app')
    ok=step(prev,AI_BOOT_READY=1)
    check(ok['AI_UART_ISO_EN'],'nominal boot')
    # Reproduce the two previous failures using the old combinational contract.
    # Also test a fresh PE3 assertion, an early assertion while inhibited and both loss orders.
    for signal in ('AI_1V8_PG','AI_NRST'):
        lost=step(ok,**{signal:0})
        restored=step(lost,**{signal:1})
        low=step(restored,AI_BOOT_READY=0)
        fresh=step(low,AI_BOOT_READY=1)
        states=(ok,lost,restored,low,fresh)
        orig=[int(x['AI_BOOT_READY'] and x['AI_NRST'] and x['AI_1V8_PG'] and x['AUX_LOCAL']) for x in states]
        oe=[x['AI_UART_ISO_EN'] for x in states]
        check(orig==[1,0,1,0,1] and oe==[1,0,0,0,1],signal+' stale OE')
        check([x['UART_ARM_LOCAL'] for x in states]==[1,0,0,0,1],signal+' sticky state')
        early=step(step(lost,AI_BOOT_READY=0),AI_BOOT_READY=1)
        check(not step(early,**{signal:1})['AI_UART_ISO_EN'],signal+' early edge')
        other='AI_NRST' if signal=='AI_1V8_PG' else 'AI_1V8_PG'
        both=step(lost,**{other:0})
        for first,last in ((signal,other),(other,signal)):
            recovered=step(step(both,**{first:1}),**{last:1})
            check(not recovered['AI_UART_ISO_EN'],'recovery order '+first)
        print(signal,'OE old',orig,'new',oe,'with stale high then fresh PE3 edge')
    for signal in ['AI_BOOT_READY','AI_NRST','AI_1V8_PG','AI_RESERVOIR_EN','AI_RESERVOIR_VALID_RAW',
                   'AI_BATTERY_OK_RAW','AI_MAIN_VALID_RAW','AI_PWR_ON_OUT','AI_CONTROL_VALID_RAW']:
        fault=step(ok,**{signal:0})
        check(not fault['AI_UART_ISO_EN'],'OE on '+signal)
    for signal in ['AI_RESERVOIR_EN','AI_RESERVOIR_VALID_RAW','AI_BATTERY_OK_RAW']:
        fault=step(ok,**{signal:0})
        check(fault['AI_MAIN_EN'] and not fault['AI_SMPS_EN'] and not fault['AI_DISCHARGE_REQUEST'],signal)
        fault=step(fault,LAG_LOCAL=0)
        check(fault['AI_DISCHARGE_REQUEST'],'no drain')
        pg_conflict=step(fault,AI_AUX18_ABOVE_RAW=0,AI_AUX33_BELOW_RAW=1,
                         AI_CORE_ABOVE_RAW=0,AI_SMPS_BELOW_RAW=1)
        check(pg_conflict['AI_MAIN_EN'] and not pg_conflict['DRAINED_LOCAL'],'early release with PG')
        fault=step(fault,AI_1V8_PG=0)
        for i in range(4):
            changes=dict(zip(levels[:4],[0,1,0,1]))
            changes[levels[i]]=1-changes[levels[i]]
            check(step(fault,**changes)['AI_MAIN_EN'],'early release')
        fault=step(fault,AI_RESERVOIR_EN=0,AI_AUX18_ABOVE_RAW=0,AI_AUX33_BELOW_RAW=1,
                   AI_CORE_ABOVE_RAW=0,AI_SMPS_BELOW_RAW=1)
        check(not fault['AI_MAIN_EN'] and not fault['AI_DISCHARGE_REQUEST'],'release')
    print('Cold start, boot permission, nine loss paths, blanking and 12 residual-rail cases passed.')
    # Retain negative results, do not promote this circuit to a solution.
    check(not step(ok,AI_CONTROL_VALID_RAW=0)['AI_MAIN_EN'],'revisit controller depletion')
    check(step(ok)['AI_UART_ISO_EN'],'revisit stagnant readiness')
    for f in ('AI_PWR_ON_OUT','AI_MAIN_VALID_RAW','AI_BATTERY_OK_RAW'):
        bounced=step(step(ok,**{f:0}),**{f:1})
        check(not bounced['AI_SMPS_EN'],'unqualified rebound')
        late=step(step(bounced,ARM_DELAY_LOCAL=0),ARM_DELAY_LOCAL=1)
        check(not late['AI_SMPS_EN'],'residual rails after new edge')
    print('BLOCK: CTRL depletion can remove MAIN early. High but stalled PE3 is not a heartbeat.')
    print('Three transient rebound cases remained inhibited in the digital model only.')
    # Both reviewer-reported sequences must start only after the delay.
    ready={'AI_RESERVOIR_VALID_RAW':1,'AI_BATTERY_OK_RAW':1}
    stop={'AI_AUX18_ABOVE_RAW':0,'AI_AUX33_BELOW_RAW':1,'AI_CORE_ABOVE_RAW':0,
          'AI_SMPS_BELOW_RAW':1,'AI_PWR_ON_OUT':0,'LAG_LOCAL':0,
          'ARM_DELAY_LOCAL':0,'AI_BOOT_READY':0,'AI_NRST':0,'AI_1V8_PG':0,
          'HOLD_DELAY_LOCAL':0}
    warm=step(init,**ready)
    def require_fresh(x):
        check(not x['AI_MAIN_EN'] and not x['AI_AON_EN'] and not x['AI_SMPS_EN'] and
              not x['AI_UART_ISO_EN'] and not x['LIVE_LOCAL'],'unexpected restart')
    def qualify(x):
        y=step(x,AI_RESERVOIR_EN=1)
        check(y['GRANT_LOCAL'] and y['LIVE_LOCAL'] and not y['AI_MAIN_EN'],'missing grant')
        z=step(y,HOLD_DELAY_LOCAL=1)
        check(z['AI_MAIN_EN'] and z['AI_AON_EN'] and not z['AI_SMPS_EN'],'no warm restart')
        return z
    qualify(warm)
    # A completed warm shutdown must work without either supervisor cycling.
    off=step(step(ok,AI_RESERVOIR_EN=0),**stop)
    require_fresh(off)
    check(off['READY_LOCAL'] and off['AI_MAIN_VALID_RAW'],'unexpected readiness')
    no=step(off,AI_RESERVOIR_EN=1)
    require_fresh(no)
    no=step(no,AI_MAIN_VALID_RAW=0)
    require_fresh(no)
    qualify(step(no,AI_RESERVOIR_EN=0))
    print('Warm request while READY high starts after RC. MAIN-valid retry rejected until fresh edge.')
    # Four residual monitor inputs, invalid delay completion and mid-drain retry.
    for sig in levels[:4]+['LAG_LOCAL','AI_1V8_PG']:
        busy=step(warm,**{sig:1-warm[sig]})
        rejected=step(busy,AI_RESERVOIR_EN=1)
        require_fresh(rejected)
        idle=step(rejected,**{sig:warm[sig]})
        require_fresh(step(idle,HOLD_DELAY_LOCAL=1))
        qualify(step(idle,AI_RESERVOIR_EN=0))
        # A previously permitted request must be rechecked at the delayed edge.
        x=step(step(warm,AI_RESERVOIR_EN=1),**{sig:1-warm[sig]})
        check(not step(x,HOLD_DELAY_LOCAL=1)['AI_MAIN_EN'],'residual at delayed edge '+sig)
    # A charger edge while holding the primaries cannot bypass shutdown.
    for sig in ('AI_RESERVOIR_EN',*ready):
        fault=step(ok,**{sig:0})
        check(not fault['GRANT_LOCAL'],'running permit survived '+sig)
        bounced=step(fault,**{sig:1})
        check(not bounced['GRANT_LOCAL'] and not bounced['AI_SMPS_EN'],'warm bounce '+sig)
        end=step(bounced,**stop)
        require_fresh(end)
        idle=step(end,AI_MAIN_VALID_RAW=0)
        require_fresh(step(idle,HOLD_DELAY_LOCAL=1))
        qualify(step(idle,AI_RESERVOIR_EN=0))
    dead=step(ok,AI_CONTROL_VALID_RAW=0)
    restored=step(dead,AI_CONTROL_VALID_RAW=1)
    require_fresh(step(restored,**stop))
    for sig in ('AI_CONTROL_VALID_RAW','AI_RESERVOIR_EN',*ready):
        # Late CP when a permit is absent cannot start de-energised primaries.
        x=step(step(warm,AI_RESERVOIR_EN=1),**{sig:0})
        check(not step(x,HOLD_DELAY_LOCAL=1)['AI_MAIN_EN'],'late clock '+sig)
    # All six orderings of charge and supervisor releases from a settled off state.
    from itertools import permutations
    for signals in permutations(('AI_RESERVOIR_EN',*ready)):
        x=init
        for sig in signals:
            x=step(x,**{sig:1})
            check(not x['AI_MAIN_EN'],'prequalification '+sig)
        check(step(x,HOLD_DELAY_LOCAL=1)['AI_MAIN_EN'],'cold start ordering')
    # Independent review found a permit dip followed by full discharge and
    # subsequent permit recovery could switch the auxiliaries on again.
    for sig in ('AI_PWR_ON_OUT','AI_MAIN_VALID_RAW'):
        fault=step(ok,**{sig:0})
        check(not fault['GRANT_LOCAL'] and not fault['AI_UART_ISO_EN'],'stale permission '+sig)
        check(fault['AI_MAIN_EN'] and not fault['AI_SMPS_EN'],'truncated shutdown '+sig)
        # A sustained permit fault must not turn its own asynchronous reset into
        # a pulse by clearing ARM through GRANT. HOLD remains up for discharge.
        for _ in range(4):
            check(fault['ARM_LOCAL'] and not fault['GRANT_RD_N_LOCAL'],
                  'self-released grant reset on sustained '+sig)
            fault=step(fault)
        # If the permit recovers before discharge finishes, retained ARM must
        # not bypass the separate LIVE/GRANT mask on RUN or reopen the UART.
        rebound=step(fault,**{sig:1})
        check(rebound['ARM_LOCAL'] and rebound['AI_MAIN_EN'] and not rebound['GRANT_LOCAL']
              and not rebound['RUN_LOCAL'] and not rebound['AI_UART_ISO_EN'],
              'retained ARM bypassed revoked grant '+sig)
        # Preserve the other permit. High PE3 and a high reset cannot open UART.
        drains={k:v for k,v in stop.items() if k not in ('AI_PWR_ON_OUT','AI_BOOT_READY','AI_NRST')}
        end=step(fault,**drains)
        require_fresh(end)
        check(not end['ARM_LOCAL'],'armed history survived completed stop '+sig)
        recovered=step(end,**{sig:1})
        for key in ('HOLD_DELAY_LOCAL','ARM_DELAY_LOCAL','LAG_LOCAL'):
            recovered=step(recovered,**{key:1})
            require_fresh(recovered)
        # A completely new rising charge request after the observed stop can start.
        idle=step(recovered,AI_MAIN_VALID_RAW=0,AI_RESERVOIR_EN=0,**stop)
        qualify(idle)
        print(sig,'active dip, full secondary drain, restored permit and held EN leave AUX off')
    print('PASS sustained permit loss keeps GRANT reset asserted until recovery or HOLD release; retained ARM cannot bypass LIVE')
    print('PASS 6 startup orders, 6 residual inputs at 2 edges, 3 running permission rebounds, CTRL loss and 4 stale CP cases')
    print('BLOCK: simultaneous edges, CP/RD skew and primary drain voltages are outside the stable-event model.')

def budget():
    # Existing retention037 model, illustrative load and constant R discharge only.
    hold_ms=screen(3.,2.8,.5)*1e3
    drain_ms=33*1.01*44e-6*math.log(1.8/.387)*1e3
    print('Conditional primary window %.4f ms and AUX18 time %.4f ms to 0.387 V' % (hold_ms,drain_ms))
    check(hold_ms<drain_ms,'re-evaluate retention')
    print('BLOCK: no worst-case closure for this load scenario, even before control delay')
    low=.4+1010*(3.6/30000+1e-6)
    check(low<.65,'static reset sink')
    print('Reset low %.4f V trial screen, maximum initial pulse %.3f mA' % (low,3600/990))

def reject_previous_reset(actual):
    # Reconnect the old electrical endpoint in the native net map. The native
    # label rename is immaterial: use U3113's actual output net as before.
    previous=dict(actual)
    previous['U3114.6']=(actual['U3113.4'][0],actual['U3114.6'][1])
    try:
        with redirect_stdout(StringIO()):
            logic(previous)
    except ValueError as exc:
        check(str(exc)=='self-released grant reset on sustained AI_PWR_ON_OUT',
              'old wiring failed for an unrelated reason: '+str(exc))
    else:
        raise AssertionError('accepted previous self-releasing reset wiring')
    print('PASS old U3114 reset connection rejected for sustained-fault self-release')

def compare_prior(prior_xml,actual,components):
    prior,old_components=read(prior_xml)
    old_net='/30-AI-SEQUENCER/ARM_RD_N_LOCAL'
    new_net='/30-AI-SEQUENCER/STAGE_QUAL_LOCAL'
    check(prior['U3114.6'][0]==old_net,'not the recovered prior reset circuit')
    renamed={pin:(new_net if net==old_net else net,typ)
             for pin,(net,typ) in prior.items()}
    check(renamed.keys()==actual.keys(),'endpoint inventory changed')
    changed={pin:(renamed[pin],actual[pin]) for pin in actual if renamed[pin]!=actual[pin]}
    check(changed=={'U3114.6':((new_net,'input'),('/30-AI-SEQUENCER/HOLD_LOCAL','input'))},
          'unexpected electrical delta '+str(changed))
    def candidates(cs):
        return {ref:(c.findtext('value'),c.findtext('footprint'),
                     tuple(sorted((p.get('name'),p.get('value')) for p in c.findall('property'))))
                for ref,c in cs.items()}
    check(candidates(old_components)==candidates(components),'candidate inventory changed')
    print('PASS prior native comparison:',len(actual),'endpoints;',len(components),
          'unchanged component records; only U3114.6 reconnects after local-net rename')

def main(d,prior_xml=None):
    before,_=read(d/'pre.xml')
    actual,comps=read(d/'study.xml')
    if prior_xml:
        compare_prior(prior_xml,actual,comps)
    structural(before,actual,comps)
    print('Preserved',len(before)-1,'old assignments. Reassigned C15. Total',len(actual),'endpoints')
    def reject():
        try:structural(before,actual,comps)
        except ValueError:return
        raise AssertionError('accepted broken pin')
    delta=sorted((set(actual)-set(before))|{'U1301.C15'})
    for k in delta:
        old=actual[k]
        actual[k]=('GHOST',old[1])
        reject()
        actual[k]=old
    c=comps['R3101']
    c.remove(c.find('property[@name="dnp"]'))
    reject()
    print('Rejected',len(delta),'endpoint substitutions and fitting the inhibited link')
    reports=[json.loads((d/f).read_text()) for f in ['pre.json','study.json']]
    def errors(r):
        return Counter((s['path'],v['type'],v['description'],tuple(i['uuid'] for i in v['items']))
                       for s in r['sheets'] for v in s['violations'] if v['severity']=='error')
    check(errors(reports[0])==errors(reports[1]) and sum(errors(reports[1]).values())==16,'ERC findings changed')
    check(reports[0]['ignored_checks']==reports[1]['ignored_checks'],'ERC rules changed')
    seq,=[s for s in reports[1]['sheets'] if s['path']=='/30-AI-SEQUENCER/']
    check(not seq['violations'],'control findings')
    for r in reports:
        print('ERC',dict(Counter(v['severity'] for s in r['sheets'] for v in s['violations'])),len(r['ignored_checks']),'ignored')
    logic(actual)
    reject_previous_reset(actual)
    budget()
    print('Draft study only. Keep R3101 DNP. No power, fabrication or approval.')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--prior-study',type=Path,help='native XML exported from recovered 9690da9')
    args=parser.parse_args()
    main(args.directory,args.prior_study)
