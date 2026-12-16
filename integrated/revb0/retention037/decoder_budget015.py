"""Conditional stress cases for TVP5150 planned shutdown. No emergency credit."""
import math
from retention_screen import C_NOM, ESR, LEAK, screen


def write_budget_us(actual_hz, wait_us=128, overhead_us=0):
    """10 SLEA108 writes, 2 x SLES209E normal wait provisioned on *each*.
    No finite worst-case guarantee for an unqualified or stuck bus.
    overhead_us is total additional time for adapters, settling and edges.
    """
    if not all(map(math.isfinite, (actual_hz, wait_us, overhead_us))) or not (
            0 < actual_hz <= 400000 and wait_us >= 0 and overhead_us >= 0):
        raise ValueError('invalid bus parameters')
    return 270e6 / actual_hz + 9*1.3 + 10*wait_us + 250 + overhead_us


def pulse_hold_us(start_v=3., stop_v=2.8, base_w=.5, pulse_w=0., pulse_us=0.,
                  capacitance=.8*C_NOM, esr=ESR, leakage=LEAK):
    """Conservative within the inherited model. First interval adds a load
    pulse. Bound its energy and ESR drop before computing remaining hold-up.
    Do not credit voltage recovery if cutoff was reached during the pulse.
    """
    if any(not math.isfinite(v) or v < 0 for v in (pulse_w, pulse_us)):
        raise ValueError('invalid pulse')
    steady = screen(start_v, stop_v, base_w, capacitance, esr, leakage)
    if not pulse_us or not pulse_w:
        return steady * 1e6
    watts = base_w + pulse_w
    with_pulse = screen(start_v, stop_v, watts, capacitance, esr, leakage)
    if with_pulse * 1e6 <= pulse_us:
        return with_pulse * 1e6
    power = watts + start_v*leakage + (watts/stop_v + leakage)**2 * esr
    remaining_v = math.sqrt(start_v**2 - 2*power*pulse_us*1e-6/capacitance)
    return pulse_us + screen(remaining_v, stop_v, base_w, capacitance, esr, leakage)*1e6


if __name__ == '__main__':
    print('Assumed scenarios only. No bounded shutdown time if bus stalls.')
    print('clock_hz,wait_each_us,other_total_us,command_us')
    for hz, wait, extra in ((400000, 0, 0), (400000, 128, 0), (360000, 128, 100),
                            (100000, 128, 0)):
        print(f'{hz},{wait},{extra},{write_budget_us(hz,wait,extra):.2f}')
    print('cap_fraction,pulse_extra_W,pulse_duration_us,model_hold_us')
    for fraction in (.8, 1., 1.2):
        for pulse in (0, .5, 1.):
            hold = pulse_hold_us(pulse_w=pulse, pulse_us=100, capacitance=fraction*C_NOM)
            print(f'{fraction},{pulse},100,{hold:.2f}')
