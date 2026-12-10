"""Static tolerance and illustrative latency screen, not guaranteed timing."""
from itertools import product
from math import log

def corners():
    # Initial 0.1% + 25 ppm/K for 100 K; independent worst-case signs.
    for a,b,c,d in product((-1,1),repeat=4):
        rt=73200*(1+a*.0035); rb=10000*(1+b*.0035)
        ref=.405*(1+c*.02); bias=d*25e-9
        yield ref*(1+rt/rb)+bias*rt

def falling_rc_s(v0,v1,trip,cap=1e-9):
    if not v1<trip<v0: raise ValueError('step must cross trip')
    return (73200*10000/(73200+10000))*cap*log((v0-v1)/(trip-v1))

def report():
    lo,hi=min(corners()),max(corners())
    print(f'Nominal trip: {.405*8.32:.5f} V; static fall corners: {lo:.5f} to {hi:.5f} V')
    print(f'Conservative rising screen (incl 3% hysteresis): {hi*1.03:.5f} V')
    print(f'Nominal divider current at 4.2V: {4.2/83200*1e6:.2f} uA')
    print(f'Nominal RC step 4.2 to 0V crossing: {falling_rc_s(4.2,0,lo)*1e6:.2f} us')
    for v in (3.0,lo,3.5):
        # Idealized starting reservoir voltage, not a predicted battery/load waveform.
        t=17.6e-6*(v*v-2.8**2)/(2*.5)
        print(f'Illustrative 17.6uF, {v:.3f}V to 2.8V, 0.5W: {t*1e6:.2f} us')
    print('TPS3808 SENSE assertion 20us typical only; no maximum specified. Timing NOT qualified.')
if __name__=='__main__':report()
