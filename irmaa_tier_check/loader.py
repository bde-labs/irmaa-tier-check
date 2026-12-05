from __future__ import annotations

import csv
import io
import re
import sys
from typing import BinaryIO, Iterable, TextIO, Union
from .models import RawRow


class InputError(Exception):
    pass


NUMERIC = r'[+-]?(?:[0-9]+|[1-9][0-9]{0,2}(?:,[0-9]{3})+)(?:\.[0-9]+)?'


def parse_csv_text(text: str, name: str) -> list[RawRow]:
    csv.field_size_limit(sys.maxsize)
    reader = csv.reader(io.StringIO(text.removeprefix('\ufeff') if hasattr(text, 'removeprefix') else (text[1:] if text.startswith('\ufeff') else text), newline=''), strict=True)
    try:
        header = next(reader, None)
        if not header:
            raise InputError(f'{name}: missing header')
        allowed = {'status', 'magi', 'coverage', 'part_b_total', 'part_d_adjustment'}
        if len(set(header)) != len(header) or set(header) - allowed or not {'status', 'magi', 'coverage'} <= set(header):
            raise InputError(f'{name}: invalid header')
        rows = []
        for number, cells in enumerate(reader, 2):
            if len(cells) != len(header):
                raise InputError(f'{name}:{number}: incorrect column count')
            values = dict(zip(header, cells))
            raw = values['magi']
            if not re.fullmatch(NUMERIC, raw.strip(' \t')):
                raise InputError(f'{name}:{number}: non-numeric magi: {raw}')
            rows.append(RawRow(name, number, values))
        return rows
    except csv.Error as exc:
        raise InputError(f'{name}: invalid CSV: {exc}') from exc


def load_files(paths: Iterable[str], stdin_bytes: Union[bytes, BinaryIO, TextIO]) -> tuple[list[str], list[RawRow]]:
    names, rows = [], []
    for path in paths:
        name = '<stdin>' if path == '-' else path
        try:
            if path == '-':
                data = stdin_bytes if isinstance(stdin_bytes, bytes) else stdin_bytes.read()
                if isinstance(data, str):
                    data = data.encode('utf-8')
            else:
                with open(path, 'rb') as stream:
                    data = stream.read()
            text = data.decode('utf-8')
        except (OSError, UnicodeError) as exc:
            raise InputError(f'{name}: {exc}') from exc
        names.append(name)
        rows.extend(parse_csv_text(text, name))
    return names, rows
