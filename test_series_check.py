import contextlib
import io
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

from series_check import inspect, main


class DirectoryCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def volume(self, series, part, files, stamp="20261115T005845Z"):
        name = f"takeout-{stamp}-{series}-{part:03}.zip" if series else f"takeout-{stamp}-{part:03}.zip"
        with zipfile.ZipFile(self.root / name, "w") as archive:
            for path, data in files:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr(path, data)

    def test_invalid_timestamp(self):
        self.volume(1, 1, [("a", b"abc")], stamp="20261401T000000Z")
        self.assertEqual(inspect(self.root, {1: 1})[1], 2)

    def test_equal_length_different_content(self):
        self.volume(1, 1, [("Takeout/Photos/IMG_3285.MOV", b"AAAA")])
        self.volume(2, 1, [("Takeout/Photos/IMG_3285.MOV", b"BBBB")])
        with patch.object(zipfile.ZipFile, "open", side_effect=AssertionError("payload read")):
            lines, status = inspect(self.root, {1: 1, 2: 1})
        self.assertEqual(status, 1)
        report = "\n".join(lines)
        self.assertIn("different size or CRC32: 1", report)
        self.assertIn("Volumes 1-001, 2-001: 1 paths", report)
        self.assertNotIn("IMG_3285", report)
        self.assertNotIn(str(self.root), report)

    def test_same_crc_is_unconfirmed(self):
        for s in (1, 2):
            self.volume(s, 1, [("Takeout/Photos/private.jpg", b"same")])
        lines, status = inspect(self.root, {1: 1, 2: 1})
        self.assertEqual(status, 0)
        self.assertIn("identity unconfirmed: 1", "\n".join(lines))

    def test_different_directories(self):
        self.volume(0, 1, [("Takeout/2011/IMG_1804.JPG", b"aaaa")])
        self.volume(0, 2, [("Takeout/2018/IMG_1804.JPG", b"bbbb")])
        lines, status = inspect(self.root, {1: 2})
        self.assertEqual(status, 0)
        self.assertIn("different size or CRC32: 0", "\n".join(lines))

    def test_missing_tail_and_unknown(self):
        self.volume(1, 1, [("Takeout/a", b"a")])
        lines, status = inspect(self.root, {1: 2})
        self.assertEqual(status, 2)
        self.assertIn("missing expected volumes: 1", "\n".join(lines))
        self.assertEqual(inspect(self.root)[1], 2)

    def test_bad_zip(self):
        (self.root / "takeout-20261115T005845Z-001.zip").write_bytes(b"broken")
        lines, status = inspect(self.root, {1: 1})
        self.assertEqual(status, 2)
        self.assertIn("unreadable central directories: 1", "\n".join(lines))

    def test_mixed_exports(self):
        self.volume(1, 1, [("Takeout/a", b"a")])
        self.volume(2, 1, [("Takeout/b", b"b")], "20261116T005845Z")
        lines, status = inspect(self.root, {1: 1, 2: 1})
        self.assertEqual(status, 2)
        self.assertIn("export timestamp groups", "\n".join(lines))

    def test_repeated_path_inside_volume(self):
        self.volume(1, 1, [("Takeout/a", b"a"), ("Takeout/a", b"b")])
        lines, status = inspect(self.root, {1: 1})
        self.assertEqual(status, 2)
        self.assertIn("within a volume: 1", "\n".join(lines))

    def test_duplicate_volume(self):
        self.volume(1, 1, [("Takeout/a", b"a")])
        self.volume(0, 1, [("Takeout/b", b"b")])
        lines, status = inspect(self.root, {1: 1})
        self.assertEqual(status, 2)
        self.assertIn("duplicate volume numbers: 1", "\n".join(lines))

    def test_non_takeout_paths_are_checked(self):
        self.volume(1, 1, [("Google Photos/private.jpg", b"a")])
        self.volume(2, 1, [("Google Photos/private.jpg", b"b")])
        lines, status = inspect(self.root, {1: 1, 2: 1})
        self.assertEqual(status, 1)
        self.assertIn("different size or CRC32: 1", "\n".join(lines))

    def test_empty_zip_is_incomplete(self):
        self.volume(1, 1, [])
        lines, status = inspect(self.root, {1: 1})
        self.assertEqual(status, 2)
        self.assertIn("empty volumes: 1", "\n".join(lines))

    def test_mixed_naming_styles_rejected(self):
        self.volume(0, 1, [("a", b"a")])
        self.volume(1, 2, [("b", b"b")])
        lines, status = inspect(self.root, {1: 2})
        self.assertEqual(status, 2)
        self.assertIn("mixed series naming styles: 1", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
