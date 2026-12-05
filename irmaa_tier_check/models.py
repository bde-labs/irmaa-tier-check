from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class Band:
    band: int
    lower_limit: Optional[int]
    upper_limit: Optional[int]
    lower_inclusive: bool
    upper_inclusive: bool
    range_label: str
    part_b_adjustment: Decimal
    part_b_full_total: Decimal
    part_b_immuno_total: Decimal
    part_d_adjustment: Decimal


@dataclass(frozen=True)
class IrmaaTable:
    year: int
    part_b_standard: Decimal
    part_b_immuno: Decimal
    single: tuple[Band, ...]
    joint: tuple[Band, ...]
    mfs_together: tuple[Band, ...]
    mfs_apart: tuple[Band, ...]


@dataclass(frozen=True)
class RawRow:
    file: str
    row: int
    cells: dict[str, str]


@dataclass(frozen=True)
class Finding:
    file: str
    row: int
    check_id: str
    severity: str
    message: str


@dataclass(frozen=True)
class CheckReport:
    table_year: int
    tax_year: Optional[str]
    files: list[str]
    rows_checked: int
    findings: list[Finding]
    counts: dict[str, int]
    exit_code: int
