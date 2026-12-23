import codecs
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from utf8_diagnostic_diff import classify, compare


class DiagnosticDiffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def rows(self, data, reported):
        (self.root / "Fixture.cs").write_bytes(data)
        return [{"path": "Fixture.cs", "reported": reported}]

    def test_host_warning_for_ascii_is_unexpected(self):
        errors = compare(self.root, self.rows(b"// ASCII", "true"))
        self.assertEqual(errors[0]["finding"], "unexpected-diagnostic")

    def test_legacy_encoded_comment_missing_warning(self):
        errors = compare(self.root, self.rows(b"// caf\xe9", "false"))
        self.assertEqual(errors[0]["finding"], "missing-diagnostic")
        self.assertEqual(errors[0]["invalid_byte_offset"], 6)

    def test_bom_and_invalid_offset(self):
        self.assertEqual(classify(codecs.BOM_UTF8 + b"x"), ("utf8-bom", None))
        self.assertEqual(classify(codecs.BOM_UTF8 + b"x\xff"), ("invalid-utf8", 4))
        self.assertFalse(compare(self.root, self.rows(codecs.BOM_UTF8 + b"x", "true")))

    def test_valid_replacement_codepoint_not_invalid(self):
        self.assertFalse(compare(self.root, self.rows("\ufffd".encode(), "false")))

    def test_valid_multibyte_and_crlf_agree(self):
        self.assertFalse(compare(self.root, self.rows(b"// caf\xc3\xa9\r\n", "false")))

    def test_refuses_duplicate_outside_and_empty(self):
        row = self.rows(b"ok", "false")[0]
        for entries in ([row, row], [{"path": "../x", "reported": "true"}], []):
            with self.assertRaises(ValueError):
                compare(self.root, entries)

    def test_cli_exit_codes(self):
        manifest = self.root / "host.csv"
        self.rows(b"x", "false")
        cmd = [sys.executable, str(Path(__file__).with_name("utf8_diagnostic_diff.py")), str(self.root), str(manifest)]
        for csv, expected in (("path,reported\nFixture.cs,false\n", 0),
                              ("path,reported\nFixture.cs,true\n", 1),
                              ("xyz,no\nFixture.cs,true\n", 2)):
            manifest.write_text(csv, encoding="utf-8")
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, expected)
