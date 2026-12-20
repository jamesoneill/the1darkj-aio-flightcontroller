"""Recheck the selected HDI cross-section against the public calculator catalog."""
import argparse
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
SOURCE = 'https://jlcpcb.com/api/jlcTools/impedance/selectPageImpedanceDefaultTemplate'
QUERY = {'pageNum': 1, 'pageSize': 99999, 'plateLayerNumber': 6, 'plateThickness': 0.8,
         'cuprumThickness': 1, 'boardType': 3, 'usePurpose': 1, 'innerCopperThickness': 0.5}
NAME = 'JLCH06081HN1-1078'


def project(response):
    if response['result'] != 'success':
        raise ValueError('Catalog request unsuccessful')
    row, = (r for r in response['body']['list'] if r['appointName'] == NAME)
    effective = row['basicDataList']
    original = row['beforeCountPpDataList']
    if (row['plateLayerNumber'], row['boardType'], row['plateThickness'],
        row['cuprumThickness'], row['innerCopperThickness']) != (6, 3, 0.8, 1, 0.5):
        raise ValueError('Different layer, construction, thickness or copper class')
    if [r['material'] for r in effective] != ['Copper', 'Prepreg', 'Core', 'Prepreg',
                                               'Core', 'Prepreg', 'Copper']:
        raise ValueError('Unexpected core/prepreg construction')
    if [r['impedanceBasicDataAccessId'] for r in effective] != [
            r['impedanceBasicDataAccessId'] for r in original]:
        raise ValueError('Prepreg compensation records do not match materials')
    if {r['brandType'] for r in effective} != {'S1000-2M'}:
        raise ValueError('Laminate changed')
    counts = [(r['residualCopperRate'], r['residualCopperRateDown'])
              for r in effective if r['material'] == 'Core']
    if counts != [(50, 50), (50, 50)]:
        raise ValueError('Reference inner copper coverage changed')
    layers = []
    for r, raw in zip(effective, original):
        if r['material'] in ('Core', 'Copper'):
            layers.append({'type': 'copper', 'mm': r['topConductorThick']})
        if r['material'] in ('Core', 'Prepreg'):
            layers.append({'type': r['material'].lower(), 'mm': r['dielectricThick'],
                           'before_adjustment_mm': raw['dielectricThick'],
                           'material': r['materialName'] if r['material']=='Prepreg' else r['brandType'],
                           'dk': r['dielectricConstant']})
        if r['material'] == 'Core':
            layers.append({'type': 'copper', 'mm': r['botConductorThick']})
    struct = row['impedanceComponentStructResVO']
    lamination, = struct['massLaminationList']
    if (lamination['startPosition'], lamination['endPosition']) != (1, 6):
        raise ValueError('Unexpected lamination span')
    tolerance = re.search(r'(\d+\.\d+)\s*±\s*(\d+\.\d+)\s*mm', row['receptionDisplayName'], re.I)
    if not tolerance or float(tolerance[1]) != lamination['massLaminationThickness']:
        raise ValueError('Finished thickness and tolerance require review')
    return {'name': row['appointName'], 'catalog_id': row['impedanceDefaultTemplateAccessId'],
            'finished_mm': lamination['massLaminationThickness'],
            'finished_tolerance_mm': float(tolerance[2]),
            'via_spans': sorted([v['startPosition'], v['endPosition'], v['viaStages']]
                                for v in struct['viaHoleInfoList']), 'layers': layers}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--response', type=Path, help='Saved JSON response from the calculator')
    source.add_argument('--live', action='store_true', help='Read the public HDI calculator catalog')
    args = parser.parse_args()
    if args.live:
        req = Request(SOURCE, data=json.dumps(QUERY).encode(), headers={
            'Content-Type': 'application/json', 'langType': 'en', 'Referer': 'https://jlcpcb.com/pcb-impedance-calculator'})
        with urlopen(req, timeout=30) as data:
            response = json.load(data)
    else:
        response = json.loads(args.response.read_text(encoding='utf-8'))
    if project(response) != json.loads((HERE/'process.json').read_text(encoding='utf-8'))['catalog_stack']:
        raise SystemExit('Catalog differs from the project stack. Review the returned construction.')
    print(f'{NAME}: HDI catalog geometry and via spans match the selected process profile.')


if __name__ == '__main__':
    main()
