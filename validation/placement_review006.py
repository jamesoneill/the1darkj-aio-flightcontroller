"""Issue #6: explicit reviewed coordinate migration for historical placement tests.

Only the two testpoint positions change. Net, geometry, side, value and all
unrelated coordinates still use the complete historical equality assertions.
"""
from copy import deepcopy

RELOCATIONS = {
    'TP1501': ((106.5, 119.5), (106.5, 120.0), 'B'),
    'TP1601': ((128.75, 130.25), (128.5, 133.25), 'F'),
}

def after_courtyard_repairs(historical):
    expected = deepcopy(historical)
    for reference, (old, new, side) in RELOCATIONS.items():
        if reference not in expected:
            continue
        row = expected[reference]
        if (row['x_mm'], row['y_mm']) != old or row['side'] != side:
            raise AssertionError('Unexpected historical location for ' + reference)
        row['x_mm'], row['y_mm'] = new
    return expected
