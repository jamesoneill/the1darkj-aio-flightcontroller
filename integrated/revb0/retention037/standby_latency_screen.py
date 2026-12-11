"""Optimistic lower-bound bus latency, not a guaranteed emergency sequence."""
from retention_screen import screen, C_TOL

def ideal_hold_us(capacitance, start, end, power):
    """Lossless energy ceiling for fixed load and specified effective C only."""
    return 1e6 * capacitance * (start**2-end**2) / (2*power)

def minimum_us(hz):
    if not 0 < hz <= 400_000:
        raise ValueError('TVP5150AM1 I2C clock outside supported range')
    # Ten separate writes: address, register, data, ACK per byte. Ignore bus
    # free/START/STOP, device extra waiting, stretching, GPIO and CPU overhead.
    return 10 * 27 / hz * 1e6 + 250

if __name__ == '__main__':
    print('bus_Hz,optimistic_command_us,model_hold_at_3V_0.5W_us,ideal_ceiling_polymer_plus_assumed_ceramic_us,ideal_margin_us')
    for hz in (100000,400000):
        hold=screen(3.0,2.8,.5)*1e6
        delay=minimum_us(hz)
        ceiling=ideal_hold_us(C_TOL+17.6e-6,3.0,2.8,.5)
        print(f'{hz},{delay:.2f},{hold:.2f},{ceiling:.2f},{ceiling-delay:.2f}')
