import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

def inventory(path):
    data = json.loads(Path(path).read_text())

    if not isinstance(data, dict):
        raise ValueError("Invalid document")

    if data.get("bomFormat") != "CycloneDX":
        raise ValueError("Invalid SBOM format")

    components = data.get("components")

    if not isinstance(components, list) or not components:
        raise ValueError("Missing components")

    packages = {}
    coverage = Counter()

    for item in components:
        if not isinstance(item, dict):
            raise ValueError("Invalid component")

        purl = item.get("purl") or ""

        if not isinstance(purl, str):
            raise ValueError("Invalid PURL")

        if not purl.startswith(("pkg:apk/", "pkg:pypi/")):
            continue

        ecosystem = purl[4:].split("/", 1)[0]

        name = item.get("name")
        version = item.get("version")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Missing package name")

        if not isinstance(version, str) or not version.strip():
            raise ValueError("Missing package version")

        identity = purl.split("?", 1)[0].split("#", 1)[0]
        identity = identity.rsplit("@", 1)[0]

        package_path = unquote(identity.split("/", 1)[1])

        if ecosystem == "pypi":
            package_path = re.sub(
                r"[-_.]+", "-", package_path.lower()
            )

        key = f"{ecosystem}:{package_path}"

        packages.setdefault(key, []).append(version)
        coverage[ecosystem] += 1

    if not packages:
        raise ValueError("No supported package inventory")

    return {
        "packages": {
            key: sorted(versions)
            for key, versions in sorted(packages.items())
        },
        "coverage": dict(coverage)
    }

def validate_baseline(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid baseline")

    packages = data.get("packages")

    if not isinstance(packages, dict) or not packages:
        raise ValueError("Missing approved packages")

    for name, versions in packages.items():
        if not isinstance(name, str):
            raise ValueError("Invalid package identity")

        if not isinstance(versions, list) or not versions:
            raise ValueError("Invalid approved versions")

        if not all(
            isinstance(v, str) and v.strip()
            for v in versions
        ):
            raise ValueError("Invalid approved version")

    for ecosystem in ("apk:", "pypi:"):
        if not any(k.startswith(ecosystem) for k in packages):
            raise ValueError("Incomplete approved coverage")

    return packages

def compare(approved, current):
    old = set(approved)
    new = set(current)

    added = {
        key: current[key]
        for key in sorted(new - old)
    }

    removed = {
        key: approved[key]
        for key in sorted(old - new)
    }

    changed = {
        key: {
            "before": approved[key],
            "after": current[key]
        }
        for key in sorted(old & new)
        if approved[key] != current[key]
    }

    return {
        "added": added,
        "removed": removed,
        "changed": changed,
        "total_drift": (
            len(added) + len(removed) + len(changed)
        )
    }

parser = argparse.ArgumentParser()

parser.add_argument("sbom")
parser.add_argument("baseline")
parser.add_argument("--report")
parser.add_argument("--initialize", action="store_true")

args = parser.parse_args()

try:
    current = inventory(args.sbom)
    baseline = Path(args.baseline)

    if args.initialize:
        validate_baseline(current)

        with baseline.open("x") as f:
            json.dump(current, f, indent=2)
            f.write("\n")

        print("Approved inventory created")
        print("Coverage:", current["coverage"])
        print("Package identities:", len(current["packages"]))
        sys.exit(0)

    approved = validate_baseline(
        json.loads(baseline.read_text())
    )

    result = compare(
        approved,
        current["packages"]
    )

    result["approved_packages"] = len(approved)
    result["current_packages"] = len(current["packages"])
    result["coverage"] = current["coverage"]

    result["decision"] = (
        "BLOCKED" if result["total_drift"] else "PASS"
    )

    if args.report:
        Path(args.report).write_text(
            json.dumps(result, indent=2) + "\n"
        )

    print("Approved packages:", len(approved))
    print("Current packages:", len(current["packages"]))
    print("Added:", len(result["added"]))
    print("Removed:", len(result["removed"]))
    print("Changed:", len(result["changed"]))
    print("Total drift:", result["total_drift"])

    for category in ("added", "removed", "changed"):
        for name, value in result[category].items():
            print(category.upper(), name, value)

    print("DRIFT GATE:", result["decision"])

    sys.exit(42 if result["total_drift"] else 0)

except (OSError, ValueError, TypeError) as error:
    print("ERROR:", error)
    sys.exit(1)
