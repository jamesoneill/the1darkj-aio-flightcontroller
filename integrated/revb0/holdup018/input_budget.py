"""Static resistive sensitivity model; not a qualified battery, converter or fault model.

Battery voltage is at AIO VBAT after battery/wiring/motor sag, before U2201.
All loads are hypothetical. R values are selected sensitivity points, not
bounds across arbitrary current/temperature; LM66100 values at 200mA only.
"""
import math


def screen(vbat, load_w, efficiency, series_ohm, limit_a, auxiliary_input_a=0.):
    """Find the low-current constant-power root, reserving auxiliary input current.

    Return infeasible if no real solution, current exceeds limit, or converter
    terminal voltage is nonpositive. Does not model current-limit dynamics.
    """
    values=(vbat,load_w,efficiency,series_ohm,limit_a,auxiliary_input_a)
    if not all(math.isfinite(x) for x in values) or not (vbat>0 and load_w>=0 and 0<efficiency<=1 and series_ohm>=0 and limit_a>0 and auxiliary_input_a>=0):
        raise ValueError('Invalid static model input')
    # P/eta = (V - RI)(I-Iaux), I includes the input current of auxiliary loads.
    effective_v=vbat-series_ohm*auxiliary_input_a
    demand=load_w/efficiency
    disc=effective_v**2-4*series_ohm*demand
    if effective_v<=0 or disc<0:
        return None
    primary_a=2*demand/(effective_v+math.sqrt(disc))
    total_a=primary_a+auxiliary_input_a
    vin=vbat-total_a*series_ohm
    return {'total_a':total_a,'converter_vin_v':vin,'series_loss_w':total_a**2*series_ohm,'within_static_limit':total_a<=limit_a and vin>0}


def output_capacity(vbat, efficiency, series_ohm, limit_a, auxiliary_input_a=0.):
    # Check domain through screen; maximum of the quadratic on [Iaux, Ilimit].
    screen(vbat,0,efficiency,series_ohm,limit_a,auxiliary_input_a)
    if auxiliary_input_a>=limit_a:return 0.
    peak=min(limit_a, (vbat+series_ohm*auxiliary_input_a)/(2*series_ohm)) if series_ohm else limit_a
    return max(0.,efficiency*(vbat-series_ohm*peak)*(peak-auxiliary_input_a))


if __name__=='__main__':
    for voltage in (2.8,3.3,3.7,4.2):
        for auxiliary in (0.,.05,.1):
            result=screen(voltage,3.3076923077*.5,.85,.365,.475,auxiliary)
            capacity=output_capacity(voltage,.85,.365,.475,auxiliary)/3.3076923077
            print(f'VBAT={voltage:.1f} V, aux={auxiliary*1000:.0f} mA: primary demand 500mA, modeled total input {result["total_a"]*1000:.1f} mA, 475mA-limit primary output capacity {capacity*1000:.1f} mA, within static limit={result["within_static_limit"]}')
    print('Model only: 85% assumed efficiency, 365mohm sensitivity point, 475mA nominal-resistor table minimum. No hardware approval.')
