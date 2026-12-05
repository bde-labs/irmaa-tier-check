from __future__ import annotations

from typing import BinaryIO, Optional, TextIO, Union
from .loader import load_files, parse_csv_text
from .models import CheckReport, IrmaaTable, RawRow
from .rules_shape import check_row_shape
from .rules_tier import resolve_band, make_tier_finding
from .rules_claims import check_claimed_totals
from .table_2027 import TABLE_2027
from .table_identities import validate_table


class TableIdentityError(Exception):
    pass


def _validate(table: IrmaaTable) -> None:
    errors = validate_table(table)
    if errors:
        raise TableIdentityError('\n'.join(errors))


def _check(names: list[str], rows: list[RawRow], tax_year: Optional[str], table: IrmaaTable) -> CheckReport:
    findings = []
    for raw in rows:
        row, shape = check_row_shape(raw)
        findings.extend(shape)
        if row.core_valid:
            band = resolve_band(table, row.status, row.magi)
            findings.append(make_tier_finding(raw, row, band))
            findings.extend(check_claimed_totals(table, raw, row, band))
    counts = {severity: sum(f.severity == severity for f in findings) for severity in ('info', 'warning', 'error')}
    return CheckReport(table.year, tax_year, names, len(rows), findings, counts, int(counts['error'] > 0))


def check_csv_texts(texts: list[tuple[str, str]], tax_year: Optional[str] = None, table: IrmaaTable = TABLE_2027) -> CheckReport:
    _validate(table)
    rows = []
    for name, text in texts:
        rows.extend(parse_csv_text(text, name))
    return _check([name for name, _ in texts], rows, tax_year, table)


def check_files(paths: list[str], stdin_bytes: Union[bytes, BinaryIO, TextIO] = b'', tax_year: Optional[str] = None, table: IrmaaTable = TABLE_2027) -> CheckReport:
    _validate(table)
    names, rows = load_files(paths, stdin_bytes)
    return _check(names, rows, tax_year, table)
