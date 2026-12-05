from __future__ import annotations

from decimal import Decimal
from .models import Band, Finding, IrmaaTable, RawRow
from .rules_shape import ValidatedRow


def bands_for_status(table: IrmaaTable, status: str) -> tuple[Band, ...]:
    return getattr(table, status)


def band_matches(band: Band, magi: int) -> bool:
    return ((band.lower_limit is None or magi > band.lower_limit or (band.lower_inclusive and magi == band.lower_limit)) and
            (band.upper_limit is None or magi < band.upper_limit or (band.upper_inclusive and magi == band.upper_limit)))


def resolve_band(table: IrmaaTable, status: str, magi: int) -> Band:
    return next(b for b in bands_for_status(table, status) if band_matches(b, magi))


def expected_part_b_total(band: Band, coverage: str) -> Decimal:
    return band.part_b_full_total if coverage == 'full' else band.part_b_immuno_total


def band_ref(status: str, band: Band) -> str:
    return f'{"single" if status == "mfs_apart" else status} band {band.band}'


def make_tier_finding(raw: RawRow, row: ValidatedRow, band: Band) -> Finding:
    prefix = f'mfs_apart, single band {band.band}' if row.status == 'mfs_apart' else f'{row.status}, band {band.band}'
    message = f'{prefix}, {band.range_label} ({row.coverage} Part B total ${expected_part_b_total(band, row.coverage):.2f}, Part D adjustment ${band.part_d_adjustment:.2f})'
    return Finding(raw.file, raw.row, 'tier', 'info', message)
