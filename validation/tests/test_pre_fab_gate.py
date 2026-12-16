"""Isolated fail-closed regression fixtures; independent of actual PCB readiness."""
import importlib.util
import json
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pre_fab_gate', ROOT / 'scripts/pre_fab_gate.py')
pre_fab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pre_fab)

class PreFabTests(unittest.TestCase):
    def test_indented_board_and_nested_nets(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'board.kicad_pcb'
            p.write_text('''(kicad_pcb
              (net 0 "") (net 1 "VCC")
              (footprint "X" (property "Reference" "U1") (pad "1" (net 1 "VCC")))
              (footprint "H" (property "Reference" "H1"))
              (segment (net 1)) (via (net 1)) (zone (net 1)))''')
            result = pre_fab.inspect_board(p)
            self.assertEqual([result[x] for x in ('footprints','signal_footprints','tracks','vias','zones','nets')], [2,1,1,1,1,1])
    def test_missing_input_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            result = pre_fab.audit(root=Path(td), run_native=False)
            self.assertFalse(result['safe_to_export_fab_files'])
            self.assertFalse(result['checks']['board']['exists'])
    def test_outline_is_not_routed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p = root / pre_fab.MECHANICAL_BOARD.relative_to(ROOT)
            p.parent.mkdir(parents=True)
            p.write_text('(kicad_pcb (footprint "H" (property "Reference" "H1")))')
            result = pre_fab.audit(root=root, run_native=False)
            self.assertFalse(result['safe_to_export_fab_files'])
            self.assertTrue(any('routed' in x for x in result['blockers']))
    def test_manifest_binds_child_and_bom(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ('integrated/root.kicad_sch','integrated/child.kicad_sch','manufacturing/handoff/approved-bom.csv'):
                p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('initial')
            initial = pre_fab.manifest_hash(pre_fab.manifest(root))
            (root/'integrated/child.kicad_sch').write_text('changed')
            child = pre_fab.manifest_hash(pre_fab.manifest(root))
            self.assertNotEqual(initial, child)
            (root/'manufacturing/handoff/approved-bom.csv').write_text('changed')
            self.assertNotEqual(child, pre_fab.manifest_hash(pre_fab.manifest(root)))
    def test_actual_consolidated_sheets_are_required_and_linked(self):
        result = pre_fab.audit(run_native=False)
        self.assertEqual(result['checks']['required_sheets']['missing'], [])
        self.assertFalse(result['safe_to_export_fab_files'])

    def test_missing_power_sheet_blocks_even_if_root_links_it(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            schematic = root / pre_fab.DEFAULT_SCHEMATIC.relative_to(ROOT)
            schematic.parent.mkdir(parents=True, exist_ok=True)
            links = []
            for relative in pre_fab.EXTRA_SCHEMATICS:
                child = root / relative
                child.parent.mkdir(parents=True, exist_ok=True)
                child.write_text('(kicad_sch)')
                link = child.relative_to(schematic.parent).as_posix()
                links.append(f'(sheet (property "Sheetfile" "{link}"))')
            schematic.write_text('(kicad_sch ' + ' '.join(links) + ')')
            before = pre_fab.audit(root=root, run_native=False)
            self.assertEqual(before['checks']['required_sheets']['missing'], [])
            missing = 'hardware/rev-b0/sheets/17-ai-aon-supply.kicad_sch'
            (root / missing).unlink()
            after = pre_fab.audit(root=root, run_native=False)
            self.assertIn(missing, after['checks']['required_sheets']['missing'])
            self.assertFalse(after['safe_to_export_fab_files'])

    def test_duplicate_references_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/'bad.kicad_pcb'
            p.write_text('(kicad_pcb (footprint "A" (property "Reference" "U1")) (footprint "B" (property "Reference" "U1")))')
            with self.assertRaises(ValueError): pre_fab.inspect_board(p)

    def test_bad_inventory_and_duplicate_approved_rows(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p = root / pre_fab.INVENTORY.relative_to(ROOT)
            p.parent.mkdir(parents=True)
            header = 'reference,footprint,fitted_per_board,footprint_check,on_board,dnp\n'
            for rows in ('R1,X,1,X,1,0\nR1,X,0,X,1,1\n', ' ,X,1,X,1,0\n',
                         'R2,X,,X,1,0\n', 'R2,X,1\n', 'R1,X,1,X,1,1\n', 'R1,X,1,X,0,0\n'):
                p.write_text(header + rows)
                with self.assertRaises(ValueError):
                    pre_fab.read_inventory(p)
            p.write_text(header + 'R1,X,1,X,1,0\n')
            approved = root / 'manufacturing/handoff/approved-bom.csv'
            approved.parent.mkdir(parents=True)
            for rows in ('R1,MPN,V\nR1,MPN,V\n', 'R1, ,V\n'):
                approved.write_text('reference,manufacturer_part_number,manufacturer\n' + rows)
                result = pre_fab.audit(root=root, run_native=False)
                self.assertTrue(any('Approved BOM' in x for x in result['blockers']))

    def test_bad_inventory_header_and_separate_dnp_counts(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p = root / pre_fab.INVENTORY.relative_to(ROOT)
            p.parent.mkdir(parents=True)
            p.write_text('on_board\n1\n')
            result = pre_fab.audit(root=root, run_native=False)
            self.assertTrue(any('inventory unavailable' in s for s in result['blockers']))
            p.write_text('reference,footprint,fitted_per_board,footprint_check,on_board,dnp\n'
                         'R1,X,1,X,1,0\nR2,X,0,X,1,1\n')
            board = pre_fab.audit(root=root, run_native=False)['checks']['board']
            self.assertEqual(board['missing_fitted_reference_count'], 1)
            self.assertEqual(board['missing_on_board_reference_count'], 2)

    def test_non_object_manifest_and_review_cannot_crash_audit(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ('firmware/build/build-manifest.json',
                         'manufacturing/handoff/independent_pre_fab_review.json'):
                p = root / name
                p.parent.mkdir(parents=True)
                p.write_text('[]')
            blocks = pre_fab.audit(root=root, run_native=False)['blockers']
            self.assertTrue(any('build-manifest' in x for x in blocks))
            self.assertTrue(any('independent review' in x for x in blocks))

    def test_references_belong_to_exactly_one_footprint(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'invalid.kicad_pcb'
            p.write_text('(kicad_pcb (footprint "A" (property "Reference" "R1") '
                         '(property "Reference" "R2")) (footprint "B"))')
            with self.assertRaises(ValueError):
                pre_fab.inspect_board(p)


class NativeReportTests(unittest.TestCase):
    def fixture(self, kind='erc'):
        doc = {'$schema': f'https://schemas.kicad.org/{kind}.v1.json',
               'source': 'design.kicad_sch' if kind == 'erc' else 'design.kicad_pcb',
               'kicad_version': '10.0.8', 'included_severities': ['error', 'warning', 'exclusion'],
               'ignored_checks': []}
        if kind == 'erc':
            doc['sheets'] = [{'path': '/', 'violations': []}]
        else:
            doc.update(violations=[], unconnected_items=[], schematic_parity=[])
        return doc

    def run_check(self, doc, *, kind='erc', exit_code=0, raw=None,
                  stdout='', stderr='', parity=True):
        with tempfile.TemporaryDirectory(dir=ROOT / 'validation') as td:
            report = Path(td) / 'native.json'
            def native(*args, **kwargs):
                report.write_text(raw if raw is not None else json.dumps(doc), encoding='utf-8')
                return SimpleNamespace(returncode=exit_code, stdout=stdout, stderr=stderr)
            suffix = 'sch' if kind == 'erc' else 'pcb'
            command = ['kicad-cli', suffix, kind, '--exit-code-violations',
                       '--format', 'json', '-o', str(report), f'design.kicad_{suffix}']
            if kind == 'drc' and parity:
                command.insert(3, '--schematic-parity')
            with patch.object(pre_fab.subprocess, 'run', side_effect=native):
                return pre_fab._cli_check(command, report)

    def test_empty_parity_with_skipped_check_never_passes(self):
        for kwargs in ({'stderr': 'Failed to fetch schematic netlist for parity tests.'},
                       {'stdout': 'Schematic parity tests require a fully annotated schematic.'
                                  + ' ' * 1500}, {'parity': False}):
            with self.subTest(kwargs=kwargs):
                result = self.run_check(self.fixture('drc'), kind='drc', **kwargs)
                self.assertEqual(result['parity_status'], 'unavailable')
                self.assertFalse(result['passed'])

    def test_reporting_version_must_match_the_pin(self):
        doc = self.fixture()
        doc['kicad_version'] = '10.0.7'
        self.assertFalse(self.run_check(doc)['passed'])

    def test_clean_native_erc_and_drc_can_pass(self):
        for kind in ('erc', 'drc'):
            with self.subTest(kind=kind):
                result = self.run_check(self.fixture(kind), kind=kind)
                self.assertTrue(result['passed'])
                self.assertRegex(result['report_sha256'], r'^[0-9a-f]{64}$')

    def test_invalid_json_and_empty_object_never_pass_exit_zero(self):
        for raw in ('nonempty diagnostic output', '{}', '[]'):
            with self.subTest(raw=raw):
                self.assertFalse(self.run_check(None, raw=raw)['passed'])

    def test_stale_report_is_removed_and_cannot_replace_missing_output(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'validation') as td:
            report = Path(td) / 'native.json'
            report.write_text(json.dumps(self.fixture()), encoding='utf-8')
            process = SimpleNamespace(returncode=0, stdout='', stderr='')
            with patch.object(pre_fab.subprocess, 'run', return_value=process):
                result = pre_fab._cli_check(['kicad-cli', 'sch', 'erc', 'design.kicad_sch'], report)
            self.assertFalse(result['passed'])
            self.assertFalse(report.exists())

    def test_report_errors_block_even_with_exit_zero(self):
        doc = self.fixture()
        doc['sheets'][0]['violations'] = [{'severity': 'error', 'type': 'undriven_power'}]
        result = self.run_check(doc)
        self.assertFalse(result['passed'])
        self.assertEqual(result['summary']['errors'], 1)

    def test_native_failure_cannot_be_overridden_by_clean_report(self):
        self.assertFalse(self.run_check(self.fixture(), exit_code=5)['passed'])

    def test_omitted_error_severity_and_unknown_schema_block(self):
        doc = self.fixture()
        doc['included_severities'] = ['warning']
        self.assertFalse(self.run_check(doc)['passed'])
        doc = self.fixture()
        doc['$schema'] = 'https://schemas.kicad.org/erc.v2.json'
        self.assertFalse(self.run_check(doc)['passed'])

    def test_wrong_source_and_missing_sections_block(self):
        doc = self.fixture()
        doc['source'] = 'other.kicad_sch'
        self.assertFalse(self.run_check(doc)['passed'])
        doc = self.fixture('drc')
        del doc['unconnected_items']
        self.assertFalse(self.run_check(doc, kind='drc')['passed'])
        doc = self.fixture()
        doc['sheets'] = []
        self.assertFalse(self.run_check(doc)['passed'])

    def test_unconnected_parity_and_excluded_items_block(self):
        for section in ('unconnected_items', 'schematic_parity', 'violations'):
            with self.subTest(section=section):
                doc = self.fixture('drc')
                doc[section] = [{'severity': 'warning', 'excluded': section == 'violations'}]
                self.assertFalse(self.run_check(doc, kind='drc')['passed'])

    def test_disabled_checks_block_even_when_native_reports_no_violations(self):
        for kind in ('erc', 'drc'):
            with self.subTest(kind=kind):
                doc = self.fixture(kind)
                doc['ignored_checks'] = [{'key': 'clearance', 'description': 'Ignored critical check'}]
                result = self.run_check(doc, kind=kind)
                self.assertFalse(result['passed'])
                self.assertEqual(result['summary']['ignored_checks'], 1)
                self.assertEqual(result['summary']['ignored_check_keys'], ['clearance'])

    def test_missing_or_malformed_ignored_checks_metadata_blocks(self):
        for ignored in (None, {}, ['clearance'], [{'key': '', 'description': 'Ignored'}]):
            with self.subTest(ignored=ignored):
                doc = self.fixture()
                doc['ignored_checks'] = ignored
                self.assertFalse(self.run_check(doc)['passed'])

    def test_hidden_error_warning_or_exclusion_coverage_blocks(self):
        for hidden in ('error', 'warning', 'exclusion'):
            with self.subTest(hidden=hidden):
                doc = self.fixture()
                doc['included_severities'].remove(hidden)
                self.assertFalse(self.run_check(doc)['passed'])

    def test_malformed_severity_coverage_and_excluded_flag_block(self):
        doc = self.fixture()
        doc['included_severities'] = ['error', 'warning', {'exclusion': True}]
        self.assertFalse(self.run_check(doc)['passed'])
        doc = self.fixture()
        doc['sheets'][0]['violations'] = [{'severity': 'warning', 'excluded': 'true'}]
        self.assertFalse(self.run_check(doc)['passed'])

    def test_unknown_violation_severity_blocks(self):
        doc = self.fixture()
        doc['sheets'][0]['violations'] = [{'severity': 'ignore'}]
        self.assertFalse(self.run_check(doc)['passed'])

    def test_warnings_remain_visible_for_independent_review(self):
        doc = self.fixture()
        doc['sheets'][0]['violations'] = [{'severity': 'warning'}]
        result = self.run_check(doc)
        self.assertTrue(result['passed'])
        self.assertEqual(result['summary']['warnings'], 1)

if __name__ == '__main__': unittest.main()
