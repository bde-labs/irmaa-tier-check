from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, localcontext
import re
from typing import Optional
from .models import Finding, RawRow


@dataclass(frozen=True)
class ValidatedRow:
    status: str
    coverage: str
    magi: Optional[int]
    part_b_total: Optional[Decimal]
    part_d_adjustment: Optional[Decimal]
    core_valid: bool


def _whole_dollars(value: str) -> int:
    # Small chunks avoid Python's limit on converting long decimal strings.
    result = 0
    for start in range(0, len(value), 9):
        chunk = value[start:start + 9]
        result = result * (10 ** len(chunk)) + int(chunk)
    return result


def check_row_shape(row: RawRow) -> tuple[ValidatedRow, list[Finding]]:
    findings = []
    def add(severity: str, message: str) -> None:
        findings.append(Finding(row.file, row.row, 'shape', severity, message))
    status = row.cells['status'].strip(' \t')
    coverage = row.cells['coverage'].strip(' \t')
    valid = True
    if status not in ('single', 'joint', 'mfs_together', 'mfs_apart'):
        add('error', f'unknown status {status!r}; expected one of single, joint, mfs_together, mfs_apart')
        valid = False
    if coverage not in ('full', 'immuno'):
        add('error', f'unknown coverage {coverage!r}; expected one of full, immuno')
        valid = False
    magi_s = row.cells['magi'].strip(' \t')
    magi = None
    if re.fullmatch(r'[0-9]+', magi_s):
        magi = _whole_dollars(magi_s)
    elif re.fullmatch(r'[1-9][0-9]{0,2}(?:,[0-9]{3})+', magi_s):
        magi = _whole_dollars(magi_s.replace(',', ''))
        add('warning', f'magi {magi_s!r} contains commas')
    else:
        add('error', f'invalid whole-dollar magi {magi_s!r}')
        valid = False
    claims = []
    for key in ('part_b_total', 'part_d_adjustment'):
        value = row.cells.get(key, '').strip(' \t')
        amount = None
        if value:
            if re.fullmatch(r'[0-9]+(?:\.[0-9]{1,2})?', value):
                with localcontext() as context:
                    context.prec = max(context.prec, len(value) + 2)
                    amount = Decimal(value).quantize(Decimal('0.01'))
            else:
                add('error', f'invalid {key} {value!r}')
        claims.append(amount)
    return ValidatedRow(status, coverage, magi, claims[0], claims[1], valid), findings
