import json
import sys
from pathlib import Path
from collections import Counter

source = Path(sys.argv[1])

data = json.loads(source.read_text())

if data.get("bomFormat") != "CycloneDX":
    raise SystemExit("Invalid CycloneDX document")

components = data.get("components", [])

if not isinstance(components, list) or not components:
    raise SystemExit("Empty component inventory")

types = Counter()
ecosystems = Counter()
other_types = Counter()
inventory = []
examples = []

for item in components:

    name = item.get("name") or "Unknown"
    version = item.get("version") or "N/A"
    component_type = item.get("type") or "unknown"
    purl = item.get("purl") or ""

    types[component_type] += 1

    if purl.startswith("pkg:"):
        ecosystem = purl[4:].split("/", 1)[0]
    else:
        ecosystem = "other"
        other_types[component_type] += 1

        if len(examples) < 10:
            examples.append({
                "name": name,
                "type": component_type
            })

    ecosystems[ecosystem] += 1

    inventory.append({
        "name": name,
        "version": version,
        "type": component_type,
        "ecosystem": ecosystem
    })

summary = {
    "project": "SupplyTrace",
    "format": data["bomFormat"],
    "specification": data.get("specVersion"),
    "total_components": len(components),
    "component_types": dict(types),
    "ecosystems": dict(ecosystems),
    "other_component_types": dict(other_types),
    "components_with_purl": (
        len(components) - ecosystems["other"]
    ),
    "other_examples": examples
}

Path("reports/component-analysis.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)

Path("reports/component-inventory.json").write_text(
    json.dumps(inventory, indent=2) + "\n"
)

print("Total components:", len(components))

print("\n===== COMPONENT TYPES =====")

for key, count in types.most_common():
    print(f"{key}: {count}")

print("\n===== PACKAGE ECOSYSTEMS =====")

for key, count in ecosystems.most_common():
    print(f"{key}: {count}")

print("\n===== OTHER COMPONENT CLASSIFICATION =====")

for key, count in other_types.most_common():
    print(f"{key}: {count}")

print("\n===== OTHER COMPONENT EXAMPLES =====")

for item in examples:
    print(item["type"], "|", item["name"])

print("\nPASS: Inventory analysis completed")
