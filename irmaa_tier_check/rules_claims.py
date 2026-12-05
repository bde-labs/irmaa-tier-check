from __future__ import annotations

from .models import Band, Finding, IrmaaTable, RawRow
from .rules_shape import ValidatedRow
from .rules_tier import band_ref, bands_for_status, expected_part_b_total


def check_claimed_totals(table: IrmaaTable, raw: RawRow, row: ValidatedRow, band: Band) -> list[Finding]:
    findings = []
    for key, claimed in (('part_b_total', row.part_b_total), ('part_d_adjustment', row.part_d_adjustment)):
        if claimed is None:
            continue
        def value(candidate: Band):
            return expected_part_b_total(candidate, row.coverage) if key == 'part_b_total' else candidate.part_d_adjustment
        expected = value(band)
        if claimed != expected:
            message = f'{key} ${claimed:.2f} differs from expected ${expected:.2f} for {band_ref(row.status, band)}'
            if key == 'part_b_total':
                message += f' ({row.coverage})'
            for other in bands_for_status(table, row.status):
                if other.band != band.band and value(other) == claimed:
                    message += f'; possible cause: band {other.band}'
                    break
            findings.append(Finding(raw.file, raw.row, 'claimed-total', 'error', message))
    return findings
