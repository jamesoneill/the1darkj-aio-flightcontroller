"""Illustrative static / ideal charge screen, not a transient model or acceptance gate."""
import math

# TI SLVS841G section 6.5, 49.9 kohm nominal test point; NOT resistor/temperature corner expansion.
LIMIT_A=(.475,.520,.565)
RON_MAX_OHM=.135

def charge_time_floor_s(cap_f, delta_v, limit_a, load_a=0):
    """Ideal fastest charge at a constant specified current limit, with constant load."""
    if not all(math.isfinite(x) for x in (cap_f,delta_v,limit_a,load_a)) or cap_f<=0 or delta_v<=0 or load_a<0 or limit_a<=load_a:
        raise ValueError('No positive charging current or invalid input')
    return cap_f*delta_v/(limit_a-load_a)

def series_loss(current_a):
    if not math.isfinite(current_a) or current_a<0: raise ValueError('invalid current')
    return current_a*RON_MAX_OHM,current_a**2*RON_MAX_OHM

if __name__=='__main__':
    for load in (0.,.2,.4):
        print(f'Illustrative {load:.1f} A load: 44uF to 4.2V, 475mA limit constant-current charge floor {charge_time_floor_s(44e-6,4.2,.475,load)*1e6:.1f} us')
    for current in (.2,.4):
        v,p=series_loss(current);print(f'At {current:.1f} A: limiter drop {v*1000:.1f} mV; loss {p*1000:.1f} mW (max RON, specified conditions)')
    print('No guaranteed inrush waveform, actual load, hold-up timing or battery impedance. Not qualified.')
