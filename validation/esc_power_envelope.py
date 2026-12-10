#!/usr/bin/env python3
"""Sanity check for candidate MOSFET conduction, power conversion. NOT a thermal/switching simulation."""
from pathlib import Path
import csv,json
D=Path(__file__).resolve().parent
rhigh=0.085 # AO3401A max @ -2.5 VGS, 25C in data sheet; not worst at hot
rlow=0.027 # IRLML6244 max @ +2.5 VGS, 25C
rows=[]
for amps in [0.5,1.0,1.5,2.0,3.0,4.0,5.0]:
 loss=amps**2*(rhigh+rlow)
 rows.append({'illustrative_current_A':amps,'P_channel_conduction_W':round(amps**2*rhigh,3),
 'N_channel_conduction_W':round(amps**2*rlow,3),'one_PplusN_current_path_W':round(loss,3),
 'interpretation':'Simplified simultaneous conducting path, excludes PWM duty, third phase, switching, routing, hot RDSon, body-diode recovery and back-EMF'})
with (D/'esc-loss-screening.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
boost=[]
for cell_v in [2.8,3.0,3.3,3.7,4.2]:
 for load_A in [0.2,0.5,1.0]:
  boost.append({'cell_voltage_V':cell_v,'video_load_5V_A':load_A,'video_load_W':round(5*load_A,2),'battery_amps_at_assumed_85pct_efficiency':round(5*load_A/(cell_v*0.85),2)})
with (D/'video-boost-battery-current.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=boost[0]);w.writeheader();w.writerows(boost)
assumptions={'fet_p_channel_max_RDSon_25C_at_minus_2p5V_ohm':rhigh,'fet_n_channel_max_RDSon_25C_at_plus_2p5V_ohm':rlow,
 'video_boost_assumed_efficiency':0.85,'note':'NOT an electrical/thermal rating. MOSFET switching and hot behavior require measurement; 5A continuous per motor NOT APPROVED.',
 'max_cell_voltage_normal':4.2,'minimum_useful_cell_voltage':'TBD motor/prop/cell under load; do not infer from logic regulator voltage',
 'mosfet_loss_rows':rows,'boost_rows':boost}
(D/'power-envelopes.json').write_text(json.dumps(assumptions,indent=2)+'\n')
assert round(2**2*(rhigh+rlow),3)==0.448
assert 2.8<5.0
print('ESC/power screening complete:',len(rows),'FET points;',len(boost),'boost points. NOT a thermal rating.')
