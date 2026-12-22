import hashlib
import json
import re
import sys
from pathlib import Path

def fail(message, code):
    print(message)
    raise SystemExit(code)

if len(sys.argv) != 3:
    fail("Usage: integrity-gate.py SBOM APPROVED_HASH", 1)

source = Path(sys.argv[1])
reference = Path(sys.argv[2])

if not source.is_file():
    fail("ERROR: Missing SBOM", 1)

if not reference.is_file():
    fail("ERROR: Missing approved checksum", 1)

try:
    content = source.read_bytes()
    expected = reference.read_text().strip()
except (OSError, UnicodeError):
    fail("ERROR: Cannot read input files", 1)

if not content:
    fail("ERROR: Empty SBOM", 1)

if not re.fullmatch(r"[a-f0-9]{64}", expected):
    fail("ERROR: Invalid approved checksum", 1)

actual = hashlib.sha256(content).hexdigest()

print("Expected SHA-256:", expected)
print("Actual SHA-256:  ", actual)

if actual != expected:
    fail("INTEGRITY GATE: BLOCKED", 42)

try:
    data = json.loads(content)
except (ValueError, UnicodeError):
    fail("ERROR: Invalid JSON", 1)

if not isinstance(data, dict):
    fail("ERROR: Invalid document", 1)

if data.get("bomFormat") != "CycloneDX":
    fail("ERROR: Invalid SBOM format", 1)

components = data.get("components")

if not isinstance(components, list) or not components:
    fail("ERROR: Empty component inventory", 1)

if not all(isinstance(c, dict) for c in components):
    fail("ERROR: Invalid component structure", 1)

print("Components:", len(components))
print("INTEGRITY GATE: PASS")
