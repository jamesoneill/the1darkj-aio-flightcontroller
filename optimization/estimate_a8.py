#!/usr/bin/env python3
"""Parametric power+PCB material model; no real aircraft measurements.
Run from any cwd: python3 optimization/estimate_a8.py
Outputs CSV/JSON to optimization/. No unsupported endurance predictions.
"""
from __future__ import annotations
import json, math, csv
from pathlib import Path
P = Path(__file__).resolve().parent
cfg=json.loads((P/'inputs.json').read_text())
b=cfg['board']; v=cfg['power_w']

def pcb_material_mass_g(length_mm, width_mm, thickness_mm):
    # Copper replaces some dielectric within the finished thickness.
    area_mm2=length_mm*width_mm - b['hole_count']*math.pi*(b['hole_diameter_mm']/2)**2
    inner_layers=b['layers']-2
    equivalent_copper_mm=2*b['outer_copper_um']/1000*b['outer_fill_fraction'] + inner_layers*b['inner_copper_um']/1000*b['inner_fill_fraction']
    assert thickness_mm > equivalent_copper_mm > 0
    copper_g=area_mm2*equivalent_copper_mm*1e-3*b['copper_density_g_cm3']
    dielectric_g=area_mm2*(thickness_mm-equivalent_copper_mm)*1e-3*b['fr4_density_g_cm3_assumed']
    return round(copper_g+dielectric_g+b['soldermask_finish_g_allowance'],3)

def battery_power_w(motor_w,ai=True,camera='5V',outdoor=True):
    fc=v['flight_processor_assumed']+v['uart_elrs_receiver_assumed']+v['downward_flow_and_tof_assumed'] + (v['gps_tracking_vendor'] if outdoor else v['gps_psm_example_vendor'])
    video5=v['vtx_assumed']
    if camera=='5V': video5+=v['camera_5v_c03_vendor']
    elif camera=='3V3': fc+=v['camera_3v3_c03_vendor']
    else: raise ValueError(camera)
    aux=v['ai_processor_and_storage_assumed']+v['video_decoder_vendor_typical'] if ai else 0.0
    return motor_w + fc/v['regulator_3v3_efficiency_assumed'] + video5/v['regulator_5v_efficiency_assumed'] + aux/v['ai_regulator_total_efficiency_assumed']

def run():
    boards=[]
    for length in (33,36,40):
        for thick in (0.6,0.8,1.0):
            boards.append({'board_mm':f'{length}x{length}', 'thickness_mm':thick,'mass_material_model_g':pcb_material_mass_g(length,length,thick),
                           'status':'Unapproved packaging / stackup trial' if (length!=40 or thick!=0.8) else 'Current mechanical target only'})
    scenarios=[]
    for motor in (8.,12.,20.):
        for cam,ai in [('5V',True),('3V3',True),('5V',False),('3V3',False)]:
            pwr=battery_power_w(motor,ai,cam,True)
            scenarios.append({'motor_assumed_W':motor,'camera_supply':cam,'AI_active':str(ai),'battery_input_assumed_W':round(pwr,3),
                              'current_at_3v0_A':round(pwr/3.,3),'caution':'Motor, radio, camera, AI loads and rail efficiencies not measured'})
    with (P/'pcb_material_sensitivity.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=boards[0]);w.writeheader();w.writerows(boards)
    with (P/'power_scenarios.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=scenarios[0]);w.writeheader();w.writerows(scenarios)
    base=battery_power_w(12,True,'5V');new=battery_power_w(12,True,'3V3');eco=battery_power_w(12,False,'3V3')
    assert new < base and eco < new
    assert pcb_material_mass_g(36,36,0.8)<pcb_material_mass_g(40,40,0.8)
    result={
       'release_status':'NOT MANUFACTURABLE: unfinished RF/AI schematics and no routed electrical PCB',
       'board_target_material_model_g':pcb_material_mass_g(40,40,0.8),
       'board_36mm_if_fits_material_model_g':pcb_material_mass_g(36,36,0.8),
       'pcb_mass_not_included':'solder, assembled components, cables, battery, camera, VTX, antenna, motors, frame; copper fill and density assumed',
       '12W_motor_example':{'base_5V_camera_AI_on_W':round(base,3), '3V3_cam_AI_on_W':round(new,3),
                           '3V3_cam_AI_off_W':round(eco,3),
                           '3V3_camera_saving_W':round(base-new,3),
                           'AI_off_saving_vs_3V3_AI_on_W':round(new-eco,3)},
       'assumptions_source':'optimization/inputs.json',
       'notes':['Motor power example is not a measured hover load.','C03 values are part-specific. Validate installed camera before selecting 3V3.','AI off unavailable for missions relying on AI.', 'GPS PSM only while the flight mode does not require fast position fixes.']
    }
    (P/'a8-model-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':run()
