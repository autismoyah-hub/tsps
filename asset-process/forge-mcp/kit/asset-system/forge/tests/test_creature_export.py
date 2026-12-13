import hashlib
import tempfile
import unittest
from pathlib import Path

from asset_forge.creature_export import _checked, _require_ok, verify_creature_export


class ExportTests(unittest.TestCase):
    def test_inventory_binding_and_unlisted_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            f = root / "body"
            f.write_bytes(b"a")
            sums = root / "SHA256SUMS.txt"
            digest = hashlib.sha256(b"a").hexdigest()
            line = digest + "  body\n"
            def write(text):
                sums.write_bytes(text.encode())
                return hashlib.sha256(sums.read_bytes()).hexdigest()
            key = write(line)
            self.assertEqual(_checked(root, key), {"body": digest})
            f.write_bytes(b"b")
            with self.assertRaisesRegex(ValueError, "Changed"):
                _checked(root, key)
            f.write_bytes(b"a")
            for bad in (line + line, line.replace("body", "../body"), "", line.replace("body", "/body")):
                new = write(bad)
                with self.assertRaisesRegex(ValueError, "Checksum"):
                    _checked(root, key)
                with self.assertRaisesRegex(ValueError, "Changed"):
                    _checked(root, new)
            write(line)
            (root / "extra").write_text("extra")
            with self.assertRaisesRegex(ValueError, "Changed"):
                _checked(root, key)

    def test_receipt_is_not_a_quality_or_revision_waiver(self):
        data = dict(tsps_wire_ok=True, roundtrip_ok=True, all_audits_ok=True, audits=[dict(ok=True)])
        _require_ok(data)
        for field in ("tsps_wire_ok", "roundtrip_ok", "all_audits_ok", "audits"):
            with self.assertRaises(ValueError):
                _require_ok(dict(data, **{field: False}))
        with self.assertRaises(ValueError):
            _require_ok(dict(data, audits=[{"ok": False}]))
        with self.assertRaisesRegex(ValueError, "rev-239"):
            verify_creature_export(".", "", "rev-242", "", "", "")
