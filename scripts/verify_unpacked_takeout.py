"""Verify that an unpacked Takeout tree exactly matches a ZIP, byte for byte."""

from __future__ import annotations

import argparse
import os
import zipfile
from pathlib import Path


CHUNK_SIZE = 1024 * 1024


def verify(archive: Path, unpacked_root: Path) -> tuple[int, int]:
    root = unpacked_root.resolve(strict=True)
    actual: set[str] = set()
    for base, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            item = Path(base) / name
            if item.is_symlink():
                raise ValueError("Unpacked tree contains a symlink")
        for name in files:
            item = Path(base) / name
            actual.add(item.relative_to(root).as_posix())

    expected: set[str] = set()
    count = 0
    total_bytes = 0
    with zipfile.ZipFile(archive) as source:
        for info in source.infolist():
            if info.is_dir():
                continue
            selector = info.filename
            if selector in expected:
                raise ValueError("ZIP has duplicate file selectors")
            expected.add(selector)
            target = (root / selector).resolve(strict=True)
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError("ZIP entry does not map to a regular unpacked file")
            if target.stat().st_size != info.file_size:
                raise ValueError("Unpacked file size differs from ZIP")
            with source.open(info) as zipped, target.open("rb") as unpacked:
                while block := zipped.read(CHUNK_SIZE):
                    if block != unpacked.read(len(block)):
                        raise ValueError("Unpacked file bytes differ from ZIP")
                    total_bytes += len(block)
                if unpacked.read(1):
                    raise ValueError("Unpacked file has extra bytes")
            count += 1
    if actual != expected:
        raise ValueError("Unpacked tree has missing or extra files")
    return count, total_bytes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("unpacked_root", type=Path)
    args = parser.parse_args()
    count, total = verify(args.archive, args.unpacked_root)
    print(f"Exact duplicate verified: {count} files, {total} bytes")
