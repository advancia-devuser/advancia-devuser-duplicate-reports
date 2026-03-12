from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .scanner import DuplicateGroup, find_duplicate_files


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Find duplicate files in a directory tree.")
    parser.add_argument("path", help="Directory to scan")
    parser.add_argument("--pattern", help="Optional file name glob filter, for example *.pdf")
    parser.add_argument(
        "--ignore-dir",
        action="append",
        default=[],
        dest="ignore_dirs",
        help="Folder name or relative path to ignore. May be provided multiple times.",
    )
    parser.add_argument(
        "--min-size-bytes",
        type=int,
        default=1,
        help="Only consider files at or above this size in bytes.",
    )
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    output_group.add_argument("--csv", dest="csv_path", help="Write duplicate results to a CSV file")
    return parser


def _serialize_group(group: DuplicateGroup) -> dict[str, object]:
    return {
        "digest": group.digest,
        "size_bytes": group.size_bytes,
        "files": [str(path) for path in group.files],
    }


def _render_text(groups: list[DuplicateGroup], root: Path) -> str:
    if not groups:
        return f"No duplicate files found in {root}"

    lines: list[str] = []
    for index, group in enumerate(groups, start=1):
        lines.append(f"Group {index}: {len(group.files)} files, {group.size_bytes} bytes each")
        for file_path in group.files:
            lines.append(f"  {file_path}")
    return "\n".join(lines)


def _write_csv(groups: list[DuplicateGroup], csv_path: Path) -> int:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    row_count = 0
    with csv_path.open("w", newline="", encoding="utf-8") as file_handle:
        writer = csv.DictWriter(
            file_handle,
            fieldnames=["group", "digest", "size_bytes", "file_path"],
        )
        writer.writeheader()
        for index, group in enumerate(groups, start=1):
            for file_path in group.files:
                writer.writerow(
                    {
                        "group": index,
                        "digest": group.digest,
                        "size_bytes": group.size_bytes,
                        "file_path": str(file_path),
                    }
                )
                row_count += 1
    return row_count


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    if args.min_size_bytes < 0:
        parser.error("--min-size-bytes must be zero or greater")

    groups = find_duplicate_files(
        args.path,
        pattern=args.pattern,
        ignore_dirs=args.ignore_dirs,
        min_size_bytes=args.min_size_bytes,
    )
    root = Path(args.path).expanduser().resolve()

    if args.as_json:
        print(json.dumps([_serialize_group(group) for group in groups], indent=2))
        return 0

    if args.csv_path:
        csv_path = Path(args.csv_path).expanduser().resolve()
        row_count = _write_csv(groups, csv_path)
        print(f"Wrote {row_count} duplicate file rows across {len(groups)} groups to {csv_path}")
        return 0

    print(_render_text(groups, root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
