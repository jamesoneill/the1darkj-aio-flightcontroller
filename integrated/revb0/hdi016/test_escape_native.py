"""Run the native two-net check plus disposable copper fault trials.

Use KiCad 10 system Python with the original clock board then the HDI board.
"""
import argparse
from pathlib import Path
import tempfile
import pcbnew as k
from audit_escape import evaluate, require


def edits(lines):
    # Generated records are intentionally one line each on this draft.
    segments = [s for s in lines if s.startswith('(segment ')]
    vias = [v for v in lines if v.startswith('(via micro ')]
    require((len(segments), len(vias)) == (53,4), 'Review changed generator output')
    for i, piece in enumerate(segments[-9:], 1):
        yield f'missing new track {i}',piece, '', 'unexpected trace set'
    for i, via in enumerate(vias, 1):
        yield f'missing laser {i}',via, '', 'incorrect four via positions or nets'
    for reason, before, after, expected in [
            ('laser diameter', '(drill 0.1)', '(drill 0.11)', 'laser geometry'),
            ('land diameter', '(size 0.3)', '(size 0.28)', 'laser geometry'),
            ('incorrect depth', '"In1.Cu"', '"In2.Cu"', 'laser geometry'),
            ('incorrect process', '(via micro ', '(via blind ', 'laser geometry'),
            ('moved landing', '(at 115.25 120.5)', '(at 115.35 120.5)',
             'incorrect four via positions or nets')]:
        yield reason, vias[0], vias[0].replace(before,after), expected
    lead = segments[-9]
    yield 'P13 width', lead, lead.replace('(width 0.12)','(width 0.2)'), 'unexpected trace set'
    tap, = [s for s in segments if s.startswith('(segment (start 117.715 115.375) (end 117.68 115.41)')]
    yield 'junction moved', tap, tap.replace('115.375','115.365'), 'enable tap changed'
    yield 'original copper missing',segments[0], '', 'unexpected trace set'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('parent',type=Path)
    ap.add_argument('study',type=Path)
    args=ap.parse_args()
    original=args.parent.resolve(strict=True)
    candidate=args.study.resolve(strict=True)
    print('KiCad',k.GetBuildVersion())
    base=k.LoadBoard(str(original))
    good=k.LoadBoard(str(candidate))
    evaluate(base,good)
    raw=candidate.read_text(encoding='utf-8')
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        for label, old, new, expected in edits(raw.splitlines()):
            require(raw.count(old)==1 and old!=new, 'stale fault injection '+label)
            path=Path(tmp)/(f'disposable-{count}.kicad_pcb')
            path.write_text(raw.replace(old,new,1),encoding='utf-8')
            mutant=k.LoadBoard(str(path))
            try:
                evaluate(base,mutant)
            except ValueError as exc:
                if expected not in str(exc):
                    raise
                count+=1
                print('Rejected', label)
            else:
                raise AssertionError('missed fault '+label)
    require(count==21,'mutation count')
    print('PASS 21 deliberate copper edits rejected. No hardware approval.')


if __name__=='__main__':
    main()
