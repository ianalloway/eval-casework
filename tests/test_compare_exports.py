import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "compare_exports.py"


class CompareExportsTests(unittest.TestCase):
    def run_tool(self, original, exported):
        with tempfile.TemporaryDirectory() as directory:
            left = Path(directory) / "original file"
            right = Path(directory) / "exported file"
            left.write_bytes(original)
            if exported is not None:
                right.write_bytes(exported)
            return subprocess.run(
                [sys.executable, str(SCRIPT), str(left), str(right)],
                capture_output=True, text=True,
            )

    def test_identical_files_report_both_digests(self):
        for content in (b"", b"\xff\x00" * 70000):
            with self.subTest(size=len(content)):
                result = self.run_tool(content, content)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.count(hashlib.sha256(content).hexdigest()), 2)
                self.assertIn("match byte for byte", result.stdout)

    def test_changed_newline_is_a_mismatch(self):
        result = self.run_tool(b"line\r\n", b"line\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("offset 4 ", result.stdout)

    def test_truncation_and_append_on_chunk_boundary(self):
        prefix = b"a" * 65536
        for original, exported in ((prefix, prefix + b"x"), (prefix + b"x", prefix)):
            with self.subTest(original_length=len(original)):
                result = self.run_tool(original, exported)
                self.assertEqual(result.returncode, 1)
                self.assertIn("offset 65536 ", result.stdout)
                for content in (original, exported):
                    self.assertIn(hashlib.sha256(content).hexdigest(), result.stdout)

    def test_read_error_is_distinct_from_a_mismatch(self):
        result = self.run_tool(b"exists", None)
        self.assertEqual(result.returncode, 2)
        self.assertIn("exported file", result.stderr)
        self.assertEqual(result.stdout, "")
