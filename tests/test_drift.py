import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "scripts/drift-gate.py"

class DriftTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        folder = Path(self.temp.name)

        self.source = folder / "source.json"
        self.baseline = folder / "baseline.json"
        self.report = folder / "report.json"

        self.data = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.7",
            "components": [
                {
                    "type": "library",
                    "name": "example",
                    "version": "1.0",
                    "purl": "pkg:pypi/example@1.0"
                },
                {
                    "type": "library",
                    "name": "sample",
                    "version": "2.0",
                    "purl": "pkg:apk/alpine/sample@2.0"
                }
            ]
        }

        self.save(self.data)

        subprocess.run(
            [
                sys.executable,
                str(GATE),
                str(self.source),
                str(self.baseline),
                "--initialize"
            ],
            check=True,
            capture_output=True,
            timeout=15
        )

    def save(self, data):
        self.source.write_text(json.dumps(data))

    def gate(self):
        result = subprocess.run(
            [
                sys.executable,
                str(GATE),
                str(self.source),
                str(self.baseline),
                "--report",
                str(self.report)
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        self.assertEqual(result.stderr, "")
        return result.returncode

    def result(self):
        return json.loads(self.report.read_text())

    def test_original(self):
        self.assertEqual(self.gate(), 0)
        self.assertEqual(self.result()["total_drift"], 0)

    def test_version_change(self):
        data = copy.deepcopy(self.data)
        data["components"][0]["version"] = "3.0"
        data["components"][0]["purl"] = (
            "pkg:pypi/example@3.0"
        )
        self.save(data)
        self.assertEqual(self.gate(), 42)
        self.assertIn(
            "pypi:example", self.result()["changed"]
        )

    def test_added_package(self):
        data = copy.deepcopy(self.data)
        data["components"].append({
            "type": "library",
            "name": "additional",
            "version": "1.0",
            "purl": "pkg:pypi/additional@1.0"
        })
        self.save(data)
        self.assertEqual(self.gate(), 42)
        self.assertIn(
            "pypi:additional", self.result()["added"]
        )

    def test_removed_package(self):
        data = copy.deepcopy(self.data)
        data["components"].pop(0)
        self.save(data)
        self.assertEqual(self.gate(), 42)
        self.assertIn(
            "pypi:example", self.result()["removed"]
        )

    def test_metadata_only(self):
        data = copy.deepcopy(self.data)
        data["serialNumber"] = (
            "urn:uuid:11111111-1111-4111-8111-111111111111"
        )
        data["components"].reverse()
        self.save(data)
        self.assertEqual(self.gate(), 0)

    def test_empty_inventory(self):
        self.save({
            "bomFormat": "CycloneDX",
            "components": []
        })
        self.assertEqual(self.gate(), 1)

    def test_missing_inventory(self):
        self.source.unlink()
        self.assertEqual(self.gate(), 1)

if __name__ == "__main__":
    unittest.main()
