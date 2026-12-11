"""Static DC corner screening, not loop stability, sequencing or hardware qualification."""
import itertools
import json

def corners(top, bottom, relative_error):
    # TI SLVSEU9D table 8.5: 0.5 V +/-1% in PWM, IFB <=100 nA.
    # Use both signs for IFB conservatively. KCL at the feedback node.
    return [v*(1+top*a/(bottom*b))+i*top*a
            for v,a,b,i in itertools.product((.495,.505),
                (1-relative_error,1+relative_error),
                (1-relative_error,1+relative_error),(-100e-9,100e-9))]

def evaluate():
    # Independent resistor TCRs, each +/-25 ppm/K and a 100 K excursion.
    # Initial tolerance added linearly to temperature budget. Aging not included.
    err=.001+100*25e-6
    old=corners(511000,91000,.01)
    new=corners(51100,9100,err)
    # TI SBVS050N section 6.5: 3.07 V falling threshold +/-1.5%, hysteresis <=2.5%.
    rise=3.07*1.015*1.025
    nom=.5*(1+51100/9100)
    return dict(nominal_v=nom,low_v=min(new),high_v=max(new),
                supervisor_max_rise_v=rise,margin_v=min(new)-rise,
                old_low_v=min(old),old_high_v=max(old),old_margin_v=min(old)-rise,
                resistor_error_fraction=err,corners_each=len(new),
                added_nominal_divider_w=nom**2*(1/60200-1/602000))

if __name__=='__main__':
    print(json.dumps(evaluate(),indent=2))
