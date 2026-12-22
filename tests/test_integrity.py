import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GATE = ROOT / "scripts/integrity-gate.py"

class IntegrityTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        folder = Path(self.temp.name)

        self.source = folder / "test.json"
        self.reference = folder / "checksum.txt"

        self.data = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.7",
            "components": [
                {
                    "name": "example",
                    "type": "library",
                    "version": "1.0"
                }
            ]
        }

        self.save(self.data)
        self.approve()

    def save(self, data):
        self.source.write_text(json.dumps(data))

    def approve(self):
        digest = hashlib.sha256(
            self.source.read_bytes()
        ).hexdigest()

        self.reference.write_text(digest + "\n")

    def gate(self):
        result = subprocess.run(
            [
                sys.executable,
                str(GATE),
                str(self.source),
                str(self.reference)
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        self.assertEqual(result.stderr, "")
        return result.returncode

    def test_valid_inventory(self):
        self.assertEqual(self.gate(), 0)

    def test_modified_version(self):
        self.data["components"][0]["version"] = "2.0"
        self.save(self.data)
        self.assertEqual(self.gate(), 42)

    def test_added_component(self):
        self.data["components"].append({
            "name": "unexpected",
            "type": "library"
        })
        self.save(self.data)
        self.assertEqual(self.gate(), 42)

    def test_missing_sbom(self):
        self.source.unlink()
        self.assertEqual(self.gate(), 1)

    def test_missing_checksum(self):
        self.reference.unlink()
        self.assertEqual(self.gate(), 1)

    def test_invalid_checksum(self):
        self.reference.write_text("invalid")
        self.assertEqual(self.gate(), 1)

    def test_empty_sbom(self):
        self.source.write_text("")
        self.assertEqual(self.gate(), 1)

    def test_invalid_json(self):
        self.source.write_text("{invalid")
        self.approve()
        self.assertEqual(self.gate(), 1)

    def test_invalid_format(self):
        self.data["bomFormat"] = "Unknown"
        self.save(self.data)
        self.approve()
        self.assertEqual(self.gate(), 1)

    def test_empty_inventory(self):
        self.data["components"] = []
        self.save(self.data)
        self.approve()
        self.assertEqual(self.gate(), 1)

if __name__ == "__main__":
    unittest.main()
