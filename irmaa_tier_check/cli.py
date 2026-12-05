from __future__ import annotations

import argparse
from contextlib import redirect_stderr
from dataclasses import asdict
import json
import re
import sys
from typing import Optional, TextIO
from .checker import TableIdentityError, check_files
from .loader import InputError
from .models import CheckReport, IrmaaTable
from .table_2027 import TABLE_2027
from .table_identities import validate_table


def format_text(report: CheckReport) -> str:
    lines = [f'{f.file}:{f.row} {f.check_id} {f.severity}: {f.message}' for f in report.findings]
    c = report.counts
    lines.append(f'summary: table_year={report.table_year} tax_year={report.tax_year or "unspecified"} files={len(report.files)} rows={report.rows_checked} info={c["info"]} warning={c["warning"]} error={c["error"]}')
    return '\n'.join(lines) + '\n'


def format_json(report: CheckReport) -> str:
    data = asdict(report)
    data['table_identities_ok'] = True
    return json.dumps(data, indent=2) + '\n'


def main(argv: Optional[list[str]] = None, stdin: Optional[TextIO] = None, stdout: Optional[TextIO] = None, stderr: Optional[TextIO] = None, table: IrmaaTable = TABLE_2027) -> int:
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    stderr = stderr if stderr is not None else sys.stderr
    parser = argparse.ArgumentParser(prog='irmaa_tier_check')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--tax-year')
    parser.add_argument('files', nargs='+')
    try:
        with redirect_stderr(stderr):
            args = parser.parse_args(argv)
            if args.tax_year is not None and not re.fullmatch(r'[0-9]{4}', args.tax_year):
                parser.error('invalid --tax-year')
            if args.files.count('-') > 1:
                parser.error('stdin may be specified only once')
    except SystemExit as exc:
        return int(exc.code)
    errors = validate_table(table)
    if errors:
        for error in errors:
            print(f'table-identities error: {error}', file=stderr)
        return 3
    try:
        source = getattr(stdin, 'buffer', stdin)
        report = check_files(args.files, source, args.tax_year, table)
    except (InputError, TableIdentityError, UnicodeError) as exc:
        print(str(exc), file=stderr)
        return 2
    stdout.write(format_json(report) if args.json else format_text(report))
    return report.exit_code

def main_cli():
    import sys
    return main(sys.argv[1:])
