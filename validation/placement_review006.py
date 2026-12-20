"""Issue #6: explicit reviewed coordinate migration for historical placement tests.

Only two testpoint positions change. The six new U1301 nets in #15
are checked separately by power_review003 and test_decoder015.
"""
from copy import deepcopy

RELOCATIONS = {
    'TP1501': ((106.5, 119.5), (106.5, 120.0), 'B'),
    'TP1601': ((128.75, 130.25), (128.5, 133.25), 'F'),
}

AON_RELOCATIONS = {
    'U1701': ((106.25, 111.25), (112.5, 129.75), 'F'),
    'C1701': ((102.5, 110.0), (112.5, 132.5), 'F'),
    'C1702': ((102.5, 108.25), (108.75, 128.75), 'F'),
    'R1701': ((108.25, 111.25), (109.25, 127.25), 'F'),
}


def after_courtyard_repairs(historical):
    expected = deepcopy(historical)
    for ref, old_file, new_file in (
        ('U101', 'AIO_FC.pretty/AT32F435CGU7_QFN48_6x6_P0.4_EP3.17', 'Artery_AT32F435CxU7_QFN48_DRAFT'),
        ('U102', 'vendor/Package_LGA.pretty/LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y', 'TDK_ICM42688P_LGA14_DRAFT'),
    ):
        if ref in expected:
            original = 'integrated/../rev-a5-source/flight/subsection/' + old_file + '.kicad_mod'
            if expected[ref]['source_footprint'] != original:
                raise AssertionError('Unexpected historical footprint for ' + ref)
            expected[ref]['source_footprint'] = ('integrated/revb0/flightland016/'
                                                  'The1DarkJ_B0_Flight016.pretty/' + new_file + '.kicad_mod')
    if 'U1701' in expected:
        row = expected['U1701']
        base = 'integrated/revb0/aon013/the1darkj-B0-AON.pretty/'
        if (row['value'], row['source_footprint'], row['connected_named_pads']) != (
            'LD39020ADTPU18R', base+'ST_DFN4_1x1_LD39020_DRAFT.kicad_mod', 5):
            raise AssertionError('Unexpected historical AON regulator')
        row.update(value='LP5907MFX-1.8/NOPB', source_footprint=base+'TI_DBV0005A_LP5907_DRAFT.kicad_mod', connected_named_pads=4)
    if 'U1301' in expected:
        if expected['U1301']['connected_named_pads'] != 69:
            raise AssertionError('Unexpected historical U1301 pad count')
        expected['U1301']['connected_named_pads'] = 75
    for reference, (old, new, side) in (RELOCATIONS | AON_RELOCATIONS).items():
        if reference not in expected:
            continue
        row = expected[reference]
        if (row['x_mm'], row['y_mm']) != old or row['side'] != side:
            raise AssertionError('Unexpected historical location for ' + reference)
        row['x_mm'], row['y_mm'] = new
    return expected
