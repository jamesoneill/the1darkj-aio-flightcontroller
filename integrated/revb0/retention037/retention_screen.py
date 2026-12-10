"""Conditional energy bound for an assumed constant input-power load. Not a device guarantee.
Ignore existing MLCCs completely. Model capacitor tolerance, assumed ESR and leakage,
not arbitrary reverse-current pulse, actual load profile, temperature or control timing.
"""
import math
C_NOM=2*470e-6
C_TOL=C_NOM*.8
MASS_G=2*.22295
LEAK=2*296.1e-6
ESR=.035/2

def screen(vstart, vend, watts, capacitance=C_TOL, esr=ESR, leakage=LEAK):
    if not all(math.isfinite(v) for v in (vstart,vend,watts,capacitance,esr,leakage)) or not (vstart>vend>0 and watts>0 and capacitance>0 and esr>=0 and leakage>=0):
        raise ValueError('invalid parameters')
    # For terminal voltage >= vend, load current is <= watts/vend. Leakage modeled as a parallel current drain.
    current=watts/vend+leakage
    cutoff=vend+current*esr
    if cutoff>=vstart:return 0.0
    power=watts+vstart*leakage+current**2*esr
    return capacitance*(vstart**2-cutoff**2)/(2*power)

if __name__=='__main__':
    print('Conditional screen: polymer bank alone, initial -20% capacitance, assumed ESR and leakage')
    print('start_V,stop_V,input_W,hold_ms')
    for start in (3.0,3.2,3.28,3.5,4.0):
        for stop in (3.11605,2.8):
            if start<=stop:continue
            for power in (.1,.25,.5,1.0):print(f'{start},{stop},{power},{1000*screen(start,stop,power):.4f}')
    print('illustrative ideal charge time at .475A constant current, +20% polymer and +20% 44uF ceramic, no load, 4.2V:',(C_NOM+44e-6)*1.2*4.2/.475*1000,'ms')
