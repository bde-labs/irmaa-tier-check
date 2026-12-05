from __future__ import annotations

from decimal import Decimal as D
from .models import Band, IrmaaTable

# CMS fact sheet, November 17, 2026; Federal Register 2026-23601,
# 91 FR 74570, November 19, 2026; CMS Pub 100-01 Transmittal 14055,
# Attachment A, November 25, 2026.
AMOUNTS = tuple(tuple(D(x) for x in row) for row in (
    ('0.00', '209.40', '125.70', '0.00'),
    ('83.70', '293.10', '209.40', '15.40'),
    ('209.40', '418.80', '335.10', '39.70'),
    ('335.00', '544.40', '460.70', '64.00'),
    ('460.60', '670.00', '586.30', '88.30'),
    ('502.40', '711.80', '628.10', '96.40'),
))


def make_bands(limits: tuple[int, ...], indexes: tuple[int, ...]) -> tuple[Band, ...]:
    result = []
    for i, amount_index in enumerate(indexes):
        lower = limits[i - 1] if i else None
        upper = limits[i] if i < len(limits) else None
        if lower is None:
            label = f'at most ${upper:,}'
        elif upper is None:
            label = f'${lower:,} and over'
        elif i == len(indexes) - 2:
            label = f'above ${lower:,} and below ${upper:,}'
        else:
            label = f'above ${lower:,} up to ${upper:,}'
        result.append(Band(i + 1, lower, upper, i == len(indexes) - 1,
                           upper is not None and i != len(indexes) - 2,
                           label, *AMOUNTS[amount_index]))
    return tuple(result)


SINGLE = make_bands((112000, 141000, 177000, 212000, 500000), (0, 1, 2, 3, 4, 5))
JOINT = make_bands((224000, 282000, 354000, 424000, 750000), (0, 1, 2, 3, 4, 5))
MFS_TOGETHER = make_bands((112000, 388000), (0, 4, 5))
TABLE_2027 = IrmaaTable(2027, D('209.40'), D('125.70'), SINGLE, JOINT, MFS_TOGETHER, SINGLE)
