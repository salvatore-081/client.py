# ruff: noqa: INP001
"""Repack an official deebot-client wheel with this branch's Python sources.

The compiled Rust extension (deebot_client.rs) is taken unchanged from the
official wheel, so no Rust toolchain is needed. Only valid when the branch is
based on the same release as the wheel (the Rust code must not differ).

Usage:
    python tools/repack_wheel.py <official.whl> <new version> <output dir>
"""

from __future__ import annotations

import base64
import csv
import hashlib
import io
from pathlib import Path
import sys
import zipfile

SRC = Path(__file__).resolve().parent.parent / "deebot_client"


def _record_hash(data: bytes) -> str:
    digest = hashlib.sha256(data).digest()
    return "sha256=" + base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def main(wheel: Path, version: str, out_dir: Path) -> Path:
    """Write the repacked wheel to out_dir and return its path."""
    name, old_version, *tags = wheel.name[: -len(".whl")].split("-")
    old_info = f"{name}-{old_version}.dist-info"
    new_info = f"{name}-{version}.dist-info"
    files: dict[str, bytes] = {}

    with zipfile.ZipFile(wheel) as zin:
        for item in zin.infolist():
            if item.is_dir():
                continue
            path = item.filename
            if path.startswith(old_info + "/"):
                path = new_info + path[len(old_info) :]
            files[path] = zin.read(item)

    # Replace every Python source of the package with the branch's version.
    for path in [
        p for p in files if p.startswith("deebot_client/") and p.endswith(".py")
    ]:
        del files[path]
    for src in sorted(SRC.rglob("*.py")):
        rel = "deebot_client/" + src.relative_to(SRC).as_posix()
        files[rel] = src.read_bytes()  # follows symlinks (k2iwaq.py -> twunby.py)

    meta = files[f"{new_info}/METADATA"].decode()
    meta = meta.replace(f"\nVersion: {old_version}\n", f"\nVersion: {version}\n", 1)
    files[f"{new_info}/METADATA"] = meta.encode()

    record_path = f"{new_info}/RECORD"
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    for path in sorted(p for p in files if p != record_path):
        writer.writerow([path, _record_hash(files[path]), len(files[path])])
    writer.writerow([record_path, "", ""])
    files[record_path] = buf.getvalue().encode()

    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{name}-{version}-{'-'.join(tags)}.whl"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for path in sorted(files):
            zout.writestr(path, files[path])
    return out


if __name__ == "__main__":
    print(main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])))  # noqa: T201
