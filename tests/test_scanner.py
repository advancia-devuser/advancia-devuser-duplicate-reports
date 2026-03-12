import csv
import sys
from pathlib import Path

from duplicate_reports.cli import main
from duplicate_reports.scanner import find_duplicate_files


def _write_file(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def test_find_duplicate_files_groups_equal_content(tmp_path: Path) -> None:
    _write_file(tmp_path / "a" / "report-one.txt", b"same content")
    _write_file(tmp_path / "b" / "report-two.txt", b"same content")
    _write_file(tmp_path / "c" / "unique.txt", b"different")

    groups = find_duplicate_files(tmp_path)

    assert len(groups) == 1
    assert groups[0].size_bytes == len(b"same content")
    assert [path.name for path in groups[0].files] == ["report-one.txt", "report-two.txt"]


def test_find_duplicate_files_honors_pattern(tmp_path: Path) -> None:
    _write_file(tmp_path / "report1.csv", b"row1")
    _write_file(tmp_path / "report2.csv", b"row1")
    _write_file(tmp_path / "report3.txt", b"row1")

    groups = find_duplicate_files(tmp_path, pattern="*.csv")

    assert len(groups) == 1
    assert [path.suffix for path in groups[0].files] == [".csv", ".csv"]


def test_find_duplicate_files_ignores_requested_directories(tmp_path: Path) -> None:
    _write_file(tmp_path / "keep" / "report1.txt", b"same")
    _write_file(tmp_path / "keep" / "report2.txt", b"same")
    _write_file(tmp_path / "archive" / "report3.txt", b"same")
    _write_file(tmp_path / "archive" / "report4.txt", b"same")

    groups = find_duplicate_files(tmp_path, ignore_dirs=["archive"])

    assert len(groups) == 1
    assert [path.name for path in groups[0].files] == ["report1.txt", "report2.txt"]


def test_find_duplicate_files_honors_min_size_bytes(tmp_path: Path) -> None:
    _write_file(tmp_path / "small1.txt", b"aa")
    _write_file(tmp_path / "small2.txt", b"aa")
    _write_file(tmp_path / "large1.txt", b"abcdef")
    _write_file(tmp_path / "large2.txt", b"abcdef")

    groups = find_duplicate_files(tmp_path, min_size_bytes=3)

    assert len(groups) == 1
    assert [path.name for path in groups[0].files] == ["large1.txt", "large2.txt"]


def test_cli_writes_csv(tmp_path: Path, monkeypatch) -> None:
    scan_root = tmp_path / "scan-root"
    _write_file(scan_root / "report1.csv", b"same content")
    _write_file(scan_root / "report2.csv", b"same content")
    csv_path = tmp_path / "output" / "duplicates.csv"

    monkeypatch.setattr(sys, "argv", ["duplicate-reports", str(scan_root), "--csv", str(csv_path)])

    exit_code = main()

    assert exit_code == 0
    rows = list(csv.DictReader(csv_path.open("r", encoding="utf-8", newline="")))
    assert len(rows) == 2
    assert rows[0]["group"] == "1"
    assert rows[0]["size_bytes"] == str(len(b"same content"))
