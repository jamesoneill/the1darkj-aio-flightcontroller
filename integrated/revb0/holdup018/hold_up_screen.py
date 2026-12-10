"""Ideal constant-power energy screen, NOT a regulator or transient simulation."""
import math, json

def duration_s(c_f, start_v, end_v, power_w):
    if not (all(math.isfinite(v) for v in (c_f,start_v,end_v,power_w)) and c_f>0 and start_v>end_v>=0 and power_w>0):
        raise ValueError('invalid energy screen inputs')
    return c_f*(start_v**2-end_v**2)/(2*power_w)

def required_f(duration, start_v, end_v, power_w):
    if not math.isfinite(duration) or duration<=0: raise ValueError('invalid duration')
    return duration/duration_s(1.,start_v,end_v,power_w)

def evaluate():
    # All voltages, residual input loads, 40% effective capacitance and target times are scenarios, not requirements.
    return [{'start_v':v,'end_v':2.8,'input_power_w':p,'nominal_us':duration_s(44e-6,v,2.8,p)*1e6,'illustrative_derated_us':duration_s(17.6e-6,v,2.8,p)*1e6,'required_effective_uf_for_1ms':required_f(.001,v,2.8,p)*1e6} for v in (3.,3.5,4.) for p in (.1,.5,1.)]
if __name__=='__main__': print(json.dumps(evaluate(),indent=2))
