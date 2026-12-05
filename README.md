# irmaa-tier-check

Check CSV MAGI rows against the bundled 2027 IRMAA Part B and Part D tables.

[![Checks](https://github.com/bde-labs/irmaa-tier-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/irmaa-tier-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing. Pass a file on your machine.
uvx --from git+https://github.com/bde-labs/irmaa-tier-check irmaa-tier-check --tax-year 2025 path/to/rows.csv

# Or install as a CLI command, then pass a local file
pipx install git+https://github.com/bde-labs/irmaa-tier-check
irmaa-tier-check --tax-year 2025 path/to/rows.csv

# Or clone the repository and run the module
git clone https://github.com/bde-labs/irmaa-tier-check.git && cd irmaa-tier-check
python3 -B -m irmaa_tier_check --tax-year 2025 samples/clean_boundaries.csv
```

A clean run of `samples/clean_boundaries.csv` ends with:

```
samples/clean_boundaries.csv:2 tier info: single, band 1, at most $112,000 (full Part B total $209.40, Part D adjustment $0.00)
samples/clean_boundaries.csv:3 tier info: single, band 2, above $112,000 up to $141,000 (full Part B total $293.10, Part D adjustment $15.40)
samples/clean_boundaries.csv:4 tier info: single, band 2, above $112,000 up to $141,000 (full Part B total $293.10, Part D adjustment $15.40)
samples/clean_boundaries.csv:5 tier info: single, band 3, above $141,000 up to $177,000 (full Part B total $418.80, Part D adjustment $39.70)
samples/clean_boundaries.csv:6 tier info: single, band 5, above $212,000 and below $500,000 (full Part B total $670.00, Part D adjustment $88.30)
samples/clean_boundaries.csv:7 tier info: single, band 6, $500,000 and over (full Part B total $711.80, Part D adjustment $96.40)
samples/clean_boundaries.csv:8 tier info: joint, band 1, at most $224,000 (full Part B total $209.40, Part D adjustment $0.00)
samples/clean_boundaries.csv:9 tier info: joint, band 2, above $224,000 up to $282,000 (full Part B total $293.10, Part D adjustment $15.40)
samples/clean_boundaries.csv:10 tier info: joint, band 5, above $424,000 and below $750,000 (full Part B total $670.00, Part D adjustment $88.30)
samples/clean_boundaries.csv:11 tier info: joint, band 6, $750,000 and over (full Part B total $711.80, Part D adjustment $96.40)
samples/clean_boundaries.csv:12 tier info: mfs_together, band 2, above $112,000 and below $388,000 (full Part B total $670.00, Part D adjustment $88.30)
samples/clean_boundaries.csv:13 tier info: mfs_together, band 3, $388,000 and over (full Part B total $711.80, Part D adjustment $96.40)
samples/clean_boundaries.csv:14 tier info: mfs_apart, single band 5, above $212,000 and below $500,000 (full Part B total $670.00, Part D adjustment $88.30)
samples/clean_boundaries.csv:15 tier info: single, band 3, above $141,000 up to $177,000 (immuno Part B total $335.10, Part D adjustment $39.70)
summary: table_year=2027 tax_year=2025 files=1 rows=14 info=14 warning=0 error=0
```

This is an engineering demo on made-up numbers. It is not advice about coverage, enrollment, or taxes. No real person's income appears in any sample. This is not an official Medicare, CMS, or Social Security tool. The Social Security Administration (SSA) decides each person's actual premium.

The tool bundles only the 2027 table as published in November 2026: the CMS fact sheet of November 17, 2026; Federal Register 2026-23601, 91 FR 74570, November 19, 2026; and CMS Pub 100-01 Transmittal 14055 Attachment A, November 25, 2026. It will be wrong after the next notice. The look-back year was not confirmed in the documents read; `--tax-year` is only echoed in the summary. Life-changing-event reductions and enrollment status are not modeled.

Run `bash check` to test. Run `python3 -B -m irmaa_tier_check [--json] [--tax-year YYYY] FILE...` to check CSV files; use `-` for stdin. Required headers are `status,magi,coverage`; optional headers are `part_b_total,part_d_adjustment`. Status is `single`, `joint`, `mfs_together`, or `mfs_apart`; coverage is `full` or `immuno`. MAGI must be nonnegative whole dollars. Proper comma grouping produces a warning. Optional claims are compared with the table. Exit codes are 0 for no errors, 1 for findings with errors, 2 for input errors, and 3 for table identity errors.

The following relations are **info only**. They are not asserted in table identities or emitted as findings:

- The 2027 Part B adjustments reproduce from the aged actuarial rate $418.70: `(percent - 25%) * 2 * $418.70`, rounded to $0.10, gives 83.70, 209.40, 335.00, 460.60, 502.40.
- The 2027 Part D adjustments reproduce with a 25.5% divisor over the $41.33 base beneficiary premium: `(percent - 25.5%) / 25.5% * $41.33`, rounded to $0.10, gives 15.40, 39.70, 64.00, 88.30, 96.40. This is an empirical derivation; no primary document read states that formula.
- Neither relation holds for the 2025 or 2026 tables as printed. Of 2025–2027, only 2027 has immunosuppressive-only adjustments equal to full-coverage adjustments.

## Contributing

Bug reports and sanitized fixtures are welcome. Open an [issue](https://github.com/bde-labs/irmaa-tier-check/issues) or start a [discussion](https://github.com/bde-labs/irmaa-tier-check/discussions). Run `bash check` from the repository root to verify all tests offline.
