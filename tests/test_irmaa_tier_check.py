from __future__ import annotations

import csv
from dataclasses import replace
from decimal import Decimal
import io
import json
import subprocess
import sys
import unittest

from irmaa_tier_check.checker import check_csv_texts
from irmaa_tier_check.cli import main
from irmaa_tier_check.table_2027 import TABLE_2027
from irmaa_tier_check.table_identities import validate_table
from irmaa_tier_check.rules_tier import resolve_band, expected_part_b_total


class CheckerTests(unittest.TestCase):
    def cli(self, args, data='', table=TABLE_2027):
        out, err = io.StringIO(), io.StringIO()
        code = main(args, io.StringIO(data), out, err, table)
        return code, out.getvalue(), err.getvalue()

    def rows(self, rows, header=('status', 'magi', 'coverage', 'part_b_total', 'part_d_adjustment')):
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)
        return self.cli(['--json', '-'], stream.getvalue())

    def report(self, rows):
        code, out, err = self.rows(rows)
        self.assertFalse(err)
        return code, json.loads(out)

    def mutation(self, name, index, **changes):
        bands = list(getattr(TABLE_2027, name))
        bands[index] = replace(bands[index], **changes)
        return replace(TABLE_2027, **{name: tuple(bands)})

    def assert_bad_table(self, table):
        code, out, err = self.cli(['missing.csv'], table=table)
        self.assertEqual(code, 3)
        self.assertEqual(out, '')
        self.assertIn('table-identities error:', err)

    def test_bundled_table_identities_pass(self):
        self.assertEqual(validate_table(TABLE_2027), [])

    def test_table_identities_full_total_mismatch_exit_3(self):
        self.assert_bad_table(self.mutation('single', 0, part_b_full_total=Decimal('0')))

    def test_table_identities_immuno_total_mismatch_exit_3(self):
        self.assert_bad_table(self.mutation('single', 0, part_b_immuno_total=Decimal('0')))

    def test_table_identities_joint_double_single_mismatch_exit_3(self):
        self.assert_bad_table(self.mutation('joint', 0, upper_limit=224001))

    def test_table_identities_mfs_together_upper_mismatch_exit_3(self):
        self.assert_bad_table(self.mutation('mfs_together', 1, upper_limit=388001))

    def test_table_identities_mfs_apart_mismatch_exit_3(self):
        self.assert_bad_table(self.mutation('mfs_apart', 0, band=2))

    def test_all_14_required_boundary_cases(self):
        cases = [('single',112000,1,'209.40','0.00','at most $112,000'), ('single',112001,2,'293.10','15.40','above $112,000 up to $141,000'), ('single',141000,2,'293.10','15.40','above $112,000 up to $141,000'), ('single',141001,3,'418.80','39.70','above $141,000 up to $177,000'), ('single',499999,5,'670.00','88.30','above $212,000 and below $500,000'), ('single',500000,6,'711.80','96.40','$500,000 and over'), ('joint',224000,1,'209.40','0.00','at most $224,000'), ('joint',224001,2,'293.10','15.40','above $224,000 up to $282,000'), ('joint',749999,5,'670.00','88.30','above $424,000 and below $750,000'), ('joint',750000,6,'711.80','96.40','$750,000 and over'), ('mfs_together',387999,2,'670.00','88.30','above $112,000 and below $388,000'), ('mfs_together',388000,3,'711.80','96.40','$388,000 and over'), ('mfs_apart',388000,5,'670.00','88.30','above $212,000 and below $500,000'), ('single',150000,3,'335.10','39.70','above $141,000 up to $177,000')]
        for i, (status, magi, number, b, d, label) in enumerate(cases):
            band = resolve_band(TABLE_2027, status, magi)
            self.assertEqual((band.band, str(expected_part_b_total(band, 'immuno' if i == 13 else 'full')), str(band.part_d_adjustment), band.range_label), (number,b,d,label))

    def test_additional_mid_boundaries_and_zero_magi(self):
        for status, values in [('single', [(0,1),(177000,3),(177001,4),(212000,4),(212001,5)]), ('joint', [(282000,2),(282001,3),(354000,3),(354001,4),(424000,4),(424001,5)]), ('mfs_together', [(112000,1),(112001,2)])]:
            for magi, expected in values:
                self.assertEqual(resolve_band(TABLE_2027, status, magi).band, expected)

    def test_shape_unknown_status_and_coverage(self):
        for status, coverage in [('married','full'),('SINGLE','full'),('','full'),('single','part_b'),('single','FULL'),('single','')]:
            code, report = self.report([(status,'150000',coverage,'418.80','39.70')])
            self.assertEqual(code, 1)
            self.assertEqual([f['check_id'] for f in report['findings']], ['shape'])

    def test_shape_comma_magi_warning_continues_and_exits_0(self):
        code, report = self.report([('single','112,000','full','209.40','0'),('single','1,000,000','full','711.80','96.40')])
        self.assertEqual(code, 0)
        self.assertEqual(report['counts'], {'info':2,'warning':2,'error':0})
        for value in ['9' * 5000, '9,' + '999,' * 1666 + '999']:
            code, report = self.report([('single', value, 'full', '711.80', '96.40')])
            self.assertEqual(code, 0)
            self.assertIn('band 6', report['findings'][-1]['message'])

    def test_shape_negative_plus_and_decimal_magi_errors(self):
        for value in ['-1','-0','-112,000','+112000','112000.00','112000.50','112,000.50']:
            code, report = self.report([('single',value,'full','','')])
            self.assertEqual(code, 1)
            self.assertEqual([f['check_id'] for f in report['findings']], ['shape'])

    def test_shape_invalid_claim_amounts_and_partial_continuation(self):
        for value in ['-209.40','209.400','$209.40','1,209.40','abc','.50','209.']:
            for claims in [(value,'15.40'),('293.10',value)]:
                code, report = self.report([('single','112001','full',*claims)])
                self.assertEqual(code, 1)
                self.assertEqual([f['check_id'] for f in report['findings']], ['shape','tier'])
        _, report = self.report([('single','112001','full','abc','0')])
        self.assertEqual([f['check_id'] for f in report['findings']], ['shape','tier','claimed-total'])
        value = '1234567890123456789012345678'
        code, report = self.report([('single', '112001', 'full', value, value)])
        self.assertEqual(code, 1)
        self.assertEqual([f['check_id'] for f in report['findings']], ['tier', 'claimed-total', 'claimed-total'])
        self.assertIn('$' + value + '.00', report['findings'][1]['message'])

    def test_blank_claim_cells_and_missing_claim_columns(self):
        code, report = self.report([('single','112000','full','','')])
        self.assertEqual((code, report['counts']['info'], report['counts']['error']), (0,1,0))
        code, out, _ = self.rows([('single','112000','full')], ('status','magi','coverage'))
        self.assertEqual((code, json.loads(out)['counts']['error']), (0,0))

    def test_claimed_part_b_mismatch_with_and_without_possible_cause(self):
        for status, magi, claim, cause in [('single','141000','418.80','band 3'),('single','141001','293.10','band 2'),('mfs_together','388000','670.00','band 2'),('mfs_together','388000','293.10',None),('single','150000','999.99',None)]:
            _, report = self.report([(status,magi,'full',claim,'')])
            message = report['findings'][-1]['message']
            self.assertEqual('possible cause:' in message, cause is not None)
            if cause: self.assertIn(cause, message)

    def test_claimed_immuno_and_part_d_mismatches(self):
        for claim, cause in [('209.40',True),('418.80',False)]:
            _, report = self.report([('single','150000','immuno',claim,'15.40')])
            self.assertEqual('possible cause: band 2' in report['findings'][1]['message'], cause)
            self.assertIn('possible cause: band 2', report['findings'][2]['message'])
        _, report = self.report([('single','112001','full','293.1','999')])
        self.assertEqual(len(report['findings']), 2)
        self.assertNotIn('possible cause:', report['findings'][-1]['message'])

    def test_cli_missing_file_and_unknown_option_exit_2(self):
        for args in [[],['--bogus'],['--tax-year'],['--tax-year','25','-'],['--tax-year','abcd','-'],['--tax-year','2025\n','-']]:
            code, out, err = self.cli(args)
            self.assertEqual(code, 2)
            self.assertTrue(err)
            self.assertFalse(out)

    def test_cli_unreadable_file_and_duplicate_stdin_exit_2(self):
        for args in [['missing-file.csv'],['samples'],['-','-']]:
            code, out, err = self.cli(args)
            self.assertEqual(code, 2)
            self.assertTrue(err)
            self.assertFalse(out)
        class UnreadableStdin(io.StringIO):
            def read(self, *args):
                raise AssertionError('stdin read before earlier file')
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(main(['missing-file.csv', '-'], UnreadableStdin(), out, err), 2)
        self.assertFalse(out.getvalue())
        self.assertIn('missing-file.csv', err.getvalue())

    def test_csv_structural_errors_and_header_only_csv(self):
        for text in ['', 'status,magi\n', 'magi,coverage\n', 'status,coverage\n', 'status,status,magi,coverage\n', 'status,magi,coverage,extra\n', 'status,magi,coverage\nsingle,1\n', 'status,magi,coverage\nsingle,1,full\n\n']:
            code, out, err = self.cli(['-'], text)
            self.assertEqual(code, 2, text)
            self.assertTrue(err)
            self.assertFalse(out)
        for text in ['\ufeffstatus,magi,coverage\nsingle,1,full\n', 'status,magi,coverage\n']:
            code, out, err = self.cli(['-'], text)
            self.assertEqual(code, 0)
            self.assertFalse(err)
        self.assertIn('rows=0', out)

    def test_non_numeric_magi_exit_2_fail_closed(self):
        for value in ['', 'abc','$112,000','11,2000','0,000','1e5','NaN','112_000','١٠٠','112000\n']:
            code, out, err = self.rows([('single','1','full','',''),('single',value,'full','','')])
            self.assertEqual(code, 2, value)
            self.assertFalse(out)
            self.assertIn('non-numeric magi', err)

    def test_cli_subprocess_samples_text_json_and_tax_year(self):
        def run(*args, data=None):
            return subprocess.run([sys.executable, '-B', '-m', 'irmaa_tier_check', *args], input=data, text=True, capture_output=True)
        tiers = [
            'single, band 1, at most $112,000 (full Part B total $209.40, Part D adjustment $0.00)',
            'single, band 2, above $112,000 up to $141,000 (full Part B total $293.10, Part D adjustment $15.40)',
            'single, band 2, above $112,000 up to $141,000 (full Part B total $293.10, Part D adjustment $15.40)',
            'single, band 3, above $141,000 up to $177,000 (full Part B total $418.80, Part D adjustment $39.70)',
            'single, band 5, above $212,000 and below $500,000 (full Part B total $670.00, Part D adjustment $88.30)',
            'single, band 6, $500,000 and over (full Part B total $711.80, Part D adjustment $96.40)',
            'joint, band 1, at most $224,000 (full Part B total $209.40, Part D adjustment $0.00)',
            'joint, band 2, above $224,000 up to $282,000 (full Part B total $293.10, Part D adjustment $15.40)',
            'joint, band 5, above $424,000 and below $750,000 (full Part B total $670.00, Part D adjustment $88.30)',
            'joint, band 6, $750,000 and over (full Part B total $711.80, Part D adjustment $96.40)',
            'mfs_together, band 2, above $112,000 and below $388,000 (full Part B total $670.00, Part D adjustment $88.30)',
            'mfs_together, band 3, $388,000 and over (full Part B total $711.80, Part D adjustment $96.40)',
            'mfs_apart, single band 5, above $212,000 and below $500,000 (full Part B total $670.00, Part D adjustment $88.30)',
            'single, band 3, above $141,000 up to $177,000 (immuno Part B total $335.10, Part D adjustment $39.70)',
        ]
        for path, code, rows in [('samples/clean_boundaries.csv',0,14),('samples/clean_no_claim_cols.csv',0,5),('samples/mixed_cases.csv',1,17)]:
            result = run(path)
            self.assertEqual(result.returncode, code)
            selected = tiers if rows != 5 else [tiers[i] for i in (0, 3, 11, 12, 13)]
            lines = [f'{path}:{i + 2} tier info: {message}' for i, message in enumerate(selected)]
            if rows == 17:
                lines.extend([f'{path}:16 tier info: {tiers[3]}', f'{path}:17 tier info: {tiers[3]}', f'{path}:17 claimed-total error: part_b_total $293.10 differs from expected $418.80 for single band 3 (full); possible cause: band 2', f"{path}:18 shape error: unknown status 'married'; expected one of single, joint, mfs_together, mfs_apart"])
            lines.append(f'summary: table_year=2027 tax_year=unspecified files=1 rows={rows} info={16 if rows == 17 else rows} warning=0 error={2 if rows == 17 else 0}')
            self.assertEqual(result.stdout, '\n'.join(lines) + '\n')
        result = run('--tax-year','2025','samples/clean_boundaries.csv')
        expected = [f'samples/clean_boundaries.csv:{i + 2} tier info: {message}' for i, message in enumerate(tiers)]
        expected.append('summary: table_year=2027 tax_year=2025 files=1 rows=14 info=14 warning=0 error=0')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '\n'.join(expected) + '\n')
        result = run('--json','samples/clean_no_claim_cols.csv')
        data = json.loads(result.stdout)
        self.assertEqual(set(data), {'table_year','tax_year','table_identities_ok','files','rows_checked','findings','counts','exit_code'})
        self.assertEqual(data['rows_checked'], 5)
        result = run('samples/clean_no_claim_cols.csv','-','--tax-year','2025', data='status,magi,coverage\nsingle,1,full\n')
        self.assertEqual(result.returncode, 0)
        self.assertIn('<stdin>:2 tier info:', result.stdout)
        self.assertIn('files=2 rows=6', result.stdout)
        report = check_csv_texts([('inline', 'status,magi,coverage\nsingle,1,full\n')])
        self.assertEqual(report.rows_checked, 1)


if __name__ == '__main__':
    unittest.main()
