"""Exact, reviewable migrations of historical expectations for issues #3, #15, #16, #17 and #63, plus the GNSS straps in #67.

Never apply these helpers to the current board/schematic under test. They
advance old expected fixtures by the specific electrical fixes in those issues.
All remaining historical bytes and pad nets must continue to compare exactly.
"""
from copy import deepcopy
from pathlib import Path
import re
import json


def after_power003_pads(expected):
    result = deepcopy(expected)
    if 'U1301' in result:
        for pin, old in [('P8', 'AI_CSI_SUPPLY_REVIEW'), ('R7', 'AI_1V8_ANALOG')]:
            assert result['U1301'][pin] == old, ('unexpected historical CSI net', pin)
            result['U1301'][pin] = 'GND'
        # Six former NCs. Do not derive expectations from the live generator.
        for pin, net in [('N13','DEC_RESET_N'), ('N14','DEC_SDA'), ('N15','DEC_SCL'),
                         ('A14','DEC_PDN'), ('K3','CAM_CLK_DISABLE'), ('L4','AI_TAP_DISABLE')]:
            assert result['U1301'][pin] is None, ('unexpected historical decoder connection', pin)
            result['U1301'][pin] = net
    if 'U101' in result:
        assert result['U101']['45'] == 'VIDEO_EN', 'unexpected historical PB8 net'
        result['U101']['45'] = 'FC_VIDEO_DISABLE'
    if 'U102' in result:
        for pin in ('5', '8'):
            assert result['U102'][pin] == '+3V3_IMU', 'unexpected historical gyro supply'
            result['U102'][pin] = '+3V3_FC'
    if 'U1701' in result:
        before = {'1': '1V8_AI_AON', '2': 'GND', '3': 'AI_AON_EN', '4': 'AI_PRIMARY_VIN', '5': 'GND'}
        assert result['U1701'] == before, 'unexpected historical ST regulator pinout'
        result['U1701'] = {'1': 'AI_PRIMARY_VIN', '2': 'GND', '3': 'AI_AON_EN', '4': None, '5': '1V8_AI_AON'}
    return result


def after_power003_sheet(name, expected):
    for issue in ('003', '017', '015pilot', '015', '015clock', '016tap', '016flight',
                  '016aon', '003grid', '015sources', '016flash', '003gyro', '016esc', '063gyro'):
        expected = _migrate_sheet(name, expected, issue)
    expected = _migrate_sheet(name, expected, "016lands")
    return _migrate_sheet(name, expected, "067gnss")


def _migrate_sheet(name, expected, issue):
    patch = ''.join(json.loads((Path(__file__).parent / f'fixtures/issue{issue}-schematic.json').read_text()))
    sections = patch.split('diff --git ')[1:]
    section = next((s for s in sections if s.splitlines()[0].endswith('/' + name)), None)
    if section is None:
        return expected
    lines = expected.decode().splitlines(keepends=True)
    output = []
    consumed = 0
    for hunk in re.split(r'^@@ ', section, flags=re.M)[1:]:
        header, *body = hunk.splitlines(keepends=True)
        match = re.match(r'-(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@', header)
        assert match, 'invalid reviewed migration hunk'
        start = int(match[1]) - 1
        assert start >= consumed
        output.extend(lines[consumed:start])
        consumed = start
        for line in body:
            if line.startswith(('index ', '--- ', '+++ ')):
                break
            prefix, value = line[:1], line[1:]
            if prefix in (' ', '-'):
                assert consumed < len(lines) and lines[consumed] == value, (name, consumed + 1)
                consumed += 1
            if prefix in (' ', '+'):
                output.append(value)
    output.extend(lines[consumed:])
    return ''.join(output).encode()
