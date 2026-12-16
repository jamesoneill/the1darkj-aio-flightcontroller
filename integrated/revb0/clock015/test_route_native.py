#!/usr/bin/python3
"""Run the native clock audit and verify rejection of deliberate track deletions.
Requires KiCad 10 pcbnew and an adjacent audit_route.py. Never saves a real board.
"""
import argparse
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('baseline', type=Path)
    ap.add_argument('board', type=Path)
    ap.add_argument('xml', type=Path, nargs='?', help='native XML, default export sibling schematic')
    args = ap.parse_args()
    cmd = [sys.executable, '-B', str(Path(__file__).with_name('audit_route.py')),
           str(args.baseline.resolve(strict=True))]
    board = args.board.resolve(strict=True)

    raw = board.read_text(encoding='utf-8')
    # The route stage serializes one segment per line in routing.json order.
    segments = [s for s in raw.splitlines() if s.startswith('(segment ')]
    if len(segments) != 43:
        raise ValueError('revisit mutation cases after generator change')
    with TemporaryDirectory() as work:
        xml = args.xml
        if xml is None:
            xml = Path(work) / 'native.xml'
            sch = board.with_name('the1darkj-whoop-aio.kicad_sch').resolve(strict=True)
            subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format',
                            'kicadxml', '-o', str(xml), str(sch)], check=True)
        subprocess.run([*cmd, str(board), str(xml)], check=True)
        trial = Path(work) / 'broken.kicad_pcb'
        for n, pin in [(4,2), (12,1), (19,5), (29,4), (35,3), (42,3)]:
            trial.write_text(raw.replace(segments[n-1], '', 1), encoding='utf-8')
            run = subprocess.run([*cmd, str(trial), str(xml)], capture_output=True, text=True)
            diagnostic = f'ValueError: U304.{pin} wrong island'
            if run.returncode != 1 or diagnostic not in run.stderr:
                raise ValueError(f'expected {diagnostic}, got {run.returncode} {run.stderr}')
            print(f'Rejected missing route segment {n} on U304.{pin}')


if __name__ == '__main__':
    main()
