"""Biên dịch và kiểm tra các bản dịch giao diện Blender bằng GNU gettext."""

import argparse
import gettext
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r"[0-9]+\.[0-9]+(?:[a-z]|-LTS)?")


def discover(root: Path) -> list[Path]:
    """Tìm mọi thư mục phiên bản ở cấp gốc, kể cả thư mục thiếu PO."""
    return sorted(
        (path for path in root.iterdir() if path.is_dir() and VERSION.fullmatch(path.name)),
        key=lambda path: tuple(map(int, re.findall(r"[0-9]+", path.name))),
    )


def compile_version(folder: Path, msgfmt: str, *, check: bool) -> bool:
    source = folder / "vi.po"
    target = folder / "blender.mo"
    if not source.is_file():
        print(f"{folder.name}: lỗi: thiếu {source.name}", file=sys.stderr)
        return False

    # Khi ghi MO, đặt tệp tạm cùng hệ thống tệp để có thể thay thế nguyên tử.
    try:
        with TemporaryDirectory(dir=None if check else folder) as temp_dir:
            pending = Path(temp_dir) / target.name
            result = subprocess.run(
                [msgfmt, "--check", "--statistics", source.name, "-o", str(pending)],
                cwd=folder, capture_output=True, check=False,
            )
            for output in (result.stdout, result.stderr):
                for line in output.decode("utf-8", errors="replace").splitlines():
                    print(f"{folder.name}: {line}", file=sys.stderr)
            if result.returncode:
                print(f"{folder.name}: biên dịch thất bại (mã {result.returncode}).", file=sys.stderr)
                return False
            with pending.open("rb") as binary:
                gettext.GNUTranslations(binary)
            if check:
                if not target.is_file() or target.read_bytes() != pending.read_bytes():
                    print(f"{folder.name}: MO bị thiếu hoặc khác kết quả biên dịch.", file=sys.stderr)
                    return False
            else:
                pending.chmod(0o644)
                pending.replace(target)
    except (OSError, ValueError, LookupError, struct.error) as error:
        print(f"{folder.name}: lỗi: {error}", file=sys.stderr)
        return False

    print(f"{folder.name}: {'đã kiểm tra' if check else 'đã biên dịch'} {target.name}.")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser._positionals.title = "đối số"
    parser._optionals.title = "tuỳ chọn"
    parser.add_argument("--check", action="store_true", help="kiểm tra MO mà không ghi vào kho")
    args = parser.parse_args()
    msgfmt = shutil.which("msgfmt")
    if msgfmt is None:
        print(
            "Không tìm thấy GNU gettext msgfmt. Cài gettext (macOS: brew install gettext; "
            "Debian/Ubuntu: sudo apt install gettext; Windows: gettext trong MSYS2) "
            "rồi thêm thư mục chứa msgfmt vào PATH.",
            file=sys.stderr,
        )
        return 1

    folders = discover(ROOT)
    if not folders:
        print("Không tìm thấy thư mục phiên bản Blender ở cấp gốc.", file=sys.stderr)
        return 1
    results = [compile_version(folder, msgfmt, check=args.check) for folder in folders]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
