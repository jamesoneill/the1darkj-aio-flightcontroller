#!/usr/bin/python3
"""Verify rejection by the standalone HDI audit. Mutate fresh in-memory copies only."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import io
from pathlib import Path
import pcbnew as k

from check_lasers import check, need


def via(b):
    result, = [t for t in b.GetTracks()
               if t.GetClass() == 'PCB_VIA' and tuple(t.GetPosition()) == (115250000,120500000)]
    return result


def trace(b, start, layer):
    result, = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and
               t.GetLayer() == layer and tuple(t.GetStart()) == start]
    return result


def pad(b, ref, pin):
    result, = [p for p in b.GetPads() if p.GetParentFootprint().GetReference() == ref and p.GetNumber() == pin]
    return result


CASES = [
    ('larger aperture', lambda b: via(b).SetDrill(125000), 'laser geometry'),
    ('smaller target', lambda b: via(b).SetWidth(k.In1_Cu, 280000), 'laser geometry'),
    ('shifted opening', lambda b: via(b).SetPosition(k.VECTOR2I(115260000,120500000)), 'positions'),
    ('unmasked laser', lambda b: via(b).SetFrontTentingMode(k.TENTING_MODE_NOT_TENTED), 'exposed'),
    ('off-centre landing', lambda b: trace(b,(115250000,120500000),k.In1_Cu).SetStart(
        k.VECTOR2I(115260000,120500000)), 'one end'),
    ('via near exposed pad', lambda b: pad(b,'U304','4').SetLocalSolderMaskMargin(190000), 'opening'),
    ('via near copper pad', lambda b: pad(b,'U304','4').SetSize(k.VECTOR2I(910000,400000)), 'pad or opening'),
    ('clock trace too close', lambda b: trace(b,(117250000,114240000),k.F_Cu).SetWidth(260000),
     'laser to track')
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    path = parser.parse_args().board.resolve(strict=True)
    original = sha256(path.read_bytes()).hexdigest()
    print('KiCad', k.GetBuildVersion(), path.name, original)
    with redirect_stdout(io.StringIO()):
        check(k.LoadBoard(str(path)))
    print('Accepted original geometry.')
    for label, mutate, reason in CASES:
        b = k.LoadBoard(str(path))
        mutate(b)
        try:
            with redirect_stdout(io.StringIO()):
                check(b)
        except ValueError as exc:
            need(reason in str(exc), f'unexpected failure for {label} {exc}')
            print('Rejected',label)
        else:
            raise ValueError('missed corruption '+label)
    need(sha256(path.read_bytes()).hexdigest() == original,'input file changed')
    print('PASS',len(CASES),'rejected mutations. Unchanged input.')


if __name__ == '__main__':
    main()
