import hashlib
import json
import re
from pathlib import Path

folder = Path("reports/verified-ci")
output = Path("app/static")

def load(name):
    return json.loads((folder / name).read_text())

analysis = load("component-analysis.json")
inventory = load("component-inventory.json")
drift = load("ci-drift.json")
sbom = load("current.cdx.json")

tests = (folder / "ci-tests.txt").read_text()

commit = (folder / "commit.txt").read_text().strip()

checksum = hashlib.sha256(
    (folder / "current.cdx.json").read_bytes()
).hexdigest()

expected = (
    folder / "current.sha256"
).read_text().split()[0]

image = (
    folder / "current-image-id.txt"
).read_text().strip()

approved = Path(
    "security/approved-image-id.txt"
).read_text().strip()

if checksum != expected or image != approved:
    raise SystemExit("Integrity verification failed")

if drift.get("decision") != "PASS":
    raise SystemExit("Drift gate failed")

if not re.search(r"^OK$", tests, re.MULTILINE):
    raise SystemExit("Tests failed")

if commit != "4d208b18dee3915a2ebc3b7a33dd6145b504a6b6":
    raise SystemExit("Review Jenkins stage evidence for new commit")

count = int(re.search(r"Ran (\d+) tests", tests).group(1))

if count != 17:
    raise SystemExit("Unexpected test count")

if len(inventory) != len(sbom["components"]):
    raise SystemExit("Inventory mismatch")

packages = [
    item for item in inventory
    if item["ecosystem"] in ("apk", "pypi")
]

packages.sort(
    key=lambda item: (
        item["ecosystem"] != "pypi",
        item["name"].lower()
    )
)

data = {
    "components": analysis["total_components"],
    "types": analysis["component_types"],
    "ecosystems": analysis["ecosystems"],
    "packages": packages,
    "drift": drift,
    "checksum": checksum,
    "image": image,
    "commit": commit,
    "tests": count,
    "format": sbom["bomFormat"],
    "specification": sbom["specVersion"],
    "assessment": "22 December 2026",
    "stages": [
        "Checkout",
        "Validate",
        "Automated Tests",
        "Verify Image",
        "Generate SBOM",
        "Inventory Analysis",
        "Dependency Drift",
        "Artifact Verification",
        "Release Eligibility"
    ]
}

(output / "data.json").write_text(
    json.dumps(data, indent=2) + "\n"
)

print("PASS: Dashboard data generated")
print("Components:", data["components"])
print("Packages:", len(packages))
print("Tests:", count)
print("Commit:", commit[:7])
