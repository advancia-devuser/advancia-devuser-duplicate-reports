from __future__ import annotations

import os
from dataclasses import dataclass
from fnmatch import fnmatch
from hashlib import sha256
from pathlib import Path


@dataclass(frozen=True)
class DuplicateGroup:
    digest: str
    size_bytes: int
    files: tuple[Path, ...]


def _normalize_ignore_entry(entry: str) -> str:
    return entry.replace("\\", "/").strip("/").casefold()


def _is_ignored_directory(relative_dir: Path, ignore_dirs: tuple[str, ...]) -> bool:
    if not ignore_dirs:
        return False

    relative_posix = relative_dir.as_posix().casefold()
    parts = {part.casefold() for part in relative_dir.parts}
    for entry in ignore_dirs:
        if entry in parts:
            return True
        if relative_posix == entry:
            return True
        if relative_posix.startswith(f"{entry}/"):
            return True
    return False


def _iter_matching_files(
    root: Path,
    pattern: str | None,
    ignore_dirs: tuple[str, ...],
    min_size_bytes: int,
) -> list[Path]:
    files: list[Path] = []
    for current_root, dirnames, filenames in os.walk(root):
        current_root_path = Path(current_root)
        relative_root = current_root_path.relative_to(root)

        kept_dirnames: list[str] = []
        for dirname in dirnames:
            candidate_relative_dir = relative_root / dirname
            if _is_ignored_directory(candidate_relative_dir, ignore_dirs):
                continue
            kept_dirnames.append(dirname)
        dirnames[:] = kept_dirnames

        for filename in filenames:
            candidate = current_root_path / filename
            if pattern and not fnmatch(candidate.name, pattern):
                continue
            if candidate.stat().st_size < min_size_bytes:
                continue
            files.append(candidate)
    return sorted(files)


def _hash_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    hasher = sha256()
    with path.open("rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def find_duplicate_files(
    root: str | Path,
    pattern: str | None = None,
    ignore_dirs: list[str] | tuple[str, ...] | None = None,
    min_size_bytes: int = 1,
) -> list[DuplicateGroup]:
    root_path = Path(root).expanduser().resolve()
    if not root_path.exists():
        raise FileNotFoundError(f"Path does not exist: {root_path}")
    if not root_path.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {root_path}")
    if min_size_bytes < 0:
        raise ValueError("min_size_bytes must be zero or greater")

    normalized_ignore_dirs = tuple(_normalize_ignore_entry(entry) for entry in (ignore_dirs or []))
    files = _iter_matching_files(root_path, pattern, normalized_ignore_dirs, min_size_bytes)

    size_buckets: dict[int, list[Path]] = {}
    for file_path in files:
        size_buckets.setdefault(file_path.stat().st_size, []).append(file_path)

    duplicate_groups: list[DuplicateGroup] = []
    for size_bytes, paths in sorted(size_buckets.items()):
        if len(paths) < 2:
            continue

        digest_buckets: dict[str, list[Path]] = {}
        for file_path in paths:
            digest_buckets.setdefault(_hash_file(file_path), []).append(file_path)

        for digest, digest_paths in sorted(digest_buckets.items()):
            if len(digest_paths) < 2:
                continue
            duplicate_groups.append(
                DuplicateGroup(
                    digest=digest,
                    size_bytes=size_bytes,
                    files=tuple(sorted(digest_paths)),
                )
            )

    return duplicate_groups
