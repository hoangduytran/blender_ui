"""Kiểm tra việc tìm thư mục, biên dịch và bảo vệ tệp MO hiện có."""

import gettext
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from scripts.compile_translations import compile_version, discover


CATALOG = (
    'msgid ""\nmsgstr ""\n'
    '"Project-Id-Version: Test 1\\n"\n'
    '"PO-Revision-Date: 2026-11-29 00:00+0000\\n"\n'
    '"Last-Translator: Test <test@example.org>\\n"\n'
    '"Language-Team: Vietnamese\\n"\n'
    '"Language: vi\\n"\n'
    '"MIME-Version: 1.0\\n"\n'
    '"Content-Type: text/plain; charset=UTF-8\\n"\n'
    '"Content-Transfer-Encoding: 8bit\\n"\n'
    '\nmsgid "File"\nmsgstr "Tệp"\n'
).encode()


class TestCompileTranslations(unittest.TestCase):
    def test_discover(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            for name in ("5.3", "3.6-LTS", "2.79b", "notes", "4.x"):
                (root / name).mkdir()
            (root / "2.80").touch()
            self.assertEqual([p.name for p in discover(root)], ["2.79b", "3.6-LTS", "5.3"])

    @unittest.skipUnless(shutil.which("msgfmt"), "Cần GNU gettext msgfmt")
    def test_compile_check_and_preserve_on_failure(self):
        with TemporaryDirectory() as scratch:
            folder = Path(scratch)
            source, target = folder / "vi.po", folder / "blender.mo"
            source.write_bytes(CATALOG)
            msgfmt = shutil.which("msgfmt")
            self.assertFalse(compile_version(folder, msgfmt, check=True))
            self.assertTrue(compile_version(folder, msgfmt, check=False))
            original = target.read_bytes()
            mtime = target.stat().st_mtime_ns
            with target.open("rb") as binary:
                self.assertEqual(gettext.GNUTranslations(binary).gettext("File"), "Tệp")
            self.assertTrue(compile_version(folder, msgfmt, check=True))
            self.assertEqual(source.read_bytes(), CATALOG)
            source.write_bytes(b"invalid PO\n")
            self.assertFalse(compile_version(folder, msgfmt, check=False))
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(target.stat().st_mtime_ns, mtime)
