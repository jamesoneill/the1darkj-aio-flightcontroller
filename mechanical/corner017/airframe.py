"""#17: conservative planar screens for a proposed 40 mm H1-forward assembly."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from frame import BOARD, HUB, POST, PROP, check, extract, trial

MASS_ITEMS = (
    'populated_aio_including_rx_esc_gnss_ai', 'camera_and_all_optics',
    'vtx', 'antennas_and_feeds', 'four_motors_with_leads', 'four_propellers',
    'frame_guards_and_canopy', 'mounts_fasteners_and_retention',
    'matched_1s2p_pack_with_lead', 'remaining_wiring_connectors_and_solder',
)
TEMPLATE = Path(__file__).with_name('airframe-inputs.json')


def number(value, *, positive=False):
    check(type(value) in (int, float) and math.isfinite(value), 'finite number required')
    if positive:
        check(value > 0, 'positive dimension or quantity required')
    return value


def source(row):
    check(isinstance(row, dict) and isinstance(row.get('source'), str)
          and row['source'].strip(), 'input source required')


def budget(masses, phases):
    """Every mass is a group total; each power is at the battery terminals."""
    check(set(masses) == set(MASS_ITEMS), 'wrong aircraft mass categories')
    totals = []
    unknown = []
    for name, row in masses.items():
        if row is None:
            unknown.append(name)
        else:
            source(row)
            totals.append(number(row['g'], positive=True))
    energy = None
    if phases is not None:
        check(isinstance(phases, list) and phases, 'empty mission')
        joules = []
        for phase in phases:
            source(phase)
            joules.append(number(phase['seconds'], positive=True)
                           * number(phase['mean_battery_w'], positive=True))
        energy = number(math.fsum(joules) / 3600, positive=True)
    subtotal = math.fsum(totals)
    return dict(entered_subtotal_g=subtotal, missing_mass_groups=unknown,
                all_up_g=None if unknown else subtotal, mission_Wh=energy)


def pack_margins(pack, model, board):
    """XY projection only. Require positive separation from all reservations."""
    source(pack)
    x, y = number(pack['x']), number(pack['y'])
    w, d = (number(pack[key], positive=True) for key in ('width', 'depth'))
    number(pack['height'], positive=True)  # recorded, never treated as z qualification
    tol = number(pack['reserve'])
    check(tol >= 0, 'negative reserve')

    def distance(point):
        return math.hypot(max(abs(x-point[0])-w/2, 0), max(abs(y-point[1])-d/2, 0))

    nearest = min(map(distance, model['motors']))
    return dict(prop=nearest-PROP/2-tol, guard=nearest-model['outer']-tol,
                posts=min(map(distance, board['mounts'].values()))-POST-tol,
                downward_aperture=distance((0, 0))-model['central_clear_radius']-tol)


def cone_margin(reserve, cone):
    """Conservative expansion from the entire reserved courtyard."""
    source(cone)
    angle = number(cone['half_angle_deg'], positive=True)
    check(angle < 90, 'invalid optical half-angle')
    shift = number(cone['offset_and_tolerance'])
    check(shift >= 0, 'negative optical allowance')
    return reserve - shift - number(cone['distance_to_exit'], positive=True) * math.tan(math.radians(angle))


def audit(board, inputs):
    check(board['width'] == 40, '40 mm study only')
    check(set(inputs) == {'diagonal_mm', 'mass_g', 'flight_phases', 'pack_mm', 'cones_mm'},
          'unexpected input keys')
    model = trial(board, base=number(inputs['diagonal_mm'], positive=True))
    margins = model['radial_budget_over_courtyards']
    check(set(inputs['cones_mm']) == set(margins), 'sensor IDs')
    cones = {ref: None if data is None else cone_margin(margins[ref], data)
             for ref, data in inputs['cones_mm'].items()}
    pack = inputs['pack_mm']
    pack_gaps = None if pack is None else pack_margins(pack, model, board)
    gaps = {key: model[key] for key in ('board_to_prop', 'board_to_guard', 'guard_to_guard')}
    gaps.update(margins)
    gaps.update({'cone_'+ref: val for ref, val in cones.items() if val is not None})
    if pack_gaps:
        gaps.update({'pack_'+name: val for name, val in pack_gaps.items()})
    # BETAFPV 1102, provisional M1.4 nominal shank, NOT clearance drill or head.
    gaps['motor_land_to_nominal_shank_edge'] = HUB - 6.6/2 - 1.4/2
    leads = model['phase_pad_to_motor_axis']
    check(all(math.isfinite(v) for v in [*leads.values(), *gaps.values()]), 'invalid geometry')
    return {
        'study_board_sha256': board['sha256'],
        'h1_to_front_deg': board['front_offset_deg'],
        'arrows_aligned_to_h1': board['front_offset_deg'] == 0,
        'projected_margins_mm': gaps,
        'contacts_or_overlaps': [key for key, value in gaps.items() if value <= 0],
        'cone_margin_mm': cones, 'pack_margins_mm': pack_gaps,
        'axis_to_phase_pad_mm': leads,
        'candidate_four_motor_g_by_kv': {'18000': round(4*2.95, 2), '22000': round(4*2.79, 2)},
        'budget': budget(inputs['mass_g'], inputs['flight_phases']),
        'fit_verified': False, 'release': False,
    }


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--inputs', type=Path, default=TEMPLATE)
    arg.add_argument('--board', type=Path, default=BOARD)
    args = arg.parse_args()
    raw = args.inputs.read_bytes()
    result = audit(extract(args.board), json.loads(raw))
    result['inputs_sha256'] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
