#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

TARGET="${1:-dependencyguard:0.1}"

SYFT_IMAGE="$(cat security/.syft-image)"

[[ "$SYFT_IMAGE" =~ @sha256:[a-f0-9]{64}$ ]]

mkdir -p reports

echo "===== VERIFY TARGET IMAGE ====="

IMAGE_ID="$(docker image inspect "$TARGET" \
    --format '{{.Id}}')"

echo "Target: $TARGET"
echo "Image ID: $IMAGE_ID"

TEMP_DIR="$(mktemp -d)"

trap 'rm -rf -- "$TEMP_DIR"' EXIT

mkdir -p \
    "$TEMP_DIR/input" \
    "$TEMP_DIR/work/cache" \
    "$TEMP_DIR/work/home"

echo "===== EXPORT IMAGE ====="

docker image save "$IMAGE_ID" \
    -o "$TEMP_DIR/input/image.tar"

test -s "$TEMP_DIR/input/image.tar"

chmod 600 "$TEMP_DIR/input/image.tar"

echo "===== RUN SYFT ====="

docker run --rm \
    --network none \
    --user "$(id -u):$(id -g)" \
    --read-only \
    --cap-drop ALL \
    --security-opt no-new-privileges:true \
    -e HOME=/tmp/home \
    -e TMPDIR=/tmp \
    -e XDG_CACHE_HOME=/tmp/cache \
    -e SYFT_CHECK_FOR_APP_UPDATE=false \
    -v "$TEMP_DIR/input:/scan:ro" \
    -v "$TEMP_DIR/work:/tmp:rw" \
    "$SYFT_IMAGE" \
    scan docker-archive:/scan/image.tar \
    -o cyclonedx-json \
    > "$TEMP_DIR/current.cdx.json"

test -s "$TEMP_DIR/current.cdx.json"

python3 - "$TEMP_DIR/current.cdx.json" <<'PY'
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())

if data.get("bomFormat") != "CycloneDX":
    raise SystemExit("Invalid SBOM format")

components = data.get("components", [])

if not isinstance(components, list) or not components:
    raise SystemExit("Empty SBOM")

print("Format:", data["bomFormat"])
print("Specification:", data.get("specVersion"))
print("Total components:", len(components))
print("PASS: Fresh SBOM validated")
PY

cp "$TEMP_DIR/current.cdx.json" \
    reports/current.cdx.json

printf '%s\n' "$IMAGE_ID" \
    > reports/current-image-id.txt

sha256sum reports/current.cdx.json \
    > reports/current.sha256

sha256sum --check reports/current.sha256

echo "PASS: Fresh SBOM generated"
