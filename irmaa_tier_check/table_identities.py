from __future__ import annotations

from .models import IrmaaTable


def validate_table(table: IrmaaTable) -> list[str]:
    errors = []
    for name, expected in (('single', 6), ('joint', 6), ('mfs_together', 3)):
        bands = getattr(table, name)
        if len(bands) != expected:
            errors.append(f'{name} band count must be {expected}')
        for i, band in enumerate(bands):
            if band.band != i + 1:
                errors.append(f'{name} band number at {i + 1}')
            if band.part_b_full_total != table.part_b_standard + band.part_b_adjustment:
                errors.append(f'{name} band {i + 1} full total')
            if band.part_b_immuno_total != table.part_b_immuno + band.part_b_adjustment:
                errors.append(f'{name} band {i + 1} immuno total')
            if i and (bands[i - 1].upper_limit != band.lower_limit or
                      bands[i - 1].upper_limit is None or
                      bands[i - 1].upper_inclusive == band.lower_inclusive):
                errors.append(f'{name} boundary at band {i + 1}')
        if bands and (bands[0].lower_limit is not None or bands[-1].upper_limit is not None):
            errors.append(f'{name} outer boundaries')
    if table.mfs_apart != table.single:
        errors.append('mfs_apart differs from single')
    if len(table.single) == 6 and len(table.joint) == 6:
        for i in range(4):
            s, j = table.single[i].upper_limit, table.joint[i].upper_limit
            if s is None or j != 2 * s:
                errors.append(f'joint band {i + 1} upper is not double single')
        for name, bands, limit in (('single', table.single, 500000), ('joint', table.joint, 750000)):
            if (bands[4].upper_limit != limit or bands[4].upper_inclusive or
                    bands[5].lower_limit != limit or not bands[5].lower_inclusive):
                errors.append(f'{name} top boundary')
    if len(table.single) == 6 and len(table.mfs_together) == 3:
        a, b, c = table.mfs_together
        s1, s5 = table.single[0].upper_limit, table.single[4].upper_limit
        if a.upper_limit != s1 or s1 != 112000:
            errors.append('mfs_together first upper boundary')
        if (s1 is None or s5 is None or b.upper_limit != s5 - s1 or
                b.upper_limit != 388000 or b.upper_inclusive or
                c.lower_limit != 388000 or not c.lower_inclusive):
            errors.append('mfs_together top boundary')
    return errors
