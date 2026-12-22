# SupplyTrace

### Automated Software Supply Chain Security and Integrity Verification

SupplyTrace is a DevSecOps platform for software inventory
generation, dependency drift detection and automated
release policy enforcement using Jenkins CI.

## Business Problem

Organizations use multiple third-party dependencies
inside containerized applications.

Unexpected package changes can introduce operational
risks and make software supply chains difficult to audit.

## Solution

SupplyTrace generates a Software Bill of Materials,
compares dependencies against approved baselines,
and blocks releases that violate configured policies.

## Key Features

- Automated SBOM generation
- CycloneDX software inventory
- Dependency drift detection
- Package addition and removal detection
- Version change detection
- SHA-256 integrity verification
- Docker image identity verification
- Jenkins CI automation
- Interactive security dashboard
- Searchable package inventory
- Light and dark mode

## Technology Stack

| Technology | Purpose |
|---|---|
| Linux | Execution environment |
| Docker | Container images |
| Syft | SBOM generation |
| CycloneDX | Inventory standard |
| Python | Security policy evaluation |
| Bash | Automation |
| Jenkins | Continuous integration |
| SHA-256 | Integrity verification |
| HTML CSS JavaScript | Dashboard |
| Git and GitHub | Version control |

## Architecture

```mermaid
flowchart TD
    A[GitHub] --> B[Jenkins CI]
    B --> C[Automated Tests]
    C --> D[Docker Image Verification]
    D --> E[Syft SBOM Generation]
    E --> F[CycloneDX Inventory]
    F --> G[Dependency Drift Detection]
    G --> H{Policy Passed?}
    H -->|No| I[Block Release]
    H -->|Yes| J[Artifact Verification]
    J --> K[Release Eligibility]
    K --> L[Archive Reports]
    I --> L
```

## Verified Assessment Results

| Metric | Result |
|---|---:|
| Total Components | 909 |
| System Files | 872 |
| Software Libraries | 35 |
| Applications | 1 |
| Operating Systems | 1 |
| Alpine Packages | 30 |
| Python Packages | 5 |
| Approved Packages | 35 |
| Dependency Drift | 0 |
| Added Dependencies | 0 |
| Removed Dependencies | 0 |
| Changed Dependencies | 0 |
| Automated Tests | 17/17 Passed |
| Jenkins Stages | 9/9 Passed |

## Jenkins Pipeline

1. Checkout
2. Configuration Validation
3. Automated Tests
4. Target Image Verification
5. SBOM Generation
6. Inventory Analysis
7. Dependency Drift Gate
8. Artifact Verification
9. Release Eligibility

## Security Controls

- Non-root scanner execution
- Read-only root filesystem
- Network isolation
- Dropped Linux capabilities
- Digest-pinned scanner
- Approved dependency baseline
- Temporary workspace isolation
- SHA-256 checksum verification

## Security Policy

| Exit Code | Meaning |
|---|---|
| 0 | Passed |
| 1 | Invalid input or processing error |
| 42 | Security policy violation |

## Run Dashboard

    git clone https://github.com/hasnain3321-hub/supplytrace.git
    cd supplytrace
    python3 -m http.server 8099 --bind 127.0.0.1 --directory app/static

Open http://127.0.0.1:8099 in your browser.

## Run Automated Tests

    python3 -m unittest discover -s tests -v

## Generate SBOM

The approved DependencyGuard image must be available locally.

    docker pull "$(cat security/.syft-image)"
    bash scripts/generate-sbom.sh dependencyguard:0.1

## Analyze Inventory

    python3 scripts/analyze-sbom.py reports/current.cdx.json

## Verify Dependency Drift

    python3 scripts/drift-gate.py reports/current.cdx.json security/approved-packages.json

## Verified CI Assessment

Assessment date: 22 December 2026

Verified commit: 4d208b18dee3915a2ebc3b7a33dd6145b504a6b6

## Limitations

The dashboard presents historical CI results.

Dependency drift detection covers Alpine and Python packages.
Checksum verification requires trusted reference values.
The pipeline requires the approved target image locally.
Release eligibility does not automatically deploy software.
This project does not provide comprehensive vulnerability scanning.

## Author

**Syed Muhammad Hasnain Abbas Naqvi**

DevOps and DevSecOps Portfolio

100 Days DevOps Academy - Day 40

[GitHub](https://github.com/hasnain3321-hub)

[LinkedIn](https://www.linkedin.com/in/hasnain-abbas-naqvi)
