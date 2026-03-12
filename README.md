# duplicate-reports

Small Python CLI for scanning a directory tree and reporting duplicate files by content hash.

## What it does

- Walks a target directory recursively
- Groups files by size before hashing to avoid unnecessary work
- Hashes matching candidates with SHA-256
- Filters by file pattern, ignored folders, and minimum file size
- Prints duplicate groups in text or JSON, or exports them to CSV

## Quick start

```powershell
python -m pip install -e .
duplicate-reports .
```

You can also run the module directly:

```powershell
python -m duplicate_reports.cli .
```

## Options

```text
duplicate-reports PATH [--pattern GLOB] [--ignore-dir NAME_OR_PATH] [--min-size-bytes N] [--json | --csv OUTPUT]
```

- `PATH`: root folder to scan
- `--pattern`: optional glob such as `*.pdf` or `*.csv`
- `--ignore-dir`: folder name or relative path to exclude; repeat as needed
- `--min-size-bytes`: skip files smaller than this threshold
- `--json`: emit JSON instead of plain text
- `--csv`: write duplicate rows to a CSV file

## Example

```powershell
duplicate-reports C:\reports --pattern *.pdf --ignore-dir archive --ignore-dir processed --min-size-bytes 1024 --csv .\duplicates.csv
```

## Development

```powershell
python -m pip install -e .
python -m pytest
```
